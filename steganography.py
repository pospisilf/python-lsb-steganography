import argparse
from PIL import Image
import struct
import numpy as np

def main():
    # parsing input arguments
    parser = argparse.ArgumentParser(
        description="""
            Implementation of steganography algorithm for ENC-K semestral project by Filip Pospisil (xpospi27).
            This script is using method of Least Significant Bit (LSB) for hiding file inside bitmap image.   
        """)
    subparsers = parser.add_subparsers(dest="mode", required=True, help="Available modes: 'encrypt' or 'decrypt'.")

    # encrypt mode
    encrypt_parser = subparsers.add_parser(
        'encrypt',
        help='Hide a file inside an image using LSB algorithm.'
    )
    encrypt_parser.add_argument(
        '-f', '--file', required=True,
        help='The file to be hidden inside the image.'
    )
    encrypt_parser.add_argument(
        '-i', '--image', required=True,
        help='The bitmap image that will be used as place for hiding input file.'
    )
    encrypt_parser.add_argument(
        '-o', '--output', required=True,
        help='The name of output image file with the hidden data.'
    )
    encrypt_parser.add_argument(
        '-lsb', '--lsb_count', type=int, choices=[1, 2], default=2,
        help='Optional - Number of bits (1 or 2) used for hiding data. Default mode use 2 bits.'
    )

    # decrypt mode
    decrypt_parser = subparsers.add_parser(
        'decrypt',
        help='Extract a hidden file from an image using LSB algorithm.'
    )
    decrypt_parser.add_argument(
        '-f', '--file', required=True,
        help='The bitmap image containing the hidden data.'
    )
    decrypt_parser.add_argument(
        '-o', '--output', required=True,
        help='The name of output file with extracted data.'
    )
    decrypt_parser.add_argument(
        '-lsb', '--lsb_count', type=int, choices=[1, 2], default=2,
        help='Optional - Number of bits (1 or 2) used for hiding data. Default mode use 2 bits.'
    )

    args = parser.parse_args()

    if args.mode == 'encrypt':
        encrypt(args.file, args.image, args.output, args.lsb_count)
    elif args.mode == 'decrypt':
        decrypt(args.file, args.output, args.lsb_count)

# Convert a bytes object to a binary string.
# Arguments:
#   data: The input bytes data to be converted.
# Returns: 
#   str: A string representing the binary equivalent of the input bytes.
def to_binary(data):
    return ''.join([format(i, "08b") for i in data])

# Convert a binary string back to bytes.
# Arguments:
#   binary_data: The input binary string to be converted.
# Returns: 
#   bytes: A bytes object converted from the binary string.
def from_binary(binary_data):
    byte_array = bytearray()
    for i in range(0, len(binary_data), 8):
        byte_array.append(int(binary_data[i:i+8], 2))
    return bytes(byte_array)

# Encrypt input file into bitmap image.
# Arguments:
#   input_file: Path to the input file to hide.
#   input_image: Path to the bitmap image.
#   output_image: Path to save the image with encrypted file inside.
#   lsb_count: Number of least significant bits to use for hiding data.
# Raises: 
#   ValueError: If the input file is too large to be hidden in the cover image.
def encrypt(input_file, input_image, output_image, lsb_count):
    print(f"Encrypting '{input_file}' into '{input_image}' using {lsb_count} bits in LSB algorithm. Output file: '{output_image}'.")   

    with open(input_file, 'rb') as f:
            file_data = f.read()

    binary_data = to_binary(file_data)
    data_length = len(binary_data)
    length_prefix = to_binary(struct.pack('>I', data_length)) # > means Big Endian, I means unsigned integer (4 bytes)
    binary_data = length_prefix + binary_data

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
    bit_values = bits[:n * lsb_count].reshape(-1, lsb_count) @ powers

    channels[:n] = (channels[:n] & lsb_mask) | bit_values
    arr[:, :, :3] = channels.reshape(arr.shape[0], arr.shape[1], 3)
    Image.fromarray(arr).save(output_image)

    print(f"Data successfully hidden in {output_image}.")

# Decrypt original file from bitmap image.
# Arguments:
#   input_image: Path to the bitmap image with encrypted file inside.
#   output_image: Path to save the decrypted file.
#   lsb_count: Number of least significant bits to use for hiding data.
def decrypt(input_image, output_file, lsb_count):
    print(f"Decrypting '{input_image}' using {lsb_count} bits in LSB algorithm. Output file: '{output_file}'.")

    image = Image.open(input_image)
    arr = np.array(image, dtype=np.uint8)
    channels = arr[:, :, :3].reshape(-1)

    lsb_vals = channels & ((1 << lsb_count) - 1)
    bits = np.zeros(len(lsb_vals) * lsb_count, dtype=np.uint8)
    for i in range(lsb_count):
        bits[i::lsb_count] = (lsb_vals >> (lsb_count - 1 - i)) & 1

    binary_data = (bits + ord('0')).tobytes().decode('ascii')

    length_prefix = binary_data[:32]
    data_length = struct.unpack('>I', from_binary(length_prefix))[0] # > means Big Endian, I means unsigned integer (4 bytes)

    extracted_data = binary_data[32:32 + data_length]
    file_data = from_binary(extracted_data)

    with open(output_file, 'wb') as f:
        f.write(file_data)

    print(f"Data extracted and saved to {output_file}.")

if __name__ == "__main__":
    main()
