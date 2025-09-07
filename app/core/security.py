import hashlib

from passlib.context import CryptContext

pwd_context = CryptContext(schemes=['bcrypt'], deprecated='auto')


def hash_api_key(api_key: str) -> str:
    """Hash an API key using SHA256 for consistent hashing."""
    # Use SHA256 instead of bcrypt for consistent hashing
    # This allows us to find existing sessions with the same API key
    return hashlib.sha256(api_key.encode()).hexdigest()
