from typing import List, Optional
from pydantic import BaseModel



class CreatePostBody(BaseModel):
    title: str
    description: str
    imageTempKey: Optional[str] = None
    published: bool = False
    tagIds: Optional[List[int]] = None

class PostCreateBody(BaseModel):
    title:str
    content:str|None
    published:bool
    author_id:int
    id:int
    
class PostUpdateBody(BaseModel):
    title: str | None = None
    content: str | None = None
    published: bool | None = None


class UpdatePostBody(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    imageTempKey: Optional[str] = None
    published: Optional[bool] = None