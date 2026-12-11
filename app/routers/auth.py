from fastapi import APIRouter, Depends, HTTPException
from psycopg2.extras import RealDictCursor
from app.db.database import get_connection, release_connection
from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.schemas.auth import UserRegister, UserLogin,ProfileUpdate
from app.core.security import hash_password,verify_password, create_token,hash_token
from zoneinfo import ZoneInfo
from app.core.logging_config import logger

bearer_scheme = HTTPBearer(auto_error=False)

router = APIRouter()


     
@router.post("/register", status_code=201)
def register_user(data:UserRegister):
    username = data.username.strip()
    if not username or not data.password.strip():
        raise HTTPException(status_code=422, detail="Username and pasword are required")
    password_hash = hash_password(data.password)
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
            if user is None or not verify_password(data.password, user["password_hash"]):
                raise HTTPException(status_code=401, detail="Invalid username or password")

            access_token = create_token()
            refresh_token = create_token()

            access_token_hash = hash_token(access_token)
            refresh_token_hash = hash_token(refresh_token)       
            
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
    token_hash = hash_token(token)
    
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
    
@router.get("/me")
def get_me(user=Depends(get_current_user)):
    return user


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



@router.post ("/logout")
def logout_user(credentials: HTTPAuthorizationCredentials |None = Depends(bearer_scheme)):
    if credentials is None:
        raise HTTPException (status_code=401, detail="bearer token required", headers= {"WWW-Authenticate": "Bearer"})
    token_hash = hash_token(credentials.credentials)
    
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

