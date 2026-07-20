from cryptography.fernet import Fernet
from src.utils.encryption import decrypt_file

def test_decrypt_file_round_trip(tmp_path):
    key = Fernet.generate_key().decode(); encrypted = tmp_path / "sample.csv.enc"; decrypted = tmp_path / "sample.csv"
    encrypted.write_bytes(Fernet(key.encode()).encrypt(b"id,name\n1,Ada\n"))
    decrypt_file(str(encrypted), str(decrypted), key)
    assert decrypted.read_bytes() == b"id,name\n1,Ada\n"
