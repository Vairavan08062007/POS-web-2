from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import timedelta
from typing import List

from database import get_db
import models
import schemas
import crud
import utils

router = APIRouter()

@router.post("/auth/register")
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = crud.get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    hashed_password = utils.get_password_hash(user.password)
    crud.create_user(db=db, user=user, hashed_password=hashed_password)
    return {"message": "User registered successfully"}

@router.post("/auth/login", response_model=schemas.Token)
def login(user: schemas.UserLogin, db: Session = Depends(get_db)):
    db_user = crud.get_user_by_username(db, username=user.username)
    if not db_user or not utils.verify_password(user.password, db_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=utils.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = utils.create_access_token(
        data={"sub": db_user.username, "role": db_user.role}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer", "role": db_user.role}

@router.get("/content/login")
def get_login_content(db: Session = Depends(get_db)):
    content_list = crud.get_login_content(db)
    # Convert list of ORM objects to a simple dictionary key:value
    content_dict = {item.key: item.value for item in content_list}
    return content_dict

@router.post("/auth/setup")
def setup_initial_data(db: Session = Depends(get_db)):
    """Helper endpoint to seed data for testing if empty"""
    # Seed Admin
    if not crud.get_user_by_username(db, "vairavan"):
        admin_user = schemas.UserCreate(username="vairavan", password="vairavan123", role="admin")
        crud.create_user(db, admin_user, utils.get_password_hash(admin_user.password))
    
    # Seed Login Content
    existing_content = crud.get_login_content(db)
    if not existing_content:
        defaults = [
            {"key": "title", "value": "Welcome Back"},
            {"key": "subtitle", "value": "Sign in to access your dashboard"},
            {"key": "username_label", "value": "Username / Email"},
            {"key": "username_placeholder", "value": "Enter your username"},
            {"key": "password_label", "value": "Password"},
            {"key": "password_placeholder", "value": "Enter your password"},
            {"key": "login_btn", "value": "Sign In"},
            {"key": "welcome_msg", "value": "BillFlow POS - NPM Tech Solutions"}
        ]
        for item in defaults:
            crud.create_login_content(db, schemas.LoginContentBase(**item))
            
    return {"message": "Setup complete"}
