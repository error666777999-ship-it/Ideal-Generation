from contextlib import closing
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator
from psycopg2.extras import RealDictCursor
from database import get_connection
from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pwdlib import PasswordHash
from hashlib import sha256
from secrets import token_urlsafe




password_hasher = PasswordHash.recommended()
bearer_scheme = HTTPBearer(auto_error=False)

router = APIRouter()




class UserRegister(BaseModel):
    username:str = Field(min_length=3, max_length=15)
    password: str = Field(min_length=8, max_length=993)
    @field_validator("username",mode="before")
    @classmethod
    def strip_username(cls,value):
        if isinstance(value,str):
            return value.strip()
        return value
    
@router.post("/register", status_code=201)
def register_user(data:UserRegister):
    username = data.username.strip()
    if not username or not data.password.strip():
        raise HTTPException(status_code=422, detail="Username and pasword are required")
    password_hash = password_hasher.hash(data.password)
    with(
        closing (get_connection())as con,
        con.cursor(cursor_factory=RealDictCursor) as cur,
    ):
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
        con.commit()
    return user

class UserLogin(BaseModel):
    username: str
    password: str

    
@router.post("/login")
def login_user(data:UserLogin):
    with(
        closing (get_connection())as con,
        con.cursor(cursor_factory=RealDictCursor) as cur,
    ):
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

        token = token_urlsafe(32)
        token_hash = sha256(token.encode("utf-8")).hexdigest()

        cur.execute(
            """
            INSERT INTO sessions (token_hash, user_id, expires_at)
            VALUES (%s, %s, NOW() + INTERVAL '1 day')
            """,
            (token_hash, user["id"]),
        )
        con.commit()

    return {
        "access_token": token,
        "token_type": "bearer",
    }
        

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Bearer tokken required", 
            headers = {"WWW-Authenticate":"Bearer"},
        )
    token= credentials.credentials
    token_hash = sha256(token.encode("utf-8")).hexdigest()
    with (
        closing (get_connection()) as con,
        con.cursor(cursor_factory = RealDictCursor) as cur,
    ):
        cur.execute(
            """
            select users.id ,users.username,users.bio,roles.name as role
            from sessions
            join users on users.id = sessions.user_id 
            join roles on roles.id = users.role_id 
            where sessions.token_hash =%s and sessions.expires_at > Now()
            """,
            (token_hash,),
        )
        user= cur.fetchone()
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="invalid or expired token",
            headers= {"WWW-Authenticate":"Bearer"},
        )
    return user
@router.get("/me")
def get_me(user=Depends(get_current_user)):
    return user


@router.post ("/logout")
def logout_user(credentials: HTTPAuthorizationCredentials |None = Depends(bearer_scheme)):
    if credentials is None:
        raise HTTPException (status_code=401, detail="bearer token required", headers= {"WWW- Authenticate": "Bearer"})
    token_hash = sha256(credentials.credentials.encode("utf-8")).hexdigest()
    with (
        closing (get_connection())as con,
        con.cursor(cursor_factory= RealDictCursor) as cur,
    ):
        cur.execute(
            """
            DELETE from sessions
            where token_hash =%s and expires_at > now()
            """,
            (token_hash,),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=401,detail="Invalid or expired token",headers= {"WWW-Authenticate":"Bearer"})
        con.commit()
    return {"message": "Logged out"}

class ProfileUpdate(BaseModel):
    bio: str = Field(max_length=300)
    
@router.patch("/me")
def update_me (data:ProfileUpdate, user = Depends(get_current_user)):
    bio = data.bio.strip()
    user_id = user["id"]
    with (
        closing(get_connection()) as con,
        con.cursor(cursor_factory=RealDictCursor) as cur,
    ):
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
        con.commit()
    return updated_bio
        