from datetime import date, datetime

from pydantic import BaseModel, Field


class RegisterIn(BaseModel):
    email: str
    password: str = Field(min_length=8)
    display_name: str
    role: str = Field(pattern="^(student|company)$")


class LoginIn(BaseModel):
    email: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    role: str
    display_name: str


class UniversityCreate(BaseModel):
    name: str
    email: str
    password: str = Field(min_length=8)


class DiplomaCreate(BaseModel):
    student_email: str
    degree_title: str
    field: str
    level: str                      # Licence | Master | Ingénieur | Doctorat
    graduation_date: date
    honors: str = ""
    courses: list[str] = Field(min_length=1)


class DiplomaOut(BaseModel):
    id: str
    hash: str
    status: str
    searchable: bool
    summary: str | None
    skills: list[str]
    degree_title: str
    issuer: str
    graduation_date: str
    created_at: datetime


class ConsentIn(BaseModel):
    searchable: bool


class ShareOut(BaseModel):
    qr_payload: str                 # chaîne JSON à encoder en QR
    expires_at: datetime


class VerifySharedIn(BaseModel):
    diploma_id: str
    token: str


class SearchIn(BaseModel):
    query: str = Field(min_length=3)
    limit: int = Field(default=10, ge=1, le=50)