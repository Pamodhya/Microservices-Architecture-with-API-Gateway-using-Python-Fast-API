from pydantic import BaseModel
from typing import Optional

class Course(BaseModel):
    id: int
    name: str
    code: str
    credits: int
    department: str

class CourseCreate(BaseModel):
    name: str
    code: str
    credits: int
    department: str

class CourseUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    credits: Optional[int] = None
    department: Optional[str] = None