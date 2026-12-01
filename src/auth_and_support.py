"""
Authentication, User Management, and Feedback/Support Dispatch System.
Handles user registration, login, profile persistence, and support ticket/email dispatch.
"""

import os
import sqlite3
import hashlib
import secrets
import json
import urllib.request
import urllib.error
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Tuple

class AuthAndSupportManager:
    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            db_path = os.path.join(base_dir, "data", "users_and_support.db")
        self.db_path = db_path
        self._init_db()

    def _hash_password(self, password: str, salt: str = "AgriSage_Secure_Salt_2026") -> str:
        return hashlib.sha256((password + salt).encode("utf-8")).hexdigest()

    def _init_db(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        
        # User accounts table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT DEFAULT 'Agronomist / Farmer',
                region TEXT DEFAULT 'General',
                state TEXT DEFAULT '',
                district TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)

        # Backwards-compatible migration for existing databases
        cur.execute("PRAGMA table_info(users)")
        existing_cols = {row[1] for row in cur.fetchall()}
        if "state" not in existing_cols:
            cur.execute("ALTER TABLE users ADD COLUMN state TEXT DEFAULT ''")
        if "district" not in existing_cols:
            cur.execute("ALTER TABLE users ADD COLUMN district TEXT DEFAULT ''")

        # Support messages & queries table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS support_tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                sender_name TEXT NOT NULL,
                sender_email TEXT NOT NULL,
                subject TEXT NOT NULL,
                category TEXT NOT NULL,
                message TEXT NOT NULL,
                target_admin_email TEXT NOT NULL,
                email_status TEXT DEFAULT 'Logged in DB',
                resolution_status TEXT DEFAULT 'Open'
            )
        """)

        # App Configuration / Settings table (for admin email address storage)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS system_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        # Remember-me persistent session tokens (stores ONLY SHA-256 hash of random token)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS remember_tokens (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                expires_at TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        conn.commit()

        # Seed default admin user and default support email placeholder if not exists
        try:
            default_pwd_hash = self._hash_password("admin123")
            cur.execute("""
                INSERT OR IGNORE INTO users (username, full_name, email, password_hash, role, region, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, ("admin", "Dr. AgriSage Administrator", "admin@agrisage.org", default_pwd_hash, "System Admin", "National", datetime.now().isoformat()))
            
            # Seed default demo farmer
            demo_pwd_hash = self._hash_password("farmer123")
            cur.execute("""
                INSERT OR IGNORE INTO users (username, full_name, email, password_hash, role, region, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, ("farmer_demo", "Ramesh Kumar (Demo Farmer)", "ramesh.farmer@example.com", demo_pwd_hash, "Progressive Farmer", "Punjab Alluvial Plain", datetime.now().isoformat()))

            # Seed admin target support email placeholder (preserve admin overrides)
            cur.execute("""
                INSERT OR IGNORE INTO system_settings (key, value, updated_at)
                VALUES (?, ?, ?)
            """, ("admin_support_email", "mid81759@gmail.com", datetime.now().isoformat()))

            conn.commit()
        except Exception:
            pass
        finally:
            conn.close()

    def register_user(self, username: str, full_name: str, email: str, password: str,
                      role: str = "Agronomist / Farmer", region: str = "Not Specified",
                      state: str = "", district: str = "") -> Tuple[bool, str]:
        username = username.strip().lower()
        email = email.strip().lower()
        if not username or not password or not email:
            return False, "Username, email, and password are required."
        if len(password) < 4:
            return False, "Password should be at least 4 characters long."

        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        pwd_hash = self._hash_password(password)
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        try:
            cur.execute("""
                INSERT INTO users (username, full_name, email, password_hash, role, region, state, district, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (username, full_name.strip(), email, pwd_hash, role, region, state.strip(), district.strip(), now_str))
            conn.commit()
            return True, "Registration successful! You can now log in."
        except sqlite3.IntegrityError as e:
            if "users.username" in str(e):
                return False, f"Username '{username}' already exists. Please pick another."
            elif "users.email" in str(e):
                return False, f"Email '{email}' is already registered."
            else:
                return False, "User with this username or email already exists."
        finally:
            conn.close()

    def authenticate_user(self, username_or_email: str, password: str) -> Optional[Dict[str, Any]]:
        target = username_or_email.strip().lower()
        pwd_hash = self._hash_password(password)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        cur.execute("""
            SELECT id, username, full_name, email, role, region, state, district, created_at
            FROM users
            WHERE (LOWER(username) = ? OR LOWER(email) = ?) AND password_hash = ?
        """, (target, target, pwd_hash))

        row = cur.fetchone()
        conn.close()

        if row:
            return dict(row)
        return None

    def authenticate_admin(self, username_or_email: str, password: str) -> Tuple[Optional[Dict[str, Any]], str]:
        """Authenticate an administrator account and verify System Admin privileges."""
        user = self.authenticate_user(username_or_email, password)
        if not user:
            return None, "Invalid administrator username/email or password."
        if user.get("role") != "System Admin":
            return None, "Access denied: this account does not have System Admin privileges."
        return user, "Admin authentication successful."

    def get_all_users(self):
        """Return all registered users (excluding password hashes)."""
        import pandas as pd
        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql_query(
            "SELECT id, username, full_name, email, role, state, district, region, created_at FROM users ORDER BY id DESC",
            conn
        )
        conn.close()
        return df

    def delete_user(self, user_id: int) -> Tuple[bool, str]:
        """Delete a non-admin user account by ID."""
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT username, role FROM users WHERE id = ?", (int(user_id),))
        row = cur.fetchone()
        if not row:
            conn.close()
            return False, f"User ID {user_id} not found."
        if row[0] == "admin" or row[1] == "System Admin":
            conn.close()
            return False, "System Admin accounts cannot be deleted."
        cur.execute("DELETE FROM users WHERE id = ?", (int(user_id),))
        conn.commit()
        conn.close()
        return True, f"User '{row[0]}' removed successfully."

    def reset_user_password(self, user_id: int, new_password: str) -> Tuple[bool, str]:
        """Reset a user's password (admin action)."""
        if not new_password or len(new_password) < 4:
            return False, "New password must be at least 4 characters long."
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT username FROM users WHERE id = ?", (int(user_id),))
        row = cur.fetchone()
        if not row:
            conn.close()
            return False, f"User ID {user_id} not found."
        pwd_hash = self._hash_password(new_password)
        cur.execute("UPDATE users SET password_hash = ? WHERE id = ?", (pwd_hash, int(user_id)))
        conn.commit()
        conn.close()
        return True, f"Password reset successfully for '{row[0]}'."

    def update_user_role(self, user_id: int, new_role: str) -> Tuple[bool, str]:
        """Update a user's role (protects primary 'admin' account)."""
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT username FROM users WHERE id = ?", (int(user_id),))
        row = cur.fetchone()
        if not row:
            conn.close()
            return False, f"User ID {user_id} not found."
        if row[0] == "admin" and new_role != "System Admin":
            conn.close()
            return False, "Primary 'admin' account role cannot be downgraded."
        cur.execute("UPDATE users SET role = ? WHERE id = ?", (new_role, int(user_id)))
        conn.commit()
        conn.close()
        return True, f"Role updated to '{new_role}' for '{row[0]}'."

    def update_user_profile(
        self, user_id: int, full_name: str, email: str, role: str, region: str,
        state: str = "", district: str = ""
    ) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Allow a logged-in user to update their own profile details."""
        full_name = full_name.strip()
        email = email.strip().lower()
        region = (region or "Not Specified").strip()
        state = (state or "").strip()
        district = (district or "").strip()
        if not full_name:
            return False, "Full name cannot be empty.", None
        if not email or "@" not in email or "." not in email:
            return False, "Please enter a valid email address.", None

        allowed_roles = {
            "Farmer / Cultivator",
            "Agronomist / Scientist",
            "Soil Testing Lab Analyst",
            "Extension Officer",
            "Progressive Farmer",
            "Agronomist / Farmer",
        }
        if role not in allowed_roles:
            return False, "Invalid role selection.", None

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        try:
            cur.execute("SELECT id, role FROM users WHERE id = ?", (int(user_id),))
            existing = cur.fetchone()
            if not existing:
                return False, "User account not found.", None

            # Preserve System Admin role if somehow invoked by an admin
            final_role = "System Admin" if existing["role"] == "System Admin" else role

            cur.execute(
                "UPDATE users SET full_name = ?, email = ?, role = ?, region = ?, state = ?, district = ? WHERE id = ?",
                (full_name, email, final_role, region, state, district, int(user_id)),
            )
            conn.commit()
            cur.execute(
                "SELECT id, username, full_name, email, role, region, state, district, created_at FROM users WHERE id = ?",
                (int(user_id),),
            )
            updated_row = cur.fetchone()
            return True, "Profile updated successfully!", dict(updated_row) if updated_row else None
        except sqlite3.IntegrityError:
            return False, f"Email '{email}' is already linked to another account.", None
        finally:
            conn.close()

    def change_user_password(
        self, user_id: int, current_password: str, new_password: str
    ) -> Tuple[bool, str]:
        """Allow a logged-in user to change their password after verifying the current password."""
        if not current_password or not new_password:
            return False, "Please fill in both your current and new password."
        if len(new_password) < 4:
            return False, "New password must be at least 4 characters long."
        if current_password == new_password:
            return False, "New password must be different from your current password."

        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT password_hash FROM users WHERE id = ?", (int(user_id),))
        row = cur.fetchone()
        if not row:
            conn.close()
            return False, "User account not found."
        if row[0] != self._hash_password(current_password):
            conn.close()
            return False, "Current password is incorrect."

        cur.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (self._hash_password(new_password), int(user_id)),
        )
        cur.execute("DELETE FROM remember_tokens WHERE user_id = ?", (int(user_id),))
        conn.commit()
        conn.close()
        return True, "Password updated successfully!"

    def create_remember_token(self, user_id: int, days: int = 7) -> Optional[str]:
        """Create a random persistent session token for non-admin users; stores only its SHA-256 hash."""
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT role FROM users WHERE id = ?", (int(user_id),))
        row = cur.fetchone()
        if not row or row[0] == "System Admin":
            conn.close()
            return None

        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        now = datetime.now()
        expires = now + timedelta(days=days)

        # Clean expired tokens & insert new token
        cur.execute("DELETE FROM remember_tokens WHERE expires_at < ?", (now.isoformat(),))
        cur.execute(
            "INSERT INTO remember_tokens (token_hash, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
            (token_hash, int(user_id), expires.isoformat(), now.isoformat()),
        )
        conn.commit()
        conn.close()
        return raw_token

    def authenticate_remember_token(self, raw_token: str) -> Optional[Dict[str, Any]]:
        """Validate a browser remember-me cookie token and return the non-admin user dict if valid."""
        if not raw_token or len(raw_token.strip()) < 16:
            return None
        token_hash = hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()
        now_iso = datetime.now().isoformat()

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(
            "SELECT user_id, expires_at FROM remember_tokens WHERE token_hash = ?",
            (token_hash,),
        )
        trow = cur.fetchone()
        if not trow:
            conn.close()
            return None
        if trow["expires_at"] < now_iso:
            cur.execute("DELETE FROM remember_tokens WHERE token_hash = ?", (token_hash,))
            conn.commit()
            conn.close()
            return None

        cur.execute(
            "SELECT id, username, full_name, email, role, region, state, district, created_at FROM users WHERE id = ?",
            (int(trow["user_id"]),),
        )
        urow = cur.fetchone()
        conn.close()
        if urow and urow["role"] != "System Admin":
            return dict(urow)
        return None

    def revoke_remember_token(self, raw_token: str) -> None:
        """Revoke a specific remember-me token on logout."""
        if not raw_token:
            return
        token_hash = hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("DELETE FROM remember_tokens WHERE token_hash = ?", (token_hash,))
        conn.commit()
        conn.close()

    def revoke_all_user_tokens(self, user_id: int) -> None:
        """Revoke all persistent tokens for a given user."""
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("DELETE FROM remember_tokens WHERE user_id = ?", (int(user_id),))
        conn.commit()
        conn.close()

    def update_ticket_status(self, ticket_id: int, new_status: str) -> bool:
        """Update resolution status of a support ticket (Open / In Progress / Resolved)."""
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(
            "UPDATE support_tickets SET resolution_status = ? WHERE id = ?",
            (new_status, int(ticket_id))
        )
        updated = cur.rowcount > 0
        conn.commit()
        conn.close()
        return updated

    def get_system_stats(self) -> Dict[str, int]:
        """Return summary counts of users and support tickets for the Admin Dashboard."""
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM users")
        total_users = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM support_tickets")
        total_tickets = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM support_tickets WHERE resolution_status != 'Resolved'")
        open_tickets = cur.fetchone()[0]
        conn.close()
        return {
            "total_users": total_users,
            "total_tickets": total_tickets,
            "open_tickets": open_tickets
        }

    def get_admin_support_email(self) -> str:
        """Fetch configured support recipient email address."""
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT value FROM system_settings WHERE key = 'admin_support_email'")
        row = cur.fetchone()
        conn.close()
        if row and row[0]:
            return row[0]
        return "mid81759@gmail.com"

    def set_admin_support_email(self, new_email: str) -> bool:
        """Update the email address where all user queries and support tickets will arrive."""
        new_email = new_email.strip()
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO system_settings (key, value, updated_at)
            VALUES ('admin_support_email', ?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
        """, (new_email, datetime.now().isoformat()))
        conn.commit()
        conn.close()
        return True

    def send_via_emailjs(self, service_id: str, template_id: str, public_key: str,
                          template_params: Dict[str, Any],
                          private_key: str = "") -> Tuple[bool, str]:
        """
        Direct REST dispatch via EmailJS API.
        Supports EmailJS Strict Mode by including accessToken (Private Key) when configured.
        """
        url = "https://api.emailjs.com/api/v1.0/email/send"
        payload: Dict[str, Any] = {
            "service_id": service_id,
            "template_id": template_id,
            "user_id": public_key,
            "template_params": template_params
        }
        if private_key and private_key.strip():
            payload["accessToken"] = private_key.strip()
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Content-Type": "application/json",
                "User-Agent": "BhooMedha-Support/1.0"
            }
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                if response.status in (200, 201):
                    return True, "Email sent successfully via EmailJS"
                return False, f"EmailJS status {response.status}"
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")
            return False, f"EmailJS HTTP error {e.code}: {err_body}"
        except Exception as e:
            return False, f"EmailJS error: {str(e)}"

    def submit_support_ticket(self, sender_name: str, sender_email: str, subject: str,
                              category: str, message: str,
                              emailjs_config: Optional[Dict[str, str]] = None,
                              smtp_config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Record the support ticket locally in SQLite database and attempt to dispatch
        an email notification to the designated admin email via EmailJS or SMTP.
        """
        target_admin_email = self.get_admin_support_email()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        email_status = "Recorded in DB (mid81759@gmail.com)"
        dispatch_error = None

        # 1. First Attempt: EmailJS REST Service if keys configured
        if emailjs_config and emailjs_config.get("service_id") and emailjs_config.get("template_id") and emailjs_config.get("public_key"):
            ok, emsg = self.send_via_emailjs(
                service_id=emailjs_config["service_id"],
                template_id=emailjs_config["template_id"],
                public_key=emailjs_config["public_key"],
                private_key=emailjs_config.get("private_key", ""),
                template_params={
                    "to_email": target_admin_email,
                    "name": sender_name,
                    "from_name": sender_name,
                    "from_email": sender_email,
                    "reply_to": sender_email,
                    "category": category,
                    "subject": subject,
                    "message": message,
                    "time": now_str,
                    "timestamp": now_str
                }
            )
            if ok:
                email_status = f"Dispatched via EmailJS to {target_admin_email}"
            else:
                dispatch_error = emsg
                email_status = f"EmailJS delivery attempted: {emsg}"

        # 2. Second Attempt: SMTP if enabled
        elif smtp_config and smtp_config.get("enabled"):
            try:
                host = smtp_config.get("host", "smtp.gmail.com")
                port = int(smtp_config.get("port", 587))
                user = smtp_config.get("username", "")
                pwd = smtp_config.get("password", "")

                msg = MIMEMultipart()
                msg["From"] = user or sender_email
                msg["To"] = target_admin_email
                msg["Subject"] = f"[BhooMedha Support] [{category}] {subject}"
                msg["Reply-To"] = sender_email

                body_content = f"""
New Support Request received via Intelligent Crop & Fertilizer Recommendation Platform:

Timestamp: {now_str}
From: {sender_name} <{sender_email}>
Category: {category}
Subject: {subject}

Message Details:
----------------------------------------
{message}
----------------------------------------
Target Notification Recipient: {target_admin_email}
                """
                msg.attach(MIMEText(body_content, "plain"))

                with smtplib.SMTP(host, port) as server:
                    server.starttls()
                    server.login(user, pwd)
                    server.send_message(msg)

                email_status = f"Dispatched via SMTP to {target_admin_email}"
            except Exception as e:
                dispatch_error = str(e)
                email_status = f"Logged in DB (SMTP delivery skipped/failed: {dispatch_error})"

        # Always save to database for auditability
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO support_tickets (
                timestamp, sender_name, sender_email, subject, category, message, target_admin_email, email_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (now_str, sender_name, sender_email, subject, category, message, target_admin_email, email_status))
        ticket_id = cur.lastrowid
        conn.commit()
        conn.close()

        return {
            "ticket_id": ticket_id,
            "timestamp": now_str,
            "target_admin_email": target_admin_email,
            "email_status": email_status,
            "error": dispatch_error
        }

    def get_all_tickets(self, limit: int = 50):
        import pandas as pd
        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql_query(f"SELECT * FROM support_tickets ORDER BY id DESC LIMIT {limit}", conn)
        conn.close()
        return df
