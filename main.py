from fastapi import FastAPI

import api
import comments
import topics
import posts 
import polls
import quizzes
import clicker

app = FastAPI()

app.include_router(topics.router, tags=["Topics"])
app.include_router(comments.router, tags= ["Comments"])
app.include_router(api.router,tags= ["Accounts"])
app.include_router(posts.router, tags=["Posts"] )
app.include_router(polls.router, tags=["Polls"] )
app.include_router(quizzes.router, tags=["Quizzes"] )
app.include_router(clicker.router, prefix="/clicker", tags=["Cliker"] )