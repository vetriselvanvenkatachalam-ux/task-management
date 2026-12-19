from datetime import datetime
from typing import Literal
from pydantic import EmailStr
from pydantic import BaseModel, ConfigDict, Field
class UserCreate(BaseModel):
    email: str
    full_name: str=Field(min_length=1,max_length=160)
    password: str=Field(min_length=10,max_length=128)
class UserRead(BaseModel):
    id:int
    email:str
    full_name:str
    model_config=ConfigDict(from_attributes=True)
class ProjectCreate(BaseModel):
    name:str=Field(min_length=1,max_length=160)
    description:str|None=None
class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = None
    is_archived: bool | None = None

class ProjectRead(BaseModel):
    id:int
    name:str
    description:str|None
    owner_id:int
    is_archived: bool = False
    model_config=ConfigDict(from_attributes=True)
class TaskCreate(BaseModel):
    project_id:int
    title:str=Field(min_length=1,max_length=240)
    description:str|None=None
    status:str="TODO"
    priority:str="MEDIUM"
    assignee_id:int|None=None
    due_at:datetime|None=None
class TaskUpdate(BaseModel):
    title:str|None=Field(default=None,min_length=1,max_length=240)
    description:str|None=None
    status:str|None=None
    priority:str|None=None
    assignee_id:int|None=None
    due_at:datetime|None=None
class TaskRead(BaseModel):
    id:int
    project_id:int
    title:str
    description:str|None
    status:str
    priority:str
    creator_id:int
    assignee_id:int|None
    due_at:str|None = None
    version:int
    model_config=ConfigDict(from_attributes=True)

class CommentCreate(BaseModel):
    body: str = Field(min_length=1, max_length=10000)

class CommentUpdate(BaseModel):
    body: str = Field(min_length=1, max_length=10000)

class CommentRead(BaseModel):
    id: int
    task_id: int
    author_id: int
    body: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)

class LabelCreate(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    color: str = Field(default="#64748b", pattern=r"^#[0-9A-Fa-f]{6}$")

class LabelUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=64)
    color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")

class LabelRead(BaseModel):
    id: int
    project_id: int
    name: str
    color: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class ProjectMemberCreate(BaseModel):
    email: EmailStr
    role: Literal["MEMBER", "PROJECT_MANAGER"] = "MEMBER"

class ProjectMemberRoleUpdate(BaseModel):
    role: Literal["MEMBER", "PROJECT_MANAGER"]

class ProjectMemberRead(BaseModel):
    id: int
    project_id: int
    user_id: int
    email: EmailStr
    full_name: str
    role: str
