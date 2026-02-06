from pydantic import BaseModel
from typing import Optional
from datetime import datetime

# Shared properties
class ItemBase(BaseModel):
    title: str
    description: Optional[str] = None
    completed: bool = False

# Properties to receive on item creation
class ItemCreate(ItemBase):
    pass

# Properties to receive on item update
class ItemUpdate(ItemBase):
    pass

# Properties to return to client
class Item(ItemBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True
        orm_mode = True

# Auth Schemas
class UserBase(BaseModel):
    username: str

class UserCreate(UserBase):
    password: str
    role: str = "customer"

class UserLogin(UserBase):
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    role: str

class LoginContentBase(BaseModel):
    key: str
    value: str

class LoginContent(LoginContentBase):
    id: int
    
    class Config:
        from_attributes = True
