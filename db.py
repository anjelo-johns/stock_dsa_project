"""
MySQL Database Layer for MarketDSA
Stores users (admin/customer), market stocks, per-user portfolios,
orders/trade history, and system audit logs in MySQL (`marketdsa_db`).
"""

import getpass
import hashlib
import json
import math
import os
import re
import sys
from decimal import Decimal

import pymysql
import pymysql.cursors

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "db_config.json")
LEGACY_USERS_FILE = os.path.join(BASE_DIR, "users.json")

# Validation rules
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
FULLNAME_RE = re.compile(r"^[A-Za-z0-9 .,'-]{2,80}$")
SYMBOL_RE = re.compile(r"^[A-Z0-9.-]{1,10}$")
ALLOWED_SECTORS = {"Tech", "Finance", "Energy", "Auto", "Healthcare", "Consumer"}


def validate_username(username: str):
    u = (username or "").strip()
    if not USERNAME_RE.match(u):
        return None, "Username must be 3–32 characters (letters, numbers, _, ., - only; no spaces)."
    return u, None


def validate_password(password: str, require_complexity: bool = True):
    if not isinstance(password, str) or len(password) < 6 or len(password) > 64:
        return "Password must be between 6 and 64 characters."
    if require_complexity:
        has_letter = any(c.isalpha() for c in password)
        has_digit = any(c.isdigit() for c in password)
        if not (has_letter and has_digit):
            return "Password must contain at least one letter and one number."
    return None


def validate_full_name(full_name: str, required: bool = False):
    fn = (full_name or "").strip()
    if not fn:
        if required:
            return None, "Full name is required."
        return "", None
    if not FULLNAME_RE.match(fn):
        return None, "Full name must be 2–80 characters using valid letters/spaces only."
    return fn, None


def validate_email(email: str, required: bool = False):
    em = (email or "").strip().lower()
    if not em:
        if required:
            return None, "Email address is required."
        return "", None
    if len(em) > 160 or not EMAIL_RE.match(em):
        return None, "Please enter a valid email address (e.g. name@example.com)."
    return em, None


def validate_balance(balance):
    try:
        val = float(balance)
    except (ValueError, TypeError):
        return None, "Balance must be a valid number."
    if not math.isfinite(val) or val < 0 or val > 100_000_000:
        return None, "Balance must be between $0.00 and $100,000,000.00."
    return round(val, 2), None


def validate_stock_fields(symbol: str, name: str, sector: str, price):
    sym = (symbol or "").strip().upper()
    if not SYMBOL_RE.match(sym):
        return None, "Stock symbol must be 1–10 uppercase letters/numbers (e.g. AAPL, META)."
    nm = (name or "").strip()
    if len(nm) < 2 or len(nm) > 80:
        return None, "Company name must be 2–80 characters."
    sec = (sector or "").strip()
    if sec not in ALLOWED_SECTORS:
        return None, f"Sector must be one of: {', '.join(sorted(ALLOWED_SECTORS))}."
    try:
        pr = float(price)
    except (ValueError, TypeError):
        return None, "Stock price must be a valid number."
    if not math.isfinite(pr) or pr < 0.01 or pr > 1_000_000:
        return None, "Stock price must be between $0.01 and $1,000,000.00."
    return (sym, nm, sec, round(pr, 2)), None


def hash_password(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), 100_000
    ).hex()


def _to_float(val):
    if isinstance(val, Decimal):
        return float(val)
    return val


def _serialize_row(row):
    if not row:
        return row
    out = {}
    for k, v in row.items():
        if isinstance(v, Decimal):
            out[k] = float(v)
        elif hasattr(v, "strftime"):
            out[k] = v.strftime("%Y-%m-%d %H:%M:%S")
        else:
            out[k] = v
    return out


class Database:
    def __init__(self, config_path=CONFIG_FILE):
        self.config_path = config_path
        self.config = self.load_config()

    def load_config(self):
        cfg = {
            "host": "127.0.0.1",
            "port": 3306,
            "user": "root",
            "password": "",
            "database": "marketdsa_db",
        }
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    file_cfg = json.load(f)
                if isinstance(file_cfg, dict):
                    cfg.update(file_cfg)
            except Exception:
                pass

        # Environment variable overrides
        cfg["host"] = os.environ.get("MYSQL_HOST", cfg["host"])
        cfg["port"] = int(os.environ.get("MYSQL_PORT", cfg["port"]))
        cfg["user"] = os.environ.get("MYSQL_USER", cfg["user"])
        cfg["password"] = os.environ.get("MYSQL_PASSWORD", cfg["password"])
        cfg["database"] = os.environ.get("MYSQL_DATABASE", cfg["database"])
        return cfg

    def save_config(self):
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self.config, f, indent=2)

    def _connect(self, use_db=True):
        kwargs = {
            "host": self.config["host"],
            "port": int(self.config["port"]),
            "user": self.config["user"],
            "password": self.config["password"],
            "charset": "utf8mb4",
            "cursorclass": pymysql.cursors.DictCursor,
            "autocommit": True,
            "connect_timeout": 6,
        }
        if use_db:
            kwargs["database"] = self.config["database"]
        return pymysql.connect(**kwargs)

    def test_connection(self):
        conn = self._connect(use_db=False)
        conn.close()
        return True

    def ensure_connected_or_prompt(self):
        """Connect to MySQL; if credentials fail in an interactive console, prompt and save."""
        try:
            self.test_connection()
            return True
        except Exception as first_err:
            print()
            print("=" * 65)
            print(" [MySQL Setup] Could not connect with current db_config.json:")
            print(f"   Host: {self.config['host']}:{self.config['port']}  User: {self.config['user']}")
            print(f"   Reason: {first_err}")
            print("=" * 65)

            if not sys.stdin or not sys.stdin.isatty():
                raise RuntimeError(
                    f"MySQL connection failed ({first_err}). Update db_config.json with your MySQL credentials."
                )

            for attempt in range(3):
                print("\nEnter your local MySQL credentials (press Enter to keep default):")
                host = input(f"  MySQL Host [{self.config['host']}]: ").strip() or self.config["host"]
                port_s = input(f"  MySQL Port [{self.config['port']}]: ").strip()
                port = int(port_s) if port_s.isdigit() else int(self.config["port"])
                user = input(f"  MySQL User [{self.config['user']}]: ").strip() or self.config["user"]
                pw = getpass.getpass("  MySQL Password: ")
                dbname = input(f"  Database Name [{self.config['database']}]: ").strip() or self.config["database"]

                self.config.update({
                    "host": host,
                    "port": port,
                    "user": user,
                    "password": pw,
                    "database": dbname,
                })
                try:
                    self.test_connection()
                    self.save_config()
                    print(f"[OK] Connected to MySQL and saved credentials to {os.path.basename(self.config_path)}.")
                    return True
                except Exception as e:
                    print(f"[ERROR] Connection failed: {e}")

            raise RuntimeError("Unable to connect to MySQL after 3 attempts. Ensure MySQL Server is running.")

    def init_database(self, default_stocks: dict):
        """Create database, tables, seed stocks, migrate users.json, and ensure default admin."""
        db_name = self.config["database"]
        conn = self._connect(use_db=False)
        try:
            with conn.cursor() as cur:
                cur.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
        finally:
            conn.close()

        conn = self._connect(use_db=True)
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS users (
                      id INT AUTO_INCREMENT PRIMARY KEY,
                      username VARCHAR(64) NOT NULL UNIQUE,
                      full_name VARCHAR(120) NOT NULL DEFAULT '',
                      email VARCHAR(160) NOT NULL DEFAULT '',
                      role ENUM('admin', 'user') NOT NULL DEFAULT 'user',
                      salt VARCHAR(64) NOT NULL,
                      password_hash VARCHAR(128) NOT NULL,
                      balance DECIMAL(14, 2) NOT NULL DEFAULT 100000.00,
                      status ENUM('active', 'disabled') NOT NULL DEFAULT 'active',
                      created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                      last_login TIMESTAMP NULL DEFAULT NULL
                    ) ENGINE=InnoDB
                    """
                )
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS stocks (
                      symbol VARCHAR(16) PRIMARY KEY,
                      name VARCHAR(120) NOT NULL,
                      sector VARCHAR(64) NOT NULL,
                      price DECIMAL(12, 2) NOT NULL,
                      change_pct DECIMAL(8, 2) NOT NULL DEFAULT 0.00,
                      updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                    ) ENGINE=InnoDB
                    """
                )
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS portfolios (
                      id INT AUTO_INCREMENT PRIMARY KEY,
                      user_id INT NOT NULL,
                      symbol VARCHAR(16) NOT NULL,
                      qty INT NOT NULL,
                      avg_buy_price DECIMAL(12, 2) NOT NULL,
                      updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                      UNIQUE KEY uq_user_symbol (user_id, symbol),
                      CONSTRAINT fk_portfolio_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                      CONSTRAINT fk_portfolio_stock FOREIGN KEY (symbol) REFERENCES stocks(symbol) ON DELETE CASCADE
                    ) ENGINE=InnoDB
                    """
                )
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS orders (
                      id INT AUTO_INCREMENT PRIMARY KEY,
                      user_id INT NOT NULL,
                      symbol VARCHAR(16) NOT NULL,
                      side ENUM('BUY', 'SELL') NOT NULL,
                      qty INT NOT NULL,
                      price DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
                      total DECIMAL(14, 2) NOT NULL DEFAULT 0.00,
                      status ENUM('PENDING', 'EXECUTED', 'CANCELLED') NOT NULL DEFAULT 'PENDING',
                      created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                      executed_at TIMESTAMP NULL DEFAULT NULL,
                      CONSTRAINT fk_orders_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                    ) ENGINE=InnoDB
                    """
                )
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS audit_logs (
                      id INT AUTO_INCREMENT PRIMARY KEY,
                      user_id INT NULL,
                      username VARCHAR(64) NOT NULL,
                      role VARCHAR(16) NOT NULL,
                      action VARCHAR(64) NOT NULL,
                      details TEXT,
                      created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                      INDEX idx_audit_created (created_at)
                    ) ENGINE=InnoDB
                    """
                )

                # Seed stocks if empty
                cur.execute("SELECT COUNT(*) AS cnt FROM stocks")
                if cur.fetchone()["cnt"] == 0:
                    for sym, (name, sector, price) in default_stocks.items():
                        cur.execute(
                            "INSERT IGNORE INTO stocks (symbol, name, sector, price, change_pct) "
                            "VALUES (%s, %s, %s, %s, 0.00)",
                            (sym, name, sector, price),
                        )

                # Migrate legacy users.json if users table is empty
                cur.execute("SELECT COUNT(*) AS cnt FROM users")
                if cur.fetchone()["cnt"] == 0 and os.path.exists(LEGACY_USERS_FILE):
                    try:
                        with open(LEGACY_USERS_FILE, "r", encoding="utf-8") as f:
                            legacy = json.load(f)
                        for uname, cred in legacy.items():
                            role = "admin" if uname.lower() == "admin" else "user"
                            full_name = "System Administrator" if role == "admin" else uname
                            email = f"{uname.lower()}@marketdsa.local"
                            cur.execute(
                                """
                                INSERT IGNORE INTO users
                                  (username, full_name, email, role, salt, password_hash, balance, status)
                                VALUES (%s, %s, %s, %s, %s, %s, %s, 'active')
                                """,
                                (
                                    uname,
                                    full_name,
                                    email,
                                    role,
                                    cred["salt"],
                                    cred["hash"],
                                    100000.00,
                                ),
                            )
                    except Exception:
                        pass

                # Guarantee at least one admin account exists (admin / admin123)
                cur.execute("SELECT id FROM users WHERE role = 'admin' LIMIT 1")
                if not cur.fetchone():
                    salt = os.urandom(16).hex()
                    pw_hash = hash_password("admin123", salt)
                    cur.execute(
                        """
                        INSERT IGNORE INTO users
                          (username, full_name, email, role, salt, password_hash, balance, status)
                        VALUES ('admin', 'System Administrator', 'admin@marketdsa.local', 'admin', %s, %s, 100000.00, 'active')
                        """,
                        (salt, pw_hash),
                    )
        finally:
            conn.close()

    # ========================================================================
    # USERS & AUTHENTICATION
    # ========================================================================
    def get_user_by_username(self, username: str):
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM users WHERE LOWER(username) = LOWER(%s)", (username.strip(),))
                return _serialize_row(cur.fetchone())
        finally:
            conn.close()

    def get_user_by_email(self, email: str):
        em = (email or "").strip().lower()
        if not em:
            return None
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM users WHERE LOWER(email) = %s", (em,))
                return _serialize_row(cur.fetchone())
        finally:
            conn.close()

    def count_active_admins(self) -> int:
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) AS cnt FROM users WHERE role = 'admin' AND status = 'active'")
                return int(cur.fetchone()["cnt"] or 0)
        finally:
            conn.close()

    def get_user_by_id(self, user_id: int):
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM users WHERE id = %s", (user_id,))
                return _serialize_row(cur.fetchone())
        finally:
            conn.close()

    def create_user(self, username, password, full_name="", email="", role="user", balance=100000.00, require_profile=False):
        uname, err = validate_username(username)
        if err:
            return None, err

        pw_err = validate_password(password, require_complexity=True)
        if pw_err:
            return None, pw_err

        fn, err = validate_full_name(full_name, required=require_profile)
        if err:
            return None, err

        em, err = validate_email(email, required=require_profile)
        if err:
            return None, err

        bal, err = validate_balance(balance)
        if err:
            return None, err

        if role not in ("admin", "user"):
            return None, "Invalid role. Must be 'user' or 'admin'."

        if self.get_user_by_username(uname):
            return None, "Username is already taken."
        if em and self.get_user_by_email(em):
            return None, "An account with this email already exists."

        salt = os.urandom(16).hex()
        pw_hash = hash_password(password, salt)
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO users (username, full_name, email, role, salt, password_hash, balance, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, 'active')
                    """,
                    (uname, fn or uname, em, role, salt, pw_hash, bal),
                )
                uid = cur.lastrowid
            return self.get_user_by_id(uid), None
        finally:
            conn.close()

    def verify_login(self, username: str, password: str):
        uname = (username or "").strip()
        if not uname or not isinstance(password, str) or not password:
            return None, "Username and password are required."
        u = self.get_user_by_username(uname)
        if not u:
            return None, "Invalid username or password."
        if u["status"] != "active":
            return None, "This account has been disabled by an administrator."
        if hash_password(password, u["salt"]) != u["password_hash"]:
            return None, "Invalid username or password."

        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute("UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = %s", (u["id"],))
        finally:
            conn.close()
        return self.get_user_by_id(u["id"]), None

    def update_balance(self, user_id: int, new_balance: float):
        bal, err = validate_balance(new_balance)
        if err:
            raise ValueError(err)
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE users SET balance = %s WHERE id = %s",
                    (bal, user_id),
                )
        finally:
            conn.close()

    def list_users_with_stats(self):
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                      u.id, u.username, u.full_name, u.email, u.role, u.balance,
                      u.status, u.created_at, u.last_login,
                      COUNT(DISTINCT p.id) AS positions_count,
                      COALESCE(SUM(p.qty * s.price), 0) AS portfolio_value,
                      (SELECT COUNT(*) FROM orders o WHERE o.user_id = u.id AND o.status = 'EXECUTED') AS trades_count
                    FROM users u
                    LEFT JOIN portfolios p ON p.user_id = u.id
                    LEFT JOIN stocks s ON s.symbol = p.symbol
                    GROUP BY u.id
                    ORDER BY u.role ASC, u.id ASC
                    """
                )
                return [_serialize_row(r) for r in cur.fetchall()]
        finally:
            conn.close()

    def update_user_admin(self, user_id: int, role=None, status=None, balance=None, full_name=None, email=None, new_password=None):
        fields, params = [], []
        if role is not None:
            if role not in ("admin", "user"):
                return False, "Role must be 'admin' or 'user'."
            fields.append("role = %s")
            params.append(role)
        if status is not None:
            if status not in ("active", "disabled"):
                return False, "Status must be 'active' or 'disabled'."
            fields.append("status = %s")
            params.append(status)
        if balance is not None:
            bal, err = validate_balance(balance)
            if err:
                return False, err
            fields.append("balance = %s")
            params.append(bal)
        if full_name is not None:
            fn, err = validate_full_name(full_name, required=True)
            if err:
                return False, err
            fields.append("full_name = %s")
            params.append(fn)
        if email is not None:
            em, err = validate_email(email, required=False)
            if err:
                return False, err
            if em:
                existing = self.get_user_by_email(em)
                if existing and existing["id"] != user_id:
                    return False, "Email address is already in use by another account."
            fields.append("email = %s")
            params.append(em)
        if new_password is not None and new_password != "":
            pw_err = validate_password(new_password, require_complexity=True)
            if pw_err:
                return False, pw_err
            salt = os.urandom(16).hex()
            fields.append("salt = %s")
            params.append(salt)
            fields.append("password_hash = %s")
            params.append(hash_password(new_password, salt))

        if not fields:
            return False, "No valid fields provided for update."
        params.append(user_id)
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute(f"UPDATE users SET {', '.join(fields)} WHERE id = %s", tuple(params))
                return cur.rowcount > 0, None
        finally:
            conn.close()

    def delete_user(self, user_id: int):
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM users WHERE id = %s", (user_id,))
                return cur.rowcount > 0
        finally:
            conn.close()

    # ========================================================================
    # STOCKS CATALOG
    # ========================================================================
    def list_stocks(self):
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT symbol, name, sector, price, change_pct FROM stocks ORDER BY symbol ASC")
                return [_serialize_row(r) for r in cur.fetchall()]
        finally:
            conn.close()

    def upsert_stock(self, symbol: str, name: str, sector: str, price: float, change_pct: float = 0.0):
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO stocks (symbol, name, sector, price, change_pct)
                    VALUES (%s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                      name = VALUES(name),
                      sector = VALUES(sector),
                      price = VALUES(price),
                      change_pct = VALUES(change_pct)
                    """,
                    (symbol.upper(), name.strip(), sector.strip(), round(float(price), 2), round(float(change_pct), 2)),
                )
        finally:
            conn.close()

    def sync_stock_prices(self, stocks_dict: dict):
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                for sym, d in stocks_dict.items():
                    cur.execute(
                        "UPDATE stocks SET price = %s, change_pct = %s WHERE symbol = %s",
                        (round(float(d["price"]), 2), round(float(d.get("change", 0.0)), 2), sym),
                    )
        finally:
            conn.close()

    def delete_stock(self, symbol: str):
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM stocks WHERE symbol = %s", (symbol.upper(),))
                return cur.rowcount > 0
        finally:
            conn.close()

    # ========================================================================
    # PORTFOLIOS (PER-USER HOLDINGS)
    # ========================================================================
    def get_user_portfolio(self, user_id: int):
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT symbol, qty, avg_buy_price
                    FROM portfolios
                    WHERE user_id = %s
                    ORDER BY id ASC
                    """,
                    (user_id,),
                )
                return [_serialize_row(r) for r in cur.fetchall()]
        finally:
            conn.close()

    def upsert_holding(self, user_id: int, symbol: str, qty: int, avg_buy_price: float):
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO portfolios (user_id, symbol, qty, avg_buy_price)
                    VALUES (%s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                      qty = VALUES(qty),
                      avg_buy_price = VALUES(avg_buy_price)
                    """,
                    (user_id, symbol.upper(), int(qty), round(float(avg_buy_price), 2)),
                )
        finally:
            conn.close()

    def delete_holding(self, user_id: int, symbol: str):
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM portfolios WHERE user_id = %s AND symbol = %s",
                    (user_id, symbol.upper()),
                )
                return cur.rowcount > 0
        finally:
            conn.close()

    # ========================================================================
    # ORDERS & TRADE HISTORY
    # ========================================================================
    def create_order(self, user_id: int, symbol: str, side: str, qty: int, price: float = 0.0, status: str = "PENDING"):
        total = round(float(price) * int(qty), 2)
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                if status == "EXECUTED":
                    cur.execute(
                        """
                        INSERT INTO orders (user_id, symbol, side, qty, price, total, status, executed_at)
                        VALUES (%s, %s, %s, %s, %s, %s, 'EXECUTED', CURRENT_TIMESTAMP)
                        """,
                        (user_id, symbol.upper(), side.upper(), int(qty), round(float(price), 2), total),
                    )
                else:
                    cur.execute(
                        """
                        INSERT INTO orders (user_id, symbol, side, qty, price, total, status)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        """,
                        (user_id, symbol.upper(), side.upper(), int(qty), round(float(price), 2), total, status),
                    )
                return cur.lastrowid
        finally:
            conn.close()

    def get_user_orders(self, user_id: int, status=None, limit=50):
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                if status:
                    order_dir = "ASC" if status == "PENDING" else "DESC"
                    cur.execute(
                        f"SELECT * FROM orders WHERE user_id = %s AND status = %s ORDER BY id {order_dir} LIMIT %s",
                        (user_id, status, int(limit)),
                    )
                else:
                    cur.execute(
                        "SELECT * FROM orders WHERE user_id = %s ORDER BY id DESC LIMIT %s",
                        (user_id, int(limit)),
                    )
                return [_serialize_row(r) for r in cur.fetchall()]
        finally:
            conn.close()

    def mark_order_executed(self, order_id: int, price: float, qty: int):
        total = round(float(price) * int(qty), 2)
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE orders
                    SET status = 'EXECUTED', price = %s, total = %s, executed_at = CURRENT_TIMESTAMP
                    WHERE id = %s
                    """,
                    (round(float(price), 2), total, order_id),
                )
        finally:
            conn.close()

    def cancel_order(self, user_id: int, order_id: int):
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE orders SET status = 'CANCELLED' WHERE id = %s AND user_id = %s AND status = 'PENDING'",
                    (order_id, user_id),
                )
                return cur.rowcount > 0
        finally:
            conn.close()

    # ========================================================================
    # AUDIT LOGS & ADMIN OVERVIEW
    # ========================================================================
    def log_event(self, user_id, username: str, role: str, action: str, details: str = ""):
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO audit_logs (user_id, username, role, action, details)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (user_id, username, role, action, details),
                )
        finally:
            conn.close()

    def get_audit_logs(self, limit=80):
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT * FROM audit_logs ORDER BY id DESC LIMIT %s",
                    (int(limit),),
                )
                return [_serialize_row(r) for r in cur.fetchall()]
        finally:
            conn.close()

    def get_admin_overview(self):
        conn = self._connect()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) AS total, SUM(role='user') AS customers, SUM(role='admin') AS admins, SUM(status='active') AS active_users FROM users")
                u = cur.fetchone()
                cur.execute("SELECT COUNT(*) AS stocks_count FROM stocks")
                s = cur.fetchone()
                cur.execute("SELECT COUNT(*) AS total_trades, COALESCE(SUM(total), 0) AS total_volume FROM orders WHERE status = 'EXECUTED'")
                o = cur.fetchone()
                cur.execute("SELECT COUNT(*) AS pending_orders FROM orders WHERE status = 'PENDING'")
                p = cur.fetchone()
                return {
                    "total_users": int(u["total"] or 0),
                    "customers_count": int(u["customers"] or 0),
                    "admins_count": int(u["admins"] or 0),
                    "active_users": int(u["active_users"] or 0),
                    "stocks_count": int(s["stocks_count"] or 0),
                    "total_trades": int(o["total_trades"] or 0),
                    "total_volume": round(_to_float(o["total_volume"] or 0), 2),
                    "pending_orders": int(p["pending_orders"] or 0),
                    "database": self.config["database"],
                    "host": f"{self.config['host']}:{self.config['port']}",
                }
        finally:
            conn.close()
