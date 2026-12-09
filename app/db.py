import os
from contextlib import contextmanager
import pymysql
from pymysql.cursors import DictCursor


def get_db_config() -> dict:
    return {
        "host": os.getenv("DB_HOST", ""),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER", "admin"),
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME", "agritrace"),
        "cursorclass": DictCursor,
        "connect_timeout": 5,
    }


def is_db_configured() -> bool:
    return bool(os.getenv("DB_HOST") and os.getenv("DB_PASSWORD"))


@contextmanager
def get_connection():
    conn = pymysql.connect(**get_db_config())
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
