from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator
from psycopg2.extras import RealDictCursor
from app.db.database import get_connection, release_connection
from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pwdlib import PasswordHash
from hashlib import sha256
from secrets import token_urlsafe
import logging
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from zoneinfo import ZoneInfo
from datetime import datetime

password_hasher = PasswordHash.recommended()
bearer_scheme = HTTPBearer(auto_error=False)

router = APIRouter()

logs_dir = Path(__file__).parent / "logs"
logs_dir.mkdir(exist_ok=True)

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

formatter = logging.Formatter(
    "%(asctime)s | %(levelname)s | %(message)s"
)

formatter.converter = lambda timestamp: datetime.fromtimestamp(
    timestamp,
    ZoneInfo("Asia/Almaty")
).timetuple()


if not logger.handlers:
    file_handler= TimedRotatingFileHandler(
        logs_dir / "sessions.log",
        when="midnight",
        interval=1,
        backupCount=30,
        encoding = "utf-8",
    ) 
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
logger.propagate=False



class UserRegister(BaseModel):
    username:str = Field(min_length=3, max_length=15)
    password: str = Field(min_length=8, max_length=993)
    @field_validator("username",mode="before")
    @classmethod
    def strip_username(cls,value):
        if isinstance(value,str):
            return value.strip()
        return value
class ProfileUpdate(BaseModel):
    bio: str = Field(max_length=300)
class UserLogin(BaseModel):
    username: str
    password: str  

  
     
@router.post("/register", status_code=201)
def register_user(data:UserRegister):
    username = data.username.strip()
    if not username or not data.password.strip():
        raise HTTPException(status_code=422, detail="Username and pasword are required")
    password_hash = password_hasher.hash(data.password)
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("select id from roles where name = %s",("user",))
            role = cur.fetchone()
            if role is None:
                raise HTTPException(status_code=404,detail="Role not found")
            cur.execute(
                """
                Insert into users (username,password_hash,role_id)
                values (%s,%s,%s) 
                on conflict (username) do nothing 
                returning id, username, role_id
                """,
                (username,password_hash,role["id"]),
            )
            user = cur.fetchone()
            if user is None:
                raise HTTPException (status_code=409,detail="Username already exists")
            
        conn.commit()
        return user
    finally:
        release_connection(conn)
            
 
@router.post("/login")
def login_user(data:UserLogin):
    conn = get_connection()

    try:    
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                select users.id ,users.username, users.password_hash,
                    roles.name as role
                from users
                join roles on roles.id = users.role_id
                where users.username = %s
                """,
                (data.username.strip(),),
            )
            user = cur.fetchone()
            if user is None or not password_hasher.verify(data.password, user["password_hash"]):
                raise HTTPException(status_code=401, detail="Invalid username or password")

            access_token = token_urlsafe(32)
            refresh_token = token_urlsafe(32)

            access_token_hash = sha256(access_token.encode("utf-8")).hexdigest()
            refresh_token_hash = sha256(refresh_token.encode("utf-8")).hexdigest()            
            
            cur.execute(
                """
                INSERT INTO sessions (
                    token_hash,
                    refresh_token_hash,
                    user_id,
                    expires_at,
                    refresh_expires_at
                )
                VALUES (
                    %s, %s, %s, 
                    NOW() + INTERVAL '15 minutes', 
                    NOW() + INTERVAL '30 days'
                )
                """,
                (access_token_hash, refresh_token_hash, user["id"]),
            )
        conn.commit()
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "refresh_token": refresh_token
        }
    finally:
        release_connection(conn)

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Bearer token required", 
            headers = {"WWW-Authenticate":"Bearer"},
        )
    token= credentials.credentials
    token_hash = sha256(token.encode("utf-8")).hexdigest()
    
    conn=get_connection()
    
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                select users.id,users.username,users.bio,roles.name as role
                from sessions
                join users on users.id = sessions.user_id
                join roles on roles.id = users.role_id
                where sessions.token_hash = %s
                and sessions.expires_at > now()
                """,
                (token_hash,),
            )
            user = cur.fetchone()
            if user is None:
                raise HTTPException(
                    status_code=401,
                    detail="invalid or expired token",
                    headers= {"WWW-Authenticate":"Bearer"},
                )
        return user
    finally:
        release_connection(conn)
    


@router.post ("/logout")
def logout_user(credentials: HTTPAuthorizationCredentials |None = Depends(bearer_scheme)):
    if credentials is None:
        raise HTTPException (status_code=401, detail="bearer token required", headers= {"WWW-Authenticate": "Bearer"})
    token_hash = sha256(credentials.credentials.encode("utf-8")).hexdigest()
    
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory= RealDictCursor) as cur:
            
            cur.execute(
                """
                DELETE from sessions
                where token_hash =%s and expires_at > now()
                returning user_id, started_at
                """,
                (token_hash,),
            )
            logout=cur.fetchone()
            if logout is None:
                raise HTTPException(status_code=401, detail="Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})
            
            cur.execute(
                "select username from users where id =%s",
                (logout["user_id"],),
            )
            account = cur.fetchone()
            
            
        conn.commit()
        logger.info(
            "session ended for username=%s started_at=%s",
            account["username"],
            logout["started_at"].astimezone(
                ZoneInfo("Asia/Almaty")
            ).strftime("%Y-%m-%d %H:%M:%S"),
            )    
        return {"message": "Logged out"}
    finally:
        release_connection(conn)

    
@router.patch("/me")
def update_me (data:ProfileUpdate, user = Depends(get_current_user)):
    bio = data.bio.strip()
    user_id = user["id"]
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                Update users set bio = %s 
                where id = %s
                returning id, username, bio
                """,
                (bio,user_id),
            )
            updated_bio = cur.fetchone()
            if updated_bio is None:
                raise HTTPException (status_code=404, detail="User not found.")
        conn.commit()
        return updated_bio
    finally:
        release_connection(conn)
