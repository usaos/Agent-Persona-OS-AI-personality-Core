import json
import base64
from pathlib import Path
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from .models import IdentityCore


class SecurityManager:
    """L0 Security Manager - RSA signature + Fernet AES encryption"""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.security_dir = self.root / ".security"
        self.rsa_private_key_path = self.security_dir / "rsa_private.pem"
        self.rsa_public_key_path = self.security_dir / "rsa_public.pem"
        self.fernet_key_path = self.security_dir / "fernet.key"
        self.immutable_path = self.root / "CORE" / "IMMUTABLE.json.enc"

    def generate_all_keys(self):
        self.security_dir.mkdir(parents=True, exist_ok=True)

        # Generate RSA 2048 key pair
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )
        self.rsa_private_key_path.write_bytes(
            private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption(),
            )
        )
        self.rsa_public_key_path.write_bytes(
            private_key.public_key().public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            )
        )

        # Generate Fernet AES key
        fernet_key = Fernet.generate_key()
        self.fernet_key_path.write_bytes(fernet_key)

    def _get_fernet(self) -> Fernet:
        key = self.fernet_key_path.read_bytes()
        return Fernet(key)

    def _get_private_key(self):
        return serialization.load_pem_private_key(
            self.rsa_private_key_path.read_bytes(),
            password=None,
        )

    def _get_public_key(self):
        return serialization.load_pem_public_key(
            self.rsa_public_key_path.read_bytes()
        )

    def sign_l0(self, data: bytes) -> bytes:
        private_key = self._get_private_key()
        return private_key.sign(
            data,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH,
            ),
            hashes.SHA256(),
        )

    def verify_l0(self, data: bytes, signature: bytes) -> bool:
        try:
            public_key = self._get_public_key()
            public_key.verify(
                signature,
                data,
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH,
                ),
                hashes.SHA256(),
            )
            return True
        except Exception:
            return False

    def save_immutable_core(self, core: IdentityCore):
        fernet = self._get_fernet()
        core_data = core.model_dump_json().encode("utf-8")
        signature = self.sign_l0(core_data)

        payload = {
            "data": base64.b64encode(core_data).decode("ascii"),
            "signature": base64.b64encode(signature).decode("ascii"),
        }
        encrypted = fernet.encrypt(json.dumps(payload).encode("utf-8"))
        self.immutable_path.parent.mkdir(parents=True, exist_ok=True)
        self.immutable_path.write_bytes(encrypted)

    def load_immutable_core(self) -> IdentityCore | None:
        if not self.immutable_path.exists():
            return None
        try:
            fernet = self._get_fernet()
            encrypted = self.immutable_path.read_bytes()
            payload = json.loads(fernet.decrypt(encrypted).decode("utf-8"))

            core_data = base64.b64decode(payload["data"])
            signature = base64.b64decode(payload["signature"])

            if not self.verify_l0(core_data, signature):
                return None

            return IdentityCore(**json.loads(core_data.decode("utf-8")))
        except Exception:
            return None
