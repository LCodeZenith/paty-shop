import os
import ssl
import pymysql
from pymysql.cursors import DictCursor


def _get_ssl_config():
    if os.getenv("DB_SSL", "false").lower() == "true":
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx
    return None


def get_connection(include_db=True):
    """Cria uma conexão segura com MySQL (local ou em nuvem com TLS/SSL)."""
    params = {
        "host": os.getenv("DB_HOST", "127.0.0.1"),
        "port": int(os.getenv("DB_PORT", 3306)),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
        "cursorclass": DictCursor,
        "ssl": _get_ssl_config(),
        "autocommit": False,
        "charset": "utf8mb4",
    }
    if include_db:
        params["database"] = os.getenv("DB_NAME", "paty_shop")

    return pymysql.connect(**params)
