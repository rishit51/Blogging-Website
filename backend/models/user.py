from typing import Optional
from pydantic import BaseModel


class UserCreateBody(BaseModel):
    email:str
    password:str
    username:str | None
    
class UserResponseBody(BaseModel):
    email:str
    username:str | None
    id:int
    model_config = {"from_attributes": True}

    
class UserCreateResponse(BaseModel):
    message: str
    user: UserResponseBody
    
class UpdateUserProfileBody(BaseModel):
    displayName: Optional[str] = None
    bio: Optional[str] = None
    avatar: Optional[str] = None
    coverImage: Optional[str] = None
    location: Optional[str] = None
    website: Optional[str] = None
    username: Optional[str] = None