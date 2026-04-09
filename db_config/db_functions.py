from datetime import datetime, timedelta
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from authentication.auth import hash_password, verify_password
from models.project_task import Project, Task
from models.user import User, PasswordResetToken
from schemas.project_task import ProjectCreate, ProjectUpdate, TaskUpdate, TaskCreate
from schemas.user import UserCreate, UserLogin
import secrets


# Auth & Profile
class AuthService:
    def __init__(self, db: Session):
        self.db = db

    def register_user(self, user_data: UserCreate):
        existing = self.db.query(User).filter(
            (User.email == user_data.email) | (User.username == user_data.username)).first()
        if existing:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username or email already registered")

        try:
            hashed = hash_password(user_data.password)

        except Exception as e:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error processing password")

        user = User(email=user_data.email, username=user_data.username, password=hashed)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def authenticate_user(self, login_data: UserLogin):
        user = self.db.query(User).filter(User.email == login_data.email).first()
        if not user or not verify_password(login_data.password, user.password):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"})

        return user

    def update_profile(self, user: User, username: str = None, email: str = None, current_password: str = None,
                       new_password: str = None):
        if username and username != user.username:
            clash = self.db.query(User).filter(User.username == username, User.id != user.id).first()
            if clash:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already taken")
            user.username = username

        # Email uniqueness check
        if email and email != user.email:
            clash = self.db.query(User).filter(User.email == email, User.id != user.id).first()
            if clash:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
            user.email = email

        # Password change
        if new_password:
            if not current_password:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Current password is required to set a new password")

            if not verify_password(current_password, user.password):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")
            user.password = hash_password(new_password)

        self.db.commit()
        self.db.refresh(user)
        return user

    def create_password_reset_token(self, email: str):
        user = self.db.query(User).filter(User.email == email).first()
        if not user:
            return None

        # delete old tokens for this user
        self.db.query(PasswordResetToken).filter(PasswordResetToken.user_id == user.id).delete()

        token = secrets.token_urlsafe(32)
        expires_at = datetime.utcnow() + timedelta(hours=1)

        reset_token = PasswordResetToken(token=token, user_id=user.id, expires_at=expires_at)
        self.db.add(reset_token)
        self.db.commit()
        return token

    def reset_password(self, token: str, new_password: str):
        reset_token = self.db.query(PasswordResetToken).filter(
            PasswordResetToken.token == token, PasswordResetToken.is_used == False,
            PasswordResetToken.expires_at > datetime.utcnow()).first()

        if not reset_token:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token")

        user = reset_token.user
        user.password = hash_password(new_password)
        reset_token.is_used = True
        self.db.commit()
        return user

    def verify_reset_token(self, token: str):
        reset_token = self.db.query(PasswordResetToken).filter(
            PasswordResetToken.token == token, PasswordResetToken.is_used == False,
            PasswordResetToken.expires_at > datetime.utcnow()).first()

        return reset_token is not None


# Projects
class ProjectService:
    def __init__(self, db: Session):
        self.db = db

    def get_user_projects(self, user: User):
        return self.db.query(Project).filter(Project.owner_id == user.id).all()

    def get_project(self, project_id: int, user: User):
        project = self.db.query(Project).filter(Project.id == project_id, Project.owner_id == user.id).first()

        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        return project

    def create_project(self, project_data: ProjectCreate, user: User):
        project = Project(title=project_data.title, description=project_data.description, owner_id=user.id)

        self.db.add(project)
        self.db.commit()
        self.db.refresh(project)
        return project

    def update_project(self, project_id: int, project_data: ProjectUpdate, user: User):
        project = self.get_project(project_id, user)
        if project_data.title is not None:
            project.title = project_data.title

        if project_data.description is not None:
            project.description = project_data.description

        self.db.commit()
        self.db.refresh(project)
        return project

    def delete_project(self, project_id: int, user: User):
        project = self.get_project(project_id, user)
        self.db.delete(project)
        self.db.commit()


# Tasks
class TaskService:
    def __init__(self, db: Session):
        self.db = db

    def get_project_tasks(self, project_id: int, user: User):
        project = self.db.query(Project).filter(Project.id == project_id, Project.owner_id == user.id).first()

        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        return self.db.query(Task).filter(Task.project_id == project_id).all()

    def get_task(self, task_id: int, user: User):
        task = self.db.query(Task).join(Project).filter(
            Task.id == task_id, Project.owner_id == user.id).first()

        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        return task

    def create_task(self, task_data: TaskCreate, user: User):
        project = self.db.query(Project).filter(
            Project.id == task_data.project_id, Project.owner_id == user.id).first()

        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

        task = Task(title=task_data.title, description=task_data.description, status=task_data.status,
                    priority=task_data.priority, due_date=task_data.due_date, project_id=task_data.project_id)

        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def update_task(self, task_id: int, task_data: TaskUpdate, user: User):
        task = self.get_task(task_id, user)
        for field, value in task_data.model_dump(exclude_unset=True).items():
            setattr(task, field, value)
        self.db.commit()
        self.db.refresh(task)
        return task

    def delete_task(self, task_id: int, user: User):
        task = self.get_task(task_id, user)
        self.db.delete(task)
        self.db.commit()