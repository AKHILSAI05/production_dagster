"""Create a Fernet-encrypted file compatible with the Dagster ingestion pipeline.

Run from the project root.  The script deliberately imports the same fixed key
used by ``decrypt_files`` so test files can be decrypted by the pipeline.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from cryptography.fernet import Fernet

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils.encryption import ENCRYPTION_KEY


def encrypt_file(input_path: Path, output_path: Path) -> None:
    """Encrypt ``input_path`` using the pipeline's configured Fernet key."""
    if not input_path.is_file():
        raise FileNotFoundError(f"Input file does not exist: {input_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(Fernet(ENCRYPTION_KEY.encode()).encrypt(input_path.read_bytes()))


def main() -> None:
    parser = argparse.ArgumentParser(description="Encrypt a file for Dagster S3 ingestion.")
    parser.add_argument("input_file", type=Path, help="Plain CSV/text input file")
    parser.add_argument(
        "output_file",
        nargs="?",
        type=Path,
        help="Encrypted output path; defaults to <input filename>.fernet",
    )
    arguments = parser.parse_args()
    output_path = arguments.output_file or arguments.input_file.with_name(
        f"{arguments.input_file.name}.fernet"
    )
    encrypt_file(arguments.input_file, output_path)
    print(f"Encrypted file created: {output_path}")


if __name__ == "__main__":
    main()
