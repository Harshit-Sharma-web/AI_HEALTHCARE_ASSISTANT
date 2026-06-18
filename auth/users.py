"""Minimal username/password authentication backed by SQLite."""
from argon2 import PasswordHasher
ph = PasswordHasher()


from typing import Optional

from passlib.context import CryptContext

from database.connection import get_connection

_pwd = CryptContext(
    schemes=["argon2", "bcrypt"],
    deprecated="auto"
)

def register_user(username: str, password: str) -> tuple[bool, str]:
    username = username.strip()

    if len(username) < 3 or len(password) < 6:
        return False, "Username (3+) and password (6+) required."

    conn = get_connection()
    try:
        cur = conn.cursor()

        # check if user exists
        cur.execute(
            "SELECT id FROM users WHERE username = ?",
            (username,)
        )
        if cur.fetchone():
            return False, "Username already exists."

        # ✅ ARGON2 HASH (NO LIMITS, NO TRUNCATION)
        hashed = ph.hash(password)

        cur.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, hashed),
        )

        conn.commit()
        return True, "Account created successfully."

    finally:
        conn.close()


def verify_user(username: str, password: str) -> Optional[int]:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, password_hash FROM users WHERE username = ?",
            (username.strip(),),
        )
        row = cur.fetchone()
        if not row:
            return None
        
        print("Stored hash:", row["password_hash"])
        
        if _pwd.verify(password, row["password_hash"]):
            return int(row["id"])
        return None
    finally:
        conn.close()
