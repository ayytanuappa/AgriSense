"""
AgriSense - SQLite Database Persistence Module
Stores fields, analysis histories, alerts, and officer records.
"""

import sqlite3
import json
import hashlib
import re
import secrets
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "agrisense.db")
_PASSWORD_HASH_ITERATIONS = 600_000
_PASSWORD_SALT_BYTES = 16
_PASSWORD_HASH_BYTES = 32


def get_connection() -> sqlite3.Connection:
    """Returns a SQLite connection with dict-like row access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _normalize_email(email: Optional[str]) -> Optional[str]:
    if email is None:
        return None
    if not isinstance(email, str):
        raise ValueError("Email address must be a string.")
    normalized_email = email.strip().lower()
    if not normalized_email:
        return None
    if not re.fullmatch(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+", normalized_email):
        raise ValueError("Enter a valid email address.")
    return normalized_email


def _normalize_phone_number(phone_number: Optional[str]) -> Optional[str]:
    if phone_number is None:
        return None
    if not isinstance(phone_number, str):
        raise ValueError("Phone number must be a string.")
    phone_number = phone_number.strip()
    if not phone_number:
        return None
    if not re.fullmatch(r"\+?[0-9\s().-]+", phone_number):
        raise ValueError("Enter a valid phone number.")

    digits = re.sub(r"[^0-9]", "", phone_number)
    if not 7 <= len(digits) <= 15:
        raise ValueError("Phone number must contain between 7 and 15 digits.")
    return digits


def _validate_indian_mobile_number(phone_number: Optional[str]) -> Optional[str]:
    if phone_number is None or phone_number == "":
        return None
    if not isinstance(phone_number, str):
        raise ValueError("Phone number must be text.")
    if not re.fullmatch(r"[0-9]{10}", phone_number):
        raise ValueError("Phone number must be exactly 10 digits (0-9).")
    return phone_number


def _create_users_indexes(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS users_email_unique_idx
        ON users(email COLLATE NOCASE)
        WHERE email IS NOT NULL
    """)
    conn.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS users_phone_number_unique_idx
        ON users(phone_number)
        WHERE phone_number IS NOT NULL
    """)


def _ensure_users_table(conn: sqlite3.Connection) -> None:
    table_exists = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'users'"
    ).fetchone()
    if not table_exists:
        conn.execute("""
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT,
                phone_number TEXT,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('farmer', 'officer', 'admin')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        _create_users_indexes(conn)
        return

    column_info = {
        row["name"]: row
        for row in conn.execute("PRAGMA table_info(users)").fetchall()
    }
    columns = set(column_info)
    if "email" in columns and "username" in columns:
        raise RuntimeError(
            "Cannot migrate the users table safely: its columns are ambiguous."
        )
    if "email" not in columns and "username" not in columns:
        raise RuntimeError(
            "Cannot migrate the users table safely: no email or username column exists."
        )

    email_source = "email" if "email" in columns else "username"
    has_phone_number = "phone_number" in columns
    email_is_required = bool(column_info[email_source]["notnull"])
    requires_rebuild = (
        email_source != "email"
        or not has_phone_number
        or email_is_required
    )
    if not requires_rebuild:
        _create_users_indexes(conn)
        return

    phone_expression = "phone_number" if has_phone_number else "NULL"
    existing_users = conn.execute(
        f"""
        SELECT id, {email_source} AS account_email, {phone_expression} AS phone_number,
               password_hash, password_salt, role, created_at
        FROM users
        ORDER BY id
        """
    ).fetchall()
    migrated_users = []
    seen_emails = set()
    seen_phone_numbers = set()
    for user in existing_users:
        try:
            email = _normalize_email(user["account_email"])
            phone_number = _normalize_phone_number(user["phone_number"])
        except ValueError as exc:
            raise RuntimeError(
                "Cannot migrate the users table safely: an existing email or phone "
                "number is invalid. No user records were changed."
            ) from exc
        if email_source == "username" and email is None:
            raise RuntimeError(
                "Cannot migrate the users table safely: an existing username is not "
                "an email address. No user records were changed."
            )
        if email is None and phone_number is None:
            raise RuntimeError(
                "Cannot migrate the users table safely: an account has no usable "
                "email or phone number. No user records were changed."
            )
        if email is not None and email in seen_emails:
            raise RuntimeError(
                "Cannot migrate the users table safely: existing email addresses "
                "are duplicates after normalization. No user records were changed."
            )
        if phone_number is not None and phone_number in seen_phone_numbers:
            raise RuntimeError(
                "Cannot migrate the users table safely: existing phone numbers "
                "are duplicates after normalization. No user records were changed."
            )
        if email is not None:
            seen_emails.add(email)
        if phone_number is not None:
            seen_phone_numbers.add(phone_number)
        migrated_users.append((
            user["id"],
            email,
            phone_number,
            user["password_hash"],
            user["password_salt"],
            user["role"],
            user["created_at"],
        ))

    migration_table_exists = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'users__migration'"
    ).fetchone()
    if migration_table_exists:
        raise RuntimeError(
            "Cannot migrate the users table safely: a temporary migration table already exists."
        )

    conn.execute("SAVEPOINT users_contact_migration")
    conn.execute("""
        CREATE TABLE users__migration (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT,
            phone_number TEXT,
            password_hash TEXT NOT NULL,
            password_salt TEXT NOT NULL,
            role TEXT NOT NULL CHECK (role IN ('farmer', 'officer', 'admin')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.executemany(
        """
        INSERT INTO users__migration (
            id, email, phone_number, password_hash, password_salt, role, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        migrated_users,
    )
    conn.execute("DROP TABLE users")
    conn.execute("ALTER TABLE users__migration RENAME TO users")
    _create_users_indexes(conn)
    conn.execute("RELEASE SAVEPOINT users_contact_migration")


def init_db():
    """Initializes SQLite schema and seeds sample fields if empty."""
    with get_connection() as conn:
        cursor = conn.cursor()

        _ensure_users_table(conn)

        # Fields table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS fields (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                farmer_name TEXT,
                village TEXT,
                mandal TEXT,
                district TEXT,
                crop TEXT,
                variety TEXT,
                sowing_date TEXT,
                area_acres REAL,
                coordinates_json TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Analysis History table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS analysis_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                field_id TEXT,
                analysis_date TEXT,
                satellite_image_date TEXT,
                satellite_scene_id TEXT,
                cloud_cover REAL,
                mean_ndvi REAL,
                min_ndvi REAL,
                max_ndvi REAL,
                mean_ndmi REAL,
                mean_ndwi REAL,
                health_status TEXT,
                moisture_status TEXT,
                irrigation_recommendation TEXT,
                advisory_text TEXT,
                weather_condition TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                data_source TEXT NOT NULL DEFAULT 'unverified',
                FOREIGN KEY(field_id) REFERENCES fields(id)
            )
        """)

        # Alerts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                field_id TEXT,
                title TEXT,
                description TEXT,
                severity TEXT,
                timestamp TEXT,
                is_resolved INTEGER DEFAULT 0
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS profile_settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                full_name TEXT NOT NULL,
                village TEXT NOT NULL,
                mobile TEXT NOT NULL,
                preferred_language TEXT NOT NULL,
                gee_project_id TEXT NOT NULL DEFAULT ''
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS farmers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                village TEXT NOT NULL,
                mobile TEXT,
                preferred_language TEXT NOT NULL
                    CHECK (preferred_language IN ('English', 'Telugu')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS farmers_name_village_unique_idx
            ON farmers(lower(trim(full_name)), lower(trim(village)))
        """)

        # Add provenance to existing databases without changing or deleting records.
        analysis_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(analysis_history)").fetchall()
        }
        if "data_source" not in analysis_columns:
            conn.execute(
                "ALTER TABLE analysis_history ADD COLUMN data_source TEXT NOT NULL DEFAULT 'unverified'"
            )

        conn.commit()

        # Check if fields exist; if not, seed realistic Telangana demo farms
        cursor.execute("SELECT COUNT(*) as count FROM fields")
        if cursor.fetchone()["count"] == 0:
            seed_initial_data(conn)


def _validate_password(password: str) -> None:
    if not isinstance(password, str) or not password:
        raise ValueError("Password must be a non-empty string.")


def _hash_password(password: str) -> tuple[str, str]:
    salt = secrets.token_bytes(_PASSWORD_SALT_BYTES)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        _PASSWORD_HASH_ITERATIONS,
        dklen=_PASSWORD_HASH_BYTES,
    )
    return password_hash.hex(), salt.hex()


def _create_user_account(
    email: Optional[str],
    password: str,
    role: str,
    phone_number: Optional[str] = None,
) -> int:
    email = _normalize_email(email)
    phone_number = _validate_indian_mobile_number(phone_number)
    if email is None and phone_number is None:
        raise ValueError("Provide an email address or phone number.")
    _validate_password(password)
    if role not in ("farmer", "officer", "admin"):
        raise ValueError("Invalid user role.")

    password_hash, password_salt = _hash_password(password)
    try:
        with get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO users (email, phone_number, password_hash, password_salt, role)
                VALUES (?, ?, ?, ?, ?)
                """,
                (email, phone_number, password_hash, password_salt, role),
            )
            user_id = cursor.lastrowid
    except sqlite3.IntegrityError as exc:
        error_message = str(exc)
        if "UNIQUE constraint failed: users.email" in error_message:
            raise ValueError("Email address is already registered.") from exc
        if "UNIQUE constraint failed: users.phone_number" in error_message:
            raise ValueError("Phone number is already registered.") from exc
        if "UNIQUE constraint failed" in error_message:
            raise ValueError("Email address or phone number is already registered.") from exc
        raise

    return user_id


def register_user(
    email: Optional[str],
    password: str,
    phone_number: Optional[str] = None,
) -> int:
    """Creates a Farmer account and returns its database ID."""
    return _create_user_account(email, password, "farmer", phone_number)


def get_user_by_email(email: Optional[str]) -> Optional[Dict[str, Any]]:
    """Returns a user record, including its password hash and salt, if found."""
    email = _normalize_email(email)
    if email is None:
        raise ValueError("Provide a valid email address.")
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,),
        ).fetchone()
        return dict(row) if row else None


def get_user_by_phone(phone_number: Optional[str]) -> Optional[Dict[str, Any]]:
    """Returns a user record by normalized phone number, if found."""
    phone_number = _normalize_phone_number(phone_number)
    if phone_number is None:
        raise ValueError("Provide a valid phone number.")
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE phone_number = ?",
            (phone_number,),
        ).fetchone()
        return dict(row) if row else None


def verify_password(password: str, user: Optional[Dict[str, Any]]) -> bool:
    """Checks a password against a user record returned by get_user_by_email."""
    if not isinstance(password, str) or not password or not isinstance(user, dict):
        return False

    stored_hash = user.get("password_hash")
    stored_salt = user.get("password_salt")
    if not isinstance(stored_hash, str) or not isinstance(stored_salt, str):
        return False

    try:
        expected_hash = bytes.fromhex(stored_hash)
        salt = bytes.fromhex(stored_salt)
    except ValueError:
        return False
    if len(expected_hash) != _PASSWORD_HASH_BYTES or len(salt) != _PASSWORD_SALT_BYTES:
        return False

    candidate_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        _PASSWORD_HASH_ITERATIONS,
        dklen=_PASSWORD_HASH_BYTES,
    )
    return secrets.compare_digest(candidate_hash, expected_hash)


def create_officer_account(
    email: Optional[str],
    password: str,
    phone_number: Optional[str] = None,
) -> int:
    """Creates an Officer account; call only from trusted application code."""
    return _create_user_account(email, password, "officer", phone_number)


def create_admin_account(
    email: Optional[str],
    password: str,
    phone_number: Optional[str] = None,
) -> int:
    """Creates an Admin account for explicit, trusted initial setup."""
    return _create_user_account(email, password, "admin", phone_number)


def seed_initial_data(conn: sqlite3.Connection):
    """Seeds realistic field data for demonstration."""
    cursor = conn.cursor()

    demo_fields = [
        (
            "FLD-WGL-01",
            "Green Valley Farm (North Parcel)",
            "Ravi Kumar",
            "Geesugonda",
            "Geesugonda",
            "Warangal Rural",
            "Paddy",
            "Telangana Sona (RNR 15048)",
            "2025-07-20",
            6.8,
            json.dumps([[79.6214, 17.9652], [79.6258, 17.9671], [79.6281, 17.9634], [79.6237, 17.9615], [79.6214, 17.9652]])
        ),
        (
            "FLD-WGL-02",
            "Shivalayam Cotton Block",
            "K. Venkatesh",
            "Geesugonda",
            "Geesugonda",
            "Warangal Rural",
            "Cotton",
            "Bt Cotton Hybrid",
            "2025-06-25",
            5.2,
            json.dumps([[79.6310, 17.9710], [79.6350, 17.9730], [79.6365, 17.9695], [79.6320, 17.9680], [79.6310, 17.9710]])
        ),
        (
            "FLD-KMR-01",
            "Nustulapur Maize Plot",
            "M. Anjaneyulu",
            "Nustulapur",
            "Thimmapur",
            "Karimnagar",
            "Maize",
            "DHM-117",
            "2025-08-01",
            4.5,
            json.dumps([[79.1620, 18.3412], [79.1660, 18.3430], [79.1680, 18.3395], [79.1635, 18.3380], [79.1620, 18.3412]])
        ),
        (
            "FLD-NLG-01",
            "Miryalaguda Canal Belt",
            "S. Nageswara Rao",
            "Aloor",
            "Miryalaguda",
            "Nalgonda",
            "Chilli",
            "Guntur Teja",
            "2025-08-10",
            3.8,
            json.dumps([[79.5620, 16.8710], [79.5660, 16.8725], [79.5675, 16.8690], [79.5630, 16.8675], [79.5620, 16.8710]])
        )
    ]

    cursor.executemany("""
        INSERT INTO fields (id, name, farmer_name, village, mandal, district, crop, variety, sowing_date, area_acres, coordinates_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, demo_fields)

    # Seed sample analysis history for FLD-WGL-01
    sample_history = [
        ("FLD-WGL-01", "2025-10-05", "2025-10-04", "S2A_MSIL2A_20251004T050701_N0500_R019_T44QND", 3.2, 0.48, 0.32, 0.62, 0.14, -0.22, "Moderate", "Moderate Moisture", "Light Maintenance", "Healthy vegetative growth progressing.", "Sunny"),
        ("FLD-WGL-01", "2025-10-10", "2025-10-09", "S2B_MSIL2A_20251009T050659_N0500_R019_T44QND", 4.8, 0.59, 0.41, 0.73, 0.22, -0.24, "Healthy", "Moderate Moisture", "No Irrigation Needed", "Canopy density increased significantly.", "Mild"),
        ("FLD-WGL-01", "2025-10-15", "2025-10-14", "S2A_MSIL2A_20251014T050711_N0500_R019_T44QND", 1.5, 0.68, 0.49, 0.82, 0.28, -0.21, "Healthy", "Moderate Moisture", "No Irrigation Needed", "Peak tillering observed. Vigorous chlorophyll absorption.", "Cozy"),
        ("FLD-WGL-01", "2025-10-20", "2025-10-19", "S2B_MSIL2A_20251019T050709_N0500_R019_T44QND", 2.1, 0.72, 0.52, 0.87, 0.18, -0.23, "Healthy", "Moderate Moisture", "Moderate Irrigation (20-30 mm)", "Slight moisture drop in southern sector. Irrigate in 2-3 days.", "Summer Warmth")
    ]

    cursor.executemany("""
        INSERT INTO analysis_history (field_id, analysis_date, satellite_image_date, satellite_scene_id, cloud_cover, mean_ndvi, min_ndvi, max_ndvi, mean_ndmi, mean_ndwi, health_status, moisture_status, irrigation_recommendation, advisory_text, weather_condition)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, sample_history)

    # Seed initial alerts
    sample_alerts = [
        ("FLD-WGL-01", "Crop Stress Zone Detected", "North-East section of Field 1 shows mild moisture deficit. Consider targeted watering.", "medium", "2 hours ago", 0),
        ("FLD-KMR-01", "Soil Moisture Low", "Nustulapur Maize plot NDMI has dropped to 0.04. Irrigation recommended within 48h.", "high", "5 hours ago", 0),
        ("FLD-WGL-01", "Weather Update: Light Rain", "Rain forecast in 3 days (~12 mm). Plan fertilizer top-dressing accordingly.", "info", "1 day ago", 0)
    ]

    cursor.executemany("""
        INSERT INTO alerts (field_id, title, description, severity, timestamp, is_resolved)
        VALUES (?, ?, ?, ?, ?, ?)
    """, sample_alerts)

    conn.commit()


def get_all_fields() -> List[Dict[str, Any]]:
    """Retrieves all registered farm parcels."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM fields ORDER BY name ASC")
        return [dict(row) for row in cursor.fetchall()]


def get_field_by_id(field_id: str) -> Optional[Dict[str, Any]]:
    """Retrieves single field record by ID."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM fields WHERE id = ?", (field_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def save_field(
    field_id: str,
    name: str,
    farmer_name: str,
    village: str,
    mandal: str,
    district: str,
    crop: str,
    variety: str,
    sowing_date: str,
    area_acres: float,
    coordinates: List[List[float]]
):
    """Inserts or updates a field record."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO fields (id, name, farmer_name, village, mandal, district, crop, variety, sowing_date, area_acres, coordinates_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            field_id, name, farmer_name, village, mandal, district,
            crop, variety, sowing_date, area_acres, json.dumps(coordinates)
        ))
        conn.commit()


def save_analysis_record(record: Dict[str, Any]) -> int:
    """Saves a completed field analysis to history."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO analysis_history (
                field_id, analysis_date, satellite_image_date, satellite_scene_id,
                cloud_cover, mean_ndvi, min_ndvi, max_ndvi, mean_ndmi, mean_ndwi,
                health_status, moisture_status, irrigation_recommendation,
                advisory_text, weather_condition, data_source
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            record.get("field_id"),
            record.get("analysis_date", datetime.now().strftime("%Y-%m-%d")),
            record.get("satellite_image_date"),
            record.get("satellite_scene_id"),
            record.get("cloud_cover", 0.0),
            record.get("mean_ndvi", 0.0),
            record.get("min_ndvi", 0.0),
            record.get("max_ndvi", 0.0),
            record.get("mean_ndmi", 0.0),
            record.get("mean_ndwi", 0.0),
            record.get("health_status"),
            record.get("moisture_status"),
            record.get("irrigation_recommendation"),
            record.get("advisory_text"),
            record.get("weather_condition"),
            record.get("data_source", "unverified")
        ))
        conn.commit()
        return cursor.lastrowid


def get_field_history(field_id: str) -> List[Dict[str, Any]]:
    """Retrieves historical satellite analyses for a field."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM analysis_history
            WHERE field_id = ?
            ORDER BY satellite_image_date ASC
        """, (field_id,))
        return [dict(row) for row in cursor.fetchall()]


def get_active_alerts(field_id: Optional[str] = None) -> List[Dict[str, Any]]:
    """Retrieves active alerts, optionally filtered by field."""
    with get_connection() as conn:
        cursor = conn.cursor()
        if field_id:
            cursor.execute("SELECT * FROM alerts WHERE field_id = ? AND is_resolved = 0 ORDER BY id DESC", (field_id,))
        else:
            cursor.execute("SELECT * FROM alerts WHERE is_resolved = 0 ORDER BY id DESC")
        return [dict(row) for row in cursor.fetchall()]


def get_profile_settings() -> Dict[str, str]:
    """Returns the saved local profile settings or application defaults."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM profile_settings WHERE id = 1")
        row = cursor.fetchone()
        if row:
            return dict(row)

    return {
        "full_name": "Ravi Kumar",
        "village": "Geesugonda, Warangal Rural",
        "mobile": "+91 98765 43210",
        "preferred_language": "English",
        "gee_project_id": os.getenv("EE_PROJECT_ID") or os.getenv("EARTHENGINE_PROJECT", ""),
    }


def get_all_farmers() -> List[Dict[str, Any]]:
    """Returns farmer profiles without exposing authentication records."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, full_name, village, mobile, preferred_language, created_at
            FROM farmers
            ORDER BY full_name COLLATE NOCASE, village COLLATE NOCASE
            """
        ).fetchall()
        return [dict(row) for row in rows]


def save_farmer_profile(
    full_name: str,
    village: str,
    mobile: Optional[str],
    preferred_language: str,
) -> int:
    """Creates a farmer profile without creating an authentication account."""
    if not isinstance(full_name, str) or not full_name.strip():
        raise ValueError("Full Name is required.")
    if not isinstance(village, str) or not village.strip():
        raise ValueError("Village / Town is required.")
    if preferred_language not in ("English", "Telugu"):
        raise ValueError("Select a valid preferred language.")
    if mobile is not None and not isinstance(mobile, str):
        raise ValueError("Mobile Number must be text.")

    normalized_name = full_name.strip()
    normalized_village = village.strip()
    normalized_mobile = _validate_indian_mobile_number(mobile)
    try:
        with get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO farmers (full_name, village, mobile, preferred_language)
                VALUES (?, ?, ?, ?)
                """,
                (
                    normalized_name,
                    normalized_village,
                    normalized_mobile,
                    preferred_language,
                ),
            )
            farmer_id = cursor.lastrowid
    except sqlite3.IntegrityError as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise ValueError(
                "A farmer with this name and village is already registered."
            ) from exc
        raise
    return farmer_id


def save_profile_settings(
    full_name: str,
    village: str,
    mobile: str,
    preferred_language: str,
    gee_project_id: str,
) -> None:
    """Persists the single local profile and satellite project setting."""
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO profile_settings (
                id, full_name, village, mobile, preferred_language, gee_project_id
            ) VALUES (1, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                full_name = excluded.full_name,
                village = excluded.village,
                mobile = excluded.mobile,
                preferred_language = excluded.preferred_language,
                gee_project_id = excluded.gee_project_id
        """, (full_name, village, mobile, preferred_language, gee_project_id))
        conn.commit()


# Automatically initialize schema on import
init_db()
