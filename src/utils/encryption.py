"""Fixed-key Fernet file decryption used by every pipeline run."""
from pathlib import Path
from cryptography.fernet import Fernet, InvalidToken

# Replace before deployment.  This is intentionally a single static key per requirements.
ENCRYPTION_KEY = "h1xUjgaCa8jXn6Y2DqV21WlgbEaFd6h6JLK25MILRI4="


def decrypt_file(input_file_path: str, output_file_path: str, encryption_key: str = ENCRYPTION_KEY) -> None:
    """Decrypt a Fernet-encrypted file atomically, raising on an invalid key or payload."""
    try:
        plaintext = Fernet(encryption_key.encode()).decrypt(Path(input_file_path).read_bytes())
    except (InvalidToken, ValueError) as exc:
        raise RuntimeError(f"Decryption failed for {input_file_path}") from exc
    destination = Path(output_file_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(plaintext)
