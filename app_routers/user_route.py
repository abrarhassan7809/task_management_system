from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from authentication.auth import create_access_token, get_current_user, get_current_user_or_redirect
from db_config.database import get_db
from db_config.db_functions import AuthService
from models.user import User
from schemas.user import Token, UserCreate, UserLogin, PasswordReset, PasswordResetRequest, ProfileUpdate

router = APIRouter(tags=["authentication"])
templates = Jinja2Templates(directory="templates")


@router.get("/", response_class=HTMLResponse)
async def root():
    return RedirectResponse(url="/login", status_code=302)


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse(request, "auth/login.html", {"request": request})


@router.get("/signup", response_class=HTMLResponse)
async def signup_page(request: Request):

    return templates.TemplateResponse(request, "auth/signup.html", {"request": request})


@router.get("/forgot-password", response_class=HTMLResponse)
async def forgot_password_page(request: Request):

    return templates.TemplateResponse(request, "auth/forgot_password.html", {"request": request})


@router.get("/reset-password", response_class=HTMLResponse)
async def reset_password_page(request: Request, token: str = ""):

    return templates.TemplateResponse(request, "auth/reset_password.html", {"request": request, "token": token})


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, db: Session = Depends(get_db)):
    result = await get_current_user_or_redirect(request, db)
    if isinstance(result, RedirectResponse):
        return result

    return templates.TemplateResponse(request, "dashboard/index.html", {"request": request, "user": result})


@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user)):

    return {"id": current_user.id, "username": current_user.username, "email": current_user.email,
            "created_at": current_user.created_at.isoformat()}


@router.patch("/profile")
async def update_profile(profile_data: ProfileUpdate, current_user: User = Depends(get_current_user),
                         db: Session = Depends(get_db)):

    auth_service = AuthService(db)
    updated = auth_service.update_profile(user=current_user, username=profile_data.username, email=profile_data.email,
                                          current_password=profile_data.current_password,
                                          new_password=profile_data.new_password)

    new_token = create_access_token(data={"sub": updated.email})
    response = JSONResponse(content={
        "message":      "Profile updated successfully",
        "access_token": new_token,
        "token_type":   "bearer",
        "user": {
            "id":       updated.id,
            "username": updated.username,
            "email":    updated.email,
        },
    })
    response.set_cookie(key="access_token", value=f"Bearer {new_token}", httponly=True, max_age=3600, samesite="lax")
    return response


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    auth_service = AuthService(db)
    user = auth_service.register_user(user_data)
    access_token = create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/login")
async def login(request: Request, form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    auth_service = AuthService(db)
    login_data = UserLogin(email=form_data.username, password=form_data.password)
    user = auth_service.authenticate_user(login_data)

    access_token = create_access_token(data={"sub": user.email})
    response = JSONResponse(content={"access_token": access_token, "token_type": "bearer"})
    response.set_cookie(key="access_token", value=f"Bearer {access_token}", httponly=True,
                        max_age=3600, samesite="lax")
    return response


@router.post("/forgot-password")
async def forgot_password(reset_request: PasswordResetRequest, db: Session = Depends(get_db)):
    auth_service = AuthService(db)
    reset_token = auth_service.create_password_reset_token(reset_request.email)
    if reset_token:
        return {"message": "Reset token generated", "token": reset_token}
    return {"message": "If that email is registered, a reset link has been sent"}


@router.get("/verify-reset-token")
async def verify_reset_token(token: str, db: Session = Depends(get_db)):
    auth_service = AuthService(db)
    if not auth_service.verify_reset_token(token):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token")
    return {"valid": True}


@router.post("/reset-password")
async def reset_password(reset_data: PasswordReset, db: Session = Depends(get_db)):
    auth_service = AuthService(db)
    auth_service.reset_password(reset_data.token, reset_data.new_password)
    return {"message": "Password successfully reset"}


@router.get("/logout")
async def logout():
    response = RedirectResponse(url="/auth/login", status_code=302)
    response.delete_cookie("access_token")
    return response