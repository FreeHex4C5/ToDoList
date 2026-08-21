import sqlite3
import pathlib
import hashlib
import datetime

# مسیر فایل دیتابیس
DB_PATH = pathlib.Path("todo.db")


def init_db():
    # اتصال به دیتابیس (اگر وجود نداشته باشد ساخته می‌شود)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # ساخت جدول کاربران
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )

    # ساخت جدول تسک‌ها
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            is_done INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        """
    )

    conn.commit()
    conn.close()


def hash_password(password: str) -> str:
    """
    هش کردن پسورد با استفاده از SHA256
    (بعداً در ثبت‌نام و لاگین استفاده می‌کنیم)
    """
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def get_current_time_str() -> str:
    """
    گرفتن زمان فعلی به صورت رشته برای ذخیره در دیتابیس
    """
    return datetime.datetime.utcnow().isoformat()
