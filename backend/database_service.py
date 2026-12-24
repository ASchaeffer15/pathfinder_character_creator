"""
PostgreSQL (Render / Neon / Supabase) & Local SQLite Persistence Service
Handles user authentication (scrypt password hashing + revocable DB-backed HttpOnly sessions)
and per-user Pathfinder 2e character storage with a strict maximum of 3 saved characters per user.
"""

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
DEFAULT_SQLITE_PATH = os.path.join(DATA_DIR, "characters.db")

MAX_CHARACTERS_PER_USER = 3
MAX_CHARACTER_JSON_BYTES = 512 * 1024  # 512 KB safety cap per character sheet
SESSION_DURATION_DAYS = 30
SESSION_COOKIE_NAME = "pf2e_session"

_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _iso_now() -> str:
    return _utcnow().isoformat()


def hash_password(password: str) -> str:
    """Hashes a password using memory-hard scrypt with a random 16-byte salt."""
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verifies a plaintext password against a stored scrypt hash in constant time."""
    try:
        scheme, salt_hex, dk_hex = stored_hash.split("$", 2)
        if scheme != "scrypt":
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(dk_hex)
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _normalize_database_url(url: Optional[str]) -> Optional[str]:
    cleaned = (url or "").strip()
    if not cleaned:
        return None
    if cleaned.startswith("postgres://"):
        cleaned = "postgresql://" + cleaned[len("postgres://"):]
    return cleaned


class CharacterVaultService:
    """
    Stores user accounts, session tokens, and up to 3 PF2e character sheets per user.
    Uses PostgreSQL automatically when DATABASE_URL is configured (e.g., Render Postgres),
    or falls back to a local SQLite database at data/characters.db for zero-config local use.
    """

    def __init__(self, database_url: Optional[str] = None, sqlite_path: Optional[str] = None):
        self._lock = threading.RLock()
        self.database_url = _normalize_database_url(
            database_url if database_url is not None else os.getenv("DATABASE_URL")
        )
        self.sqlite_path = sqlite_path or DEFAULT_SQLITE_PATH
        self._initialized = False

    @property
    def is_postgres(self) -> bool:
        return bool(self.database_url and self.database_url.startswith("postgresql://"))

    @property
    def backend_label(self) -> str:
        return "PostgreSQL" if self.is_postgres else "Local SQLite"

    def _connect(self):
        if self.is_postgres:
            try:
                import psycopg
                from psycopg.rows import dict_row
            except ImportError as e:
                raise RuntimeError(
                    "DATABASE_URL is set to PostgreSQL, but 'psycopg' is not installed. "
                    "Install it with: pip install 'psycopg[binary]'"
                ) from e

            conn_url = self.database_url
            # External Render Postgres URLs require SSL; internal URLs accept prefer/require
            if "sslmode=" not in conn_url and "localhost" not in conn_url and "127.0.0.1" not in conn_url:
                sep = "&" if "?" in conn_url else "?"
                conn_url = f"{conn_url}{sep}sslmode=prefer"
            return psycopg.connect(conn_url, row_factory=dict_row, connect_timeout=10)

        os.makedirs(os.path.dirname(os.path.abspath(self.sqlite_path)), exist_ok=True)
        conn = sqlite3.connect(self.sqlite_path, timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _ph(self) -> str:
        """Returns the parameter placeholder for the active DB driver."""
        return "%s" if self.is_postgres else "?"

    def ensure_initialized(self) -> None:
        if self._initialized:
            return
        with self._lock:
            if self._initialized:
                return
            conn = self._connect()
            try:
                with conn:
                    cur = conn.cursor()
                    cur.execute(
                        """
                        CREATE TABLE IF NOT EXISTS users (
                            id TEXT PRIMARY KEY,
                            email TEXT UNIQUE NOT NULL,
                            display_name TEXT NOT NULL,
                            password_hash TEXT NOT NULL,
                            created_at TEXT NOT NULL
                        )
                        """
                    )
                    cur.execute(
                        """
                        CREATE TABLE IF NOT EXISTS sessions (
                            token_hash TEXT PRIMARY KEY,
                            user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                            created_at TEXT NOT NULL,
                            expires_at TEXT NOT NULL
                        )
                        """
                    )
                    cur.execute(
                        """
                        CREATE TABLE IF NOT EXISTS characters (
                            id TEXT PRIMARY KEY,
                            user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                            name TEXT NOT NULL,
                            level INTEGER NOT NULL DEFAULT 1,
                            ancestry TEXT NOT NULL DEFAULT '',
                            class_name TEXT NOT NULL DEFAULT '',
                            character_json TEXT NOT NULL,
                            created_at TEXT NOT NULL,
                            updated_at TEXT NOT NULL
                        )
                        """
                    )
                    cur.execute(
                        "CREATE INDEX IF NOT EXISTS idx_characters_user_id ON characters(user_id)"
                    )
                    cur.execute(
                        "CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id)"
                    )
                self._initialized = True
            finally:
                conn.close()

    # ------------------------------------------------------------------
    # Authentication
    # ------------------------------------------------------------------
    def register_user(self, email: str, password: str, display_name: str = "") -> Tuple[Dict[str, Any], str]:
        self.ensure_initialized()
        clean_email = (email or "").strip().lower()
        if not clean_email or not _EMAIL_RE.match(clean_email) or len(clean_email) > 254:
            raise ValueError("Please enter a valid email address.")
        if not password or len(password) < 8:
            raise ValueError("Password must be at least 8 characters long.")
        if len(password) > 128:
            raise ValueError("Password must be 128 characters or fewer.")

        clean_name = (display_name or "").strip() or clean_email.split("@")[0]
        clean_name = clean_name[:60]

        user_id = str(uuid.uuid4())
        pw_hash = hash_password(password)
        now = _iso_now()
        raw_token = secrets.token_urlsafe(32)
        token_hash = _hash_token(raw_token)
        expires_at = (_utcnow() + timedelta(days=SESSION_DURATION_DAYS)).isoformat()
        ph = self._ph()

        conn = self._connect()
        try:
            with conn:
                cur = conn.cursor()
                cur.execute(f"SELECT id FROM users WHERE email = {ph}", (clean_email,))
                if cur.fetchone() is not None:
                    raise PermissionError("An account with this email already exists. Please sign in instead.")

                cur.execute(
                    f"INSERT INTO users (id, email, display_name, password_hash, created_at) "
                    f"VALUES ({ph}, {ph}, {ph}, {ph}, {ph})",
                    (user_id, clean_email, clean_name, pw_hash, now),
                )
                cur.execute(
                    f"INSERT INTO sessions (token_hash, user_id, created_at, expires_at) "
                    f"VALUES ({ph}, {ph}, {ph}, {ph})",
                    (token_hash, user_id, now, expires_at),
                )
            return (
                {"id": user_id, "email": clean_email, "display_name": clean_name, "created_at": now},
                raw_token,
            )
        finally:
            conn.close()

    def login_user(self, email: str, password: str) -> Tuple[Dict[str, Any], str]:
        self.ensure_initialized()
        clean_email = (email or "").strip().lower()
        if not clean_email or not password:
            raise ValueError("Email and password are required.")

        ph = self._ph()
        conn = self._connect()
        try:
            with conn:
                cur = conn.cursor()
                cur.execute(
                    f"SELECT id, email, display_name, password_hash, created_at FROM users WHERE email = {ph}",
                    (clean_email,),
                )
                row = cur.fetchone()
                if row is None or not verify_password(password, row["password_hash"]):
                    raise PermissionError("Invalid email or password.")

                raw_token = secrets.token_urlsafe(32)
                token_hash = _hash_token(raw_token)
                now = _iso_now()
                expires_at = (_utcnow() + timedelta(days=SESSION_DURATION_DAYS)).isoformat()
                cur.execute(
                    f"INSERT INTO sessions (token_hash, user_id, created_at, expires_at) "
                    f"VALUES ({ph}, {ph}, {ph}, {ph})",
                    (token_hash, row["id"], now, expires_at),
                )
                return (
                    {
                        "id": row["id"],
                        "email": row["email"],
                        "display_name": row["display_name"],
                        "created_at": row["created_at"],
                    },
                    raw_token,
                )
        finally:
            conn.close()

    def get_user_by_session(self, raw_token: Optional[str]) -> Optional[Dict[str, Any]]:
        if not raw_token or not raw_token.strip():
            return None
        self.ensure_initialized()
        token_hash = _hash_token(raw_token.strip())
        ph = self._ph()

        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(
                f"SELECT u.id, u.email, u.display_name, u.created_at, s.expires_at "
                f"FROM sessions s JOIN users u ON s.user_id = u.id "
                f"WHERE s.token_hash = {ph}",
                (token_hash,),
            )
            row = cur.fetchone()
            if row is None:
                return None

            expires_at = datetime.fromisoformat(row["expires_at"])
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            if expires_at < _utcnow():
                with conn:
                    conn.execute(f"DELETE FROM sessions WHERE token_hash = {ph}", (token_hash,))
                return None

            return {
                "id": row["id"],
                "email": row["email"],
                "display_name": row["display_name"],
                "created_at": row["created_at"],
            }
        finally:
            conn.close()

    def logout_session(self, raw_token: Optional[str]) -> None:
        if not raw_token:
            return
        self.ensure_initialized()
        token_hash = _hash_token(raw_token.strip())
        ph = self._ph()
        conn = self._connect()
        try:
            with conn:
                cur = conn.cursor()
                cur.execute(f"DELETE FROM sessions WHERE token_hash = {ph}", (token_hash,))
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Per-User Character Storage (Max 3 Characters Per User)
    # ------------------------------------------------------------------
    @staticmethod
    def _extract_character_meta(character_data: Dict[str, Any]) -> Tuple[str, int, str, str, str]:
        if not isinstance(character_data, dict):
            raise ValueError("character_data must be a JSON object.")
        serialized = json.dumps(character_data, ensure_ascii=False)
        if len(serialized.encode("utf-8")) > MAX_CHARACTER_JSON_BYTES:
            raise ValueError("Character sheet exceeds maximum allowed size (512 KB).")

        name = str(character_data.get("name") or "Unnamed Adventurer").strip()[:120] or "Unnamed Adventurer"
        try:
            level = max(1, min(20, int(character_data.get("level") or 1)))
        except (TypeError, ValueError):
            level = 1
        ancestry = str(character_data.get("ancestry") or "").strip()[:80]
        class_name = str(character_data.get("class") or character_data.get("class_name") or "").strip()[:80]
        return name, level, ancestry, class_name, serialized

    @staticmethod
    def _row_to_character(row: Any) -> Dict[str, Any]:
        try:
            char_data = json.loads(row["character_json"])
        except Exception:
            char_data = {}
        return {
            "id": row["id"],
            "name": row["name"],
            "level": row["level"],
            "ancestry": row["ancestry"],
            "class_name": row["class_name"],
            "character_data": char_data,
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def list_characters(self, user_id: str) -> List[Dict[str, Any]]:
        self.ensure_initialized()
        ph = self._ph()
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(
                f"SELECT id, name, level, ancestry, class_name, character_json, created_at, updated_at "
                f"FROM characters WHERE user_id = {ph} ORDER BY updated_at DESC",
                (user_id,),
            )
            return [self._row_to_character(r) for r in cur.fetchall()]
        finally:
            conn.close()

    def count_characters(self, user_id: str) -> int:
        self.ensure_initialized()
        ph = self._ph()
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(f"SELECT COUNT(*) AS cnt FROM characters WHERE user_id = {ph}", (user_id,))
            row = cur.fetchone()
            return int(row["cnt"] if row else 0)
        finally:
            conn.close()

    def create_character(self, user_id: str, character_data: Dict[str, Any]) -> Dict[str, Any]:
        self.ensure_initialized()
        name, level, ancestry, class_name, serialized = self._extract_character_meta(character_data)
        char_id = str(uuid.uuid4())
        now = _iso_now()
        ph = self._ph()

        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cur = conn.cursor()
                    # Lock the user's row in PostgreSQL so concurrent requests cannot exceed MAX_CHARACTERS_PER_USER
                    if self.is_postgres:
                        cur.execute(f"SELECT id FROM users WHERE id = {ph} FOR UPDATE", (user_id,))
                    cur.execute(f"SELECT COUNT(*) AS cnt FROM characters WHERE user_id = {ph}", (user_id,))
                    count = int(cur.fetchone()["cnt"])
                    if count >= MAX_CHARACTERS_PER_USER:
                        raise OverflowError(
                            f"Character limit reached ({MAX_CHARACTERS_PER_USER}/{MAX_CHARACTERS_PER_USER}). "
                            "Update an existing character slot or delete one to create a new character."
                        )

                    cur.execute(
                        f"INSERT INTO characters "
                        f"(id, user_id, name, level, ancestry, class_name, character_json, created_at, updated_at) "
                        f"VALUES ({ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph})",
                        (char_id, user_id, name, level, ancestry, class_name, serialized, now, now),
                    )
                return {
                    "id": char_id,
                    "name": name,
                    "level": level,
                    "ancestry": ancestry,
                    "class_name": class_name,
                    "character_data": character_data,
                    "created_at": now,
                    "updated_at": now,
                }
            finally:
                conn.close()

    def update_character(self, user_id: str, char_id: str, character_data: Dict[str, Any]) -> Dict[str, Any]:
        self.ensure_initialized()
        name, level, ancestry, class_name, serialized = self._extract_character_meta(character_data)
        now = _iso_now()
        ph = self._ph()

        conn = self._connect()
        try:
            with conn:
                cur = conn.cursor()
                cur.execute(
                    f"SELECT created_at FROM characters WHERE id = {ph} AND user_id = {ph}",
                    (char_id, user_id),
                )
                existing = cur.fetchone()
                if existing is None:
                    raise KeyError("Character slot not found.")

                cur.execute(
                    f"UPDATE characters "
                    f"SET name = {ph}, level = {ph}, ancestry = {ph}, class_name = {ph}, "
                    f"character_json = {ph}, updated_at = {ph} "
                    f"WHERE id = {ph} AND user_id = {ph}",
                    (name, level, ancestry, class_name, serialized, now, char_id, user_id),
                )
            return {
                "id": char_id,
                "name": name,
                "level": level,
                "ancestry": ancestry,
                "class_name": class_name,
                "character_data": character_data,
                "created_at": existing["created_at"],
                "updated_at": now,
            }
        finally:
            conn.close()

    def delete_character(self, user_id: str, char_id: str) -> bool:
        self.ensure_initialized()
        ph = self._ph()
        conn = self._connect()
        try:
            with conn:
                cur = conn.cursor()
                cur.execute(
                    f"DELETE FROM characters WHERE id = {ph} AND user_id = {ph}",
                    (char_id, user_id),
                )
                return cur.rowcount > 0
        finally:
            conn.close()


# Singleton instance
character_vault = CharacterVaultService()
