from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.db.database import connection_pool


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

app.include_router(topics.router, tags=["Topics"])
app.include_router(comments.router, tags= ["Comments"])
app.include_router(auth.router,tags= ["Accounts"])
app.include_router(posts.router, tags=["Posts"] )
app.include_router(polls.router, tags=["Polls"] )
app.include_router(quizzes.router, tags=["Quizzes"] )
app.include_router(clicker.router, prefix="/clicker", tags=["Clicker"] )
app.include_router(shop.router, prefix="/shop", tags=["Shop"] )
app.include_router(skins.router, tags=["Skins"] )
