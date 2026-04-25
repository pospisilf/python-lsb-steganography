# NumPy Pixel Loop Refactor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace Python pixel-by-pixel loops in `encrypt` and `decrypt` with NumPy vectorized operations for a significant performance improvement with no behavioral change.

**Architecture:** Load the image as a NumPy array, flatten the RGB channels to a 1D array, apply bitwise operations in a single vectorized pass, and write back. The 4-byte prefix format, CLI interface, `to_binary`/`from_binary` helpers, and all tests remain unchanged.

**Tech Stack:** Python 3, Pillow, NumPy

---

### Task 1: Add numpy to requirements and install it

**Files:**
- Modify: `requirements.txt`

- [ ] **Step 1: Add numpy to requirements.txt**

The file currently contains only `Pillow`. Replace its contents with:

```
Pillow
numpy
```

- [ ] **Step 2: Install numpy into the existing venv**

```bash
venv/bin/pip install numpy -q
```

Expected: installs without error.

- [ ] **Step 3: Verify numpy is importable**

```bash
venv/bin/python -c "import numpy; print(numpy.__version__)"
```

Expected: prints a version string (e.g. `2.x.x`).

- [ ] **Step 4: Run the test suite to confirm baseline still passes**

```bash
venv/bin/python -m unittest discover -v 2>&1 | tail -10
```

Expected:
```
Ran 6 tests in ...s

OK
```

- [ ] **Step 5: Commit**

```bash
git add requirements.txt
git commit -m "chore: add numpy dependency"
```

---

### Task 2: Refactor `encrypt` pixel loop to NumPy

**Files:**
- Modify: `steganography.py` (lines 1–5 for import, lines 99–133 for the encrypt body)

- [ ] **Step 1: Add numpy import at the top of steganography.py**

Current imports (lines 1–3):
```python
import argparse
from PIL import Image
import struct
```

Replace with:
```python
import argparse
from PIL import Image
import struct
import numpy as np
```

- [ ] **Step 2: Replace the pixel loop in `encrypt`**

Locate the block from `image = Image.open(input_image)` through `new_image.save(output_image)` inside `encrypt` (lines 99–133). Replace it entirely with:

```python
    image = Image.open(input_image)
    arr = np.array(image, dtype=np.uint8)
    available_bits = arr.shape[0] * arr.shape[1] * 3 * lsb_count
    required_bits = len(binary_data)

    if required_bits > available_bits:
        raise ValueError(f"Input file is too big and won't fit into image. {required_bits} bits required but only {available_bits} available.")

    lsb_mask = 0xFF ^ (2**lsb_count - 1)

    channels = arr[:, :, :3].reshape(-1).copy()
    bits = np.frombuffer(binary_data.encode(), dtype=np.uint8) - ord('0')
    n = len(binary_data) // lsb_count
    powers = 2 ** np.arange(lsb_count - 1, -1, -1, dtype=np.uint8)
    bit_values = bits.reshape(-1, lsb_count) @ powers

    channels[:n] = (channels[:n] & lsb_mask) | bit_values
    arr[:, :, :3] = channels.reshape(arr.shape[0], arr.shape[1], 3)
    Image.fromarray(arr).save(output_image)
```

- [ ] **Step 3: Run the full test suite**

```bash
venv/bin/python -m unittest discover -v 2>&1 | tail -10
```

Expected:
```
Ran 6 tests in ...s

OK
```

No `DeprecationWarning` for `getdata` should appear for the encrypt path.

- [ ] **Step 4: Commit**

```bash
git add steganography.py
git commit -m "refactor: replace encrypt pixel loop with numpy vectorized operations"
```

---

### Task 3: Refactor `decrypt` pixel loop to NumPy

**Files:**
- Modify: `steganography.py` (lines ~145–158 for the decrypt pixel loop)

- [ ] **Step 1: Replace the pixel loop in `decrypt`**

Locate the block from `image = Image.open(input_image)` through `extracted_data = binary_data[32:32 + data_length]` inside `decrypt`. Replace it with:

```python
    image = Image.open(input_image)
    arr = np.array(image, dtype=np.uint8)
    channels = arr[:, :, :3].reshape(-1)

    lsb_vals = channels & ((1 << lsb_count) - 1)
    bits = np.zeros(len(lsb_vals) * lsb_count, dtype=np.uint8)
    for i in range(lsb_count):
        bits[i::lsb_count] = (lsb_vals >> (lsb_count - 1 - i)) & 1

    binary_data = ''.join(bits.astype(str))

    length_prefix = binary_data[:32]
    data_length = struct.unpack('>I', from_binary(length_prefix))[0]

    extracted_data = binary_data[32:32 + data_length]
```

The two lines after this (`file_data = from_binary(extracted_data)` and the file write) stay unchanged.

- [ ] **Step 2: Run the full test suite**

```bash
venv/bin/python -m unittest discover -v 2>&1 | tail -10
```

Expected:
```
Ran 6 tests in ...s

OK
```

Neither `encrypt` nor `decrypt` should produce a `DeprecationWarning` for `getdata`.

- [ ] **Step 3: Commit**

```bash
git add steganography.py
git commit -m "refactor: replace decrypt pixel loop with numpy vectorized operations"
```
