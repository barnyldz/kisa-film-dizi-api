"""SQLite bağlantısı ve şema."""
import sqlite3
from pathlib import Path

from flask import current_app, g

SEMA = Path(__file__).with_name("schema.sql")


def kucult(metin):
    """Büyük/küçük harf duyarsız karşılaştırma için (Türkçe İ/ı dahil)."""
    return metin.replace("İ", "i").replace("ı", "i").casefold()


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DB_YOLU"])
        g.db.row_factory = sqlite3.Row
        g.db.create_function("kucult", 1, kucult)
    return g.db


def close_db(_hata=None):
    baglanti = g.pop("db", None)
    if baglanti is not None:
        baglanti.close()


def init_app(app):
    app.teardown_appcontext(close_db)
    with app.app_context():
        get_db().executescript(SEMA.read_text(encoding="utf-8"))
        