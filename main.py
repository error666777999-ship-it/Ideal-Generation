from fastapi import FastAPI

import api
import comments
import topics

app = FastAPI()

app.include_router(topics.router, tags=["Topics"])
app.include_router(comments.router, tags= ["Comments"])
app.include_router(api.router,tags= ["Accounts"])