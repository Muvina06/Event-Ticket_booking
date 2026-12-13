import os, base64, hashlib, hmac
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from .db import conn
KEY=os.getenv("SECRET_KEY","development-key-change-before-deployment")
bearer=HTTPBearer(auto_error=False)

def password_hash(p):
    salt=os.urandom(16)
    return base64.b64encode(salt+hashlib.pbkdf2_hmac("sha256",p.encode(),salt,160000)).decode()
def password_ok(p,h):
    try:
        raw=base64.b64decode(h); actual=hashlib.pbkdf2_hmac("sha256",p.encode(),raw[:16],160000)
        return hmac.compare_digest(actual,raw[16:])
    except Exception: return False
def token(uid,role):
    return jwt.encode({"sub":str(uid),"role":role,"exp":datetime.now(timezone.utc)+timedelta(hours=12)},KEY,algorithm="HS256")
def user_required(cred: HTTPAuthorizationCredentials=Depends(bearer)):
    if not cred: raise HTTPException(401,"Please log in")
    try: uid=int(jwt.decode(cred.credentials,KEY,algorithms=["HS256"])["sub"])
    except Exception: raise HTTPException(401,"Invalid or expired token")
    with conn() as c: row=c.execute("SELECT id,name,email,role FROM users WHERE id=?",(uid,)).fetchone()
    if not row: raise HTTPException(401,"User not found")
    return dict(row)
def admin_required(u=Depends(user_required)):
    if u["role"]!="admin": raise HTTPException(403,"Admin access required")
    return u
