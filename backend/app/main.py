from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from app.db.database import (connection_pool,DatabaseUnavailableError)
from fastapi.middleware.cors import CORSMiddleware

import logging
import psycopg2
from psycopg2.pool import PoolError

from app.routers import auth
from app.routers import clicker
from app.routers import comments
from app.routers import polls
from app.routers import posts
from app.routers import quizzes
from app.routers import shop
from app.routers import skins
from app.routers import topics

@asynccontextmanager
async def lifespan(app:FastAPI):
    print("Startup: application started")
    yield
    connection_pool.closeall()
    print("Shutdown: connection pool closed")

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:8765",
        "http://localhost:8765",
        "https://error666777999-ship-it.github.io",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(DatabaseUnavailableError)
async def database_unavailable_handler(
    request:Request, exc:DatabaseUnavailableError,
):
    logging.exception(
        "Database connection unavailable: %s",
        exc,
    )
    return JSONResponse(
        status_code=503,
        content={
            "detail": "Database is temporarily unavailable"
        }
    )
    
@app.exception_handler(psycopg2.OperationalError)
async def database_operational_error_handler(
    request: Request, exc:psycopg2.OperationalError
):
    logging.exception(
        "Database operational error: %s",
        exc,
    )
    return JSONResponse(
        status_code=503,
        content={
            "detail": "Database is temporarily unavailable"
        }
    )
    
@app.exception_handler(psycopg2.InterfaceError)
async def database_interface_error_handler(
    request: Request,
    exc: psycopg2.InterfaceError,
):
    logging.exception(
        "Database interface error: %s",
        exc,
    )

    return JSONResponse(
        status_code=503,
        content={
            "detail": "Database is temporarily unavailable"
        },
    )
    
@app.exception_handler(PoolError)
async def database_pool_error_handler(
    request: Request,
    exc: PoolError,
):
    logging.exception(
        "Database pool error: %s",
        exc,
    )

    return JSONResponse(
        status_code=503,
        content={
            "detail": "Database is temporarily unavailable"
        },
    )


app.include_router(topics.router, tags=["Topics"])
app.include_router(comments.router, tags= ["Comments"])
app.include_router(auth.router,tags= ["Accounts"])
app.include_router(posts.router, tags=["Posts"] )
app.include_router(polls.router, tags=["Polls"] )
app.include_router(quizzes.router, tags=["Quizzes"] )
app.include_router(clicker.router, prefix="/clicker", tags=["Clicker"] )
app.include_router(shop.router, prefix="/shop", tags=["Shop"] )
app.include_router(skins.router, tags=["Skins"] )
