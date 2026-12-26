# AppRoutes giriş ekranının SQLite hesap ve oturum işlemleri. main.require_session korumalı
# isteklerde current çağırır.
import hashlib
import os
import secrets
import sqlite3
import time
from contextlib import closing
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1/auth")
COOKIE = "sales_session"
TTL = 86400
DEMOS = {"analist@example.com", "planlama@example.com"}


# BÖLÜM | VERİTABANI BAĞLANTISI
# SQLite içinde hesapları ve oturumları ayrı tablolarda tutar.
# Oturum kaydı, kullanıcıyı ve oturumun geçerlilik süresini belirtir.
def database() -> sqlite3.Connection:
    """Hesap ve oturumu satış verisinden ayrı SQLite dosyasında tut."""
    path = Path(os.getenv("ACCOUNT_DB", Path.home() / ".sales-forecast/accounts.db"))
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS accounts(email TEXT PRIMARY KEY,salt BLOB,digest BLOB)")
    db.execute("CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,email TEXT,expires REAL)")
    return db


def key(request):
    return hashlib.sha256(request.cookies.get(COOKIE, "").encode()).hexdigest()


def current(request: Request) -> str | None:
    """Çerezin özetini ve son kullanım zamanını denetle. Süresi dolan oturum anonimdir."""
    if not request.cookies.get(COOKIE):
        return None
    with closing(database()) as db:
        row = db.execute(
            "SELECT email FROM sessions WHERE id=? AND expires>?", (key(request), time.time())
        ).fetchone()
        return row[0] if row else None


class Credentials(BaseModel):
    email: str = Field(max_length=160, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password: str = Field(min_length=8, max_length=128)


@router.get("/session")
def session(request: Request):
    return {"email": current(request)}


# BÖLÜM | OTURUMU KAPATMA
# Oturum kaydını SQLite’tan siler ve tarayıcıdaki çerezi kaldırır.
# Sonraki isteklerde kullanıcı yeniden giriş yapmalıdır.
@router.post("/logout")
def logout(request: Request, response: Response):
    with closing(database()) as db, db:
        db.execute("DELETE FROM sessions WHERE id=?", (key(request),))
    response.delete_cookie(COOKIE)
    return {}


# BÖLÜM | KULLANICI GİRİŞİ VE KAYIT
# Account.tsx üzerinden gelen kayıt isteğinde hesap oluşturur, girişte parolayı doğrular.
# Başarılı işlemde oturum açıp tarayıcıya çerez gönderir.
@router.post("/{mode}")
def enter(mode: str, data: Credentials, request: Request, response: Response):
    email = data.email.lower()
    if mode not in ("login", "register"):
        raise HTTPException(404)
    with closing(database()) as db, db:
        row = db.execute("SELECT salt,digest FROM accounts WHERE email=?", (email,)).fetchone()
        # Kayıtta yeni tuz üret. Girişte aynı özeti hesaplamak için saklanan tuzu kullan.
        salt = row[0] if row else secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", data.password.encode(), salt, 600000)
        if mode == "register":
            if (
                email in DEMOS
                or not db.execute(
                    "INSERT OR IGNORE INTO accounts VALUES(?,?,?)", (email, salt, digest)
                ).rowcount
            ):
                raise HTTPException(409, "Bu e-posta zaten kayıtlı.")
        elif not (
            (email in DEMOS and data.password == "Demo2026!")
            or (row and secrets.compare_digest(row[1], digest))
        ):
            raise HTTPException(401, "E-posta veya parola hatalı.")
        # Oturum değişince eski belirteci iptal et. Veritabanına yalnızca özetini yaz.
        token = secrets.token_urlsafe(32)
        db.execute("DELETE FROM sessions WHERE expires<=? OR id=?", (time.time(), key(request)))
        db.execute(
            "INSERT INTO sessions VALUES(?,?,?)",
            (hashlib.sha256(token.encode()).hexdigest(), email, time.time() + TTL),
        )
    response.set_cookie(
        COOKIE,
        token,
        max_age=TTL,
        httponly=True,
        samesite="lax",
        secure=request.url.scheme == "https",
    )
    return {"email": email}
