from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from authentication.auth import get_current_user
from db_config.database import get_db
from db_config.db_functions import ProjectService, TaskService
from models.user import User
from schemas.project_task import (Project, ProjectCreate, ProjectUpdate, Task, TaskCreate, TaskUpdate)

router = APIRouter(prefix="/api", tags=["projects and tasks"])


# Project routes
@router.get("/projects", response_model=List[Project])
async def get_projects(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):

    return ProjectService(db).get_user_projects(current_user)


@router.get("/projects/{project_id}", response_model=Project)
async def get_project(project_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):

    return ProjectService(db).get_project(project_id, current_user)


@router.post("/projects", response_model=Project, status_code=status.HTTP_201_CREATED)
async def create_project(project_data: ProjectCreate, db: Session = Depends(get_db),
                         current_user: User = Depends(get_current_user)):

    return ProjectService(db).create_project(project_data, current_user)


@router.put("/projects/{project_id}", response_model=Project)
async def update_project(project_id: int, project_data: ProjectUpdate, db: Session = Depends(get_db),
                         current_user: User = Depends(get_current_user)):
    return ProjectService(db).update_project(project_id, project_data, current_user)


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(project_id: int, db: Session = Depends(get_db),
                         current_user: User = Depends(get_current_user)):

    return ProjectService(db).delete_project(project_id, current_user)


# Task routes
@router.get("/projects/{project_id}/tasks", response_model=List[Task])
async def get_project_tasks(project_id: int, db: Session = Depends(get_db),
                            current_user: User = Depends(get_current_user)):

    return TaskService(db).get_project_tasks(project_id, current_user)


@router.get("/tasks/{task_id}", response_model=Task)
async def get_task(task_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):

    return TaskService(db).get_task(task_id, current_user)


@router.post("/tasks", response_model=Task, status_code=status.HTTP_201_CREATED)
async def create_task(task_data: TaskCreate, db: Session = Depends(get_db),
                      current_user: User = Depends(get_current_user)):

    return TaskService(db).create_task(task_data, current_user)


@router.put("/tasks/{task_id}", response_model=Task)
async def update_task(task_id: int, task_data: TaskUpdate, db: Session = Depends(get_db),
                      current_user: User = Depends(get_current_user)):

    return TaskService(db).update_task(task_id, task_data, current_user)


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return TaskService(db).delete_task(task_id, current_user)