"""Authentication: salted PBKDF2 password hashing + user accounts stored in PostgreSQL."""
import hashlib
import hmac
import re
import secrets
import time
from dataclasses import dataclass
from typing import Dict, Optional

from database import DatabaseManager

ROLES = ("admin", "officer")  # admin = full access, officer = can add/update but not delete
PBKDF2_ITERATIONS = 310_000
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_SECONDS = 60


def hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
    """Return (salt_hex, hash_hex). Passwords are never stored in plain text."""
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return salt.hex(), digest.hex()


def verify_password(password: str, salt_hex: str, hash_hex: str) -> bool:
    _, candidate = hash_password(password, bytes.fromhex(salt_hex))
    return hmac.compare_digest(candidate, hash_hex)  # constant-time comparison


@dataclass(frozen=True)
class User:
    username: str
    full_name: str
    role: str

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"


class AuthManager:
    def __init__(self, db: DatabaseManager) -> None:
        self.db = db
        self._failures: Dict[str, list] = {}  # username -> [count, locked_until]

    def has_users(self) -> bool:
        return self.db.count_users() > 0

    @staticmethod
    def _validate_new_account(username: str, full_name: str, password: str, role: str) -> None:
        if len(full_name.strip()) < 2:
            raise ValueError("Full name must be at least 2 characters.")
        if not re.fullmatch(r"[A-Za-z0-9_.]{3,30}", username.strip()):
            raise ValueError("Username must be 3-30 characters: letters, numbers, '_' or '.'.")
        if len(password) < 8:
            raise ValueError("Password must be at least 8 characters.")
        if password.isdigit() or password.isalpha():
            raise ValueError("Password must mix letters and numbers.")
        if role not in ROLES:
            raise ValueError("Invalid role.")

    def register(self, username: str, full_name: str, password: str, role: str = "officer") -> User:
        self._validate_new_account(username, full_name, password, role)
        username = username.strip().lower()
        if self.db.get_user(username):
            raise ValueError(f"Username '{username}' is already taken.")
        salt, pw_hash = hash_password(password)
        self.db.insert_user(username, full_name.strip(), role, salt, pw_hash)
        return User(username, full_name.strip(), role)

    def authenticate(self, username: str, password: str) -> Optional[User]:
        key = username.strip().lower()
        count, locked_until = self._failures.get(key, [0, 0.0])
        if locked_until > time.time():
            raise PermissionError(
                f"Too many failed attempts. Try again in {int(locked_until - time.time()) + 1} seconds."
            )
        row = self.db.get_user(key)
        ok = False
        if row:
            ok = verify_password(password, row["salt"], row["password_hash"])
        else:  # burn the same CPU time so usernames can't be guessed by timing
            hash_password(password)
        if ok:
            self._failures.pop(key, None)
            return User(row["username"], row["full_name"], row["role"])
        count += 1
        locked_until = time.time() + LOCKOUT_SECONDS if count >= MAX_FAILED_ATTEMPTS else 0.0
        self._failures[key] = [0 if locked_until else count, locked_until]
        return None  # same message for "no such user" and "wrong password"
