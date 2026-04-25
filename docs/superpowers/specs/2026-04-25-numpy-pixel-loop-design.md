# NumPy Pixel Loop Refactor — Design Spec

**Date:** 2026-04-25  
**Scope:** Minimal performance refactor of `encrypt` and `decrypt` in `steganography.py`

---

## Goal

Replace the Python pixel-by-pixel loops in `encrypt` and `decrypt` with NumPy vectorized operations. No behavioral change — same CLI, same output, same test coverage.

---

## What changes

### `steganography.py` — `encrypt`

Replace `list(image.getdata())` and the `for pixel in pixels` loop with:

1. `arr = np.array(image, dtype=np.uint8)` — load image as a NumPy array
2. `channels = arr[:, :, :3].reshape(-1)` — flat view of all RGB channel values
3. Convert the existing binary string to a NumPy int array of bits via `np.frombuffer`
4. Group bits into chunks of `lsb_count` and compute their integer values using a dot product with a powers-of-2 vector
5. Apply `lsb_mask` and embed values into `channels[:n]` in one vectorized operation
6. Write `channels` back into `arr[:, :, :3]` and save with `Image.fromarray(arr)`

Alpha and extra channels are preserved automatically because only `[:, :, :3]` is modified.

### `steganography.py` — `decrypt`

Replace `list(image.getdata())` and the `for pixel in pixels` loop with:

1. `arr = np.array(image, dtype=np.uint8)` — load image as a NumPy array
2. `channels = arr[:, :, :3].reshape(-1)` — flat view of RGB values
3. Extract LSBs via bitwise AND: `lsb_vals = channels & ((1 << lsb_count) - 1)`
4. Unpack each value into `lsb_count` bits using bit shifting, interleaved into a flat `bits` array
5. Join the bits array back to a binary string with `''.join(bits.astype(str))`

Everything after — `struct.unpack`, `from_binary`, and file write — is unchanged.

### `requirements.txt`

Add `numpy`.

---

## What does NOT change

- `to_binary` and `from_binary` helper functions
- CLI argument parsing (`main`)
- The 4-byte length prefix format
- All existing unit tests — they must pass without modification

---

## Invariants

- `len(binary_data)` is always a multiple of 8 (prefix is 32 bits, payload is file bytes × 8). Since `lsb_count` is 1 or 2 (both divide 8), `len(binary_data) // lsb_count` is always exact with no remainder.
- Only RGB channels (indices 0–2) are used for embedding; extra channels (e.g., alpha) are left untouched.
