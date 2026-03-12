from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from fastapi_users import schemas

class CreatePost(BaseModel):
    title:str
    content:str
   

class PostResponse(BaseModel):
    id: UUID
    User_id: UUID
    caption: str
    url: str
    file_type: str
    file_name: str
    created_at: datetime
    is_owner: bool

    class Config:
        from_attributes = True

class UserRead(schemas.BaseUser[UUID]):
    pass    

class UserCreate(schemas.BaseUserCreate):
    pass    

class UserUpdate(schemas.BaseUserUpdate):
    pass