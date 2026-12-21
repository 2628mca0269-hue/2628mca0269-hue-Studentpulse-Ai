from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator
from sqlalchemy import ForeignKey, String, select
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.database import Base, User, get_db
from app.security import require


class Owned:
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    skills: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)


class Project(Owned, Base):
    __tablename__ = "projects"

    title: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(String(1000))
    tech_stack: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(60))
    status: Mapped[str] = mapped_column(String(20))
    link: Mapped[str | None] = mapped_column(String(500), default=None)


class Certification(Owned, Base):
    __tablename__ = "certifications"

    name: Mapped[str] = mapped_column(String(120))
    issuer: Mapped[str] = mapped_column(String(120))
    completed_on: Mapped[date]
    url: Mapped[str | None] = mapped_column(String(500), default=None)


def _clean_skills(values: list[str]) -> list[str]:
    seen: set[str] = set()
    cleaned: list[str] = []
    for item in values:
        text = item.strip()
        key = text.lower()
        if text and key not in seen:
            seen.add(key)
            cleaned.append(text)
    return cleaned


def _blank_to_none(value: str | None) -> str | None:
    if isinstance(value, str) and not value.strip():
        return None
    return value


class ProjectIn(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    description: str = Field(max_length=1000)
    tech_stack: str = Field(max_length=200)
    category: str = Field(max_length=60)
    status: str = Field(pattern="^(planned|in progress|completed)$")
    link: HttpUrl | None = None
    skills: list[str] = Field(default_factory=list)

    @field_validator("link", mode="before")
    @classmethod
    def normalize_link(cls, value):
        return _blank_to_none(value)

    @field_validator("skills")
    @classmethod
    def normalize_skills(cls, value: list[str]) -> list[str]:
        return _clean_skills(value)


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    tech_stack: str
    category: str
    status: str
    link: str | None
    skills: list[str]


class CertificationIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    issuer: str = Field(min_length=2, max_length=120)
    completed_on: date
    url: HttpUrl | None = None
    skills: list[str] = Field(default_factory=list)

    @field_validator("url", mode="before")
    @classmethod
    def normalize_url(cls, value):
        return _blank_to_none(value)

    @field_validator("skills")
    @classmethod
    def normalize_skills(cls, value: list[str]) -> list[str]:
        return _clean_skills(value)


class CertificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    issuer: str
    completed_on: date
    url: str | None
    skills: list[str]


router = APIRouter(prefix="/api/me", tags=["evidence"])
student = require("student")


def _get_owned(model, item_id: int, user: User, db: Session):
    item = db.get(model, item_id)
    if not item or item.user_id != user.id:
        raise HTTPException(404, "Record not found")
    return item


@router.get("/projects", response_model=list[ProjectOut])
def list_projects(user: User = Depends(student), db: Session = Depends(get_db)):
    return db.scalars(
        select(Project).where(Project.user_id == user.id).order_by(Project.id)
    ).all()


@router.post("/projects", response_model=ProjectOut, status_code=201)
def create_project(
    data: ProjectIn, user: User = Depends(student), db: Session = Depends(get_db)
):
    payload = data.model_dump()
    payload["link"] = str(data.link) if data.link else None
    item = Project(user_id=user.id, **payload)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/projects/{item_id}", response_model=ProjectOut)
def update_project(
    item_id: int,
    data: ProjectIn,
    user: User = Depends(student),
    db: Session = Depends(get_db),
):
    item = _get_owned(Project, item_id, user, db)
    payload = data.model_dump()
    payload["link"] = str(data.link) if data.link else None
    for key, value in payload.items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/projects/{item_id}")
def delete_project(
    item_id: int, user: User = Depends(student), db: Session = Depends(get_db)
):
    db.delete(_get_owned(Project, item_id, user, db))
    db.commit()
    return {"ok": True}


@router.get("/certifications", response_model=list[CertificationOut])
def list_certifications(
    user: User = Depends(student), db: Session = Depends(get_db)
):
    return db.scalars(
        select(Certification)
        .where(Certification.user_id == user.id)
        .order_by(Certification.id)
    ).all()


@router.post("/certifications", response_model=CertificationOut, status_code=201)
def create_certification(
    data: CertificationIn,
    user: User = Depends(student),
    db: Session = Depends(get_db),
):
    payload = data.model_dump()
    payload["url"] = str(data.url) if data.url else None
    item = Certification(user_id=user.id, **payload)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/certifications/{item_id}", response_model=CertificationOut)
def update_certification(
    item_id: int,
    data: CertificationIn,
    user: User = Depends(student),
    db: Session = Depends(get_db),
):
    item = _get_owned(Certification, item_id, user, db)
    payload = data.model_dump()
    payload["url"] = str(data.url) if data.url else None
    for key, value in payload.items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/certifications/{item_id}")
def delete_certification(
    item_id: int, user: User = Depends(student), db: Session = Depends(get_db)
):
    db.delete(_get_owned(Certification, item_id, user, db))
    db.commit()
    return {"ok": True}
