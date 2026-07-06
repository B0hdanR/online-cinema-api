from passlib.context import CryptContext

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)


def hash_password(password: str) -> str:
    """
    Hash plain password.
    """
    return pwd_context.hash(password)


def verify_password(raw_password: str, hashed_password: str) -> bool:
    """
    Verify a plain-text password against its hashed version and return True or False.
    """
    return pwd_context.verify(raw_password, hashed_password)
