"""Authentication and PBKDF2-HMAC-SHA256 password hashing utilities."""

import hashlib
import hmac
import secrets
from typing import Optional, Dict, Any

from database.db_connection import DatabaseManager


def hash_password(password: str, salt: Optional[str] = None) -> str:
    """Hash a plaintext password using PBKDF2-HMAC-SHA256 with a random 16-byte hex salt."""
    used_salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        used_salt.encode("utf-8"),
        100_000,
    ).hex()
    return f"{used_salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored 'salt$digest' hash."""
    if not stored_hash or "$" not in stored_hash:
        return False
    salt, expected_digest = stored_hash.split("$", 1)
    candidate_hash = hash_password(password, salt=salt)
    return hmac.compare_digest(candidate_hash, f"{salt}${expected_digest}")


def authenticate_user(
    db: DatabaseManager, identifier: str, password: str
) -> Optional[Dict[str, Any]]:
    """Authenticate a user by username or email and return their profile record."""
    ident = (identifier or "").strip().lower()
    if not ident or not password:
        return None
    row = db.query_one(
        """
        SELECT u.id AS user_id, u.username, u.email, u.full_name, u.password_hash,
               sp.id AS student_id, sp.target_career_name, sp.degree
        FROM users u
        JOIN student_profiles sp ON sp.user_id = u.id
        WHERE LOWER(u.username) = ? OR LOWER(u.email) = ?
        """,
        (ident, ident),
    )
    if not row:
        return None
    if verify_password(password, row.get("password_hash") or ""):
        return row
    return None
