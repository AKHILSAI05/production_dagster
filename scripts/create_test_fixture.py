"""Create a test-only Fernet key and encrypted CSV suitable for this pipeline."""
from pathlib import Path
from cryptography.fernet import Fernet


def main() -> None:
    key = Fernet.generate_key()
    destination = Path("test-data/events.csv.enc")
    destination.parent.mkdir(parents=True, exist_ok=True)
    # One CSV field containing JSON: this matches the starter Bronze COPY contract.
    plaintext = b'payload\n"{\"\"id\"\": 1, \"\"name\"\": \"\"Ada\"\"}"\n"{\"\"id\"\": 2, \"\"name\"\": \"\"Grace\"\"}"\n'
    destination.write_bytes(Fernet(key).encrypt(plaintext))
    print(f"Test Fernet key (copy into src/utils/encryption.py): {key.decode()}")
    print(f"Encrypted test file created: {destination.resolve()}")


if __name__ == "__main__":
    main()
