from datetime import datetime, timedelta, timezone
from jose import jwt
from cryptography.fernet import Fernet
import os
import secrets
import base64
import bcrypt

SECRET_KEY = os.getenv("SECRET_KEY", secrets.token_hex(32))
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24

_ENCRYPTION_KEY = None


def _get_encryption_key() -> bytes:
    global _ENCRYPTION_KEY
    if _ENCRYPTION_KEY is None:
        key_str = os.getenv("ENCRYPTION_KEY")
        if key_str:
            _ENCRYPTION_KEY = key_str.encode() if isinstance(key_str, str) else key_str
        else:
            _ENCRYPTION_KEY = Fernet.generate_key()
    return _ENCRYPTION_KEY


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))


def get_password_hash(password: str) -> str:
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_access_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except Exception:
        return None


def generate_api_key(prefix: str = "sk-ai-gw") -> str:
    random_part = base64.urlsafe_b64encode(secrets.token_bytes(24)).decode().rstrip("=")
    return f"{prefix}-{random_part}"


def encrypt_api_key(api_key: str) -> str:
    f = Fernet(_get_encryption_key())
    return f.encrypt(api_key.encode()).decode()


def decrypt_api_key(encrypted_key: str) -> str:
    f = Fernet(_get_encryption_key())
    return f.decrypt(encrypted_key.encode()).decode()
