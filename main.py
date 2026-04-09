from fastapi import FastAPI
from starlette.staticfiles import StaticFiles
from app_routers import user_route
from app_routers import project_task_route
from db_config.database import Base, engine
import uvicorn

Base.metadata.create_all(engine)

app = FastAPI(title="Project Management System", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(user_route.router)
app.include_router(project_task_route.router)


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)