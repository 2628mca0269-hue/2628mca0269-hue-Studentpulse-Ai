from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import (
    ActionPlanTask,
    Assessment,
    ReadinessHistory,
    StudentProfile,
    User,
    get_db,
)
from app.security import require

router = APIRouter(prefix="/api/me", tags=["student-modules"])
student = require("student")


# --- Profile ---
class ProfileIn(BaseModel):
    college_name: str = Field(default="", max_length=150)
    course: str = Field(default="", max_length=100)
    semester: str = Field(default="", max_length=40)
    academic_year: str = Field(default="", max_length=40)
    technical_interests: str = Field(default="", max_length=1000)
    preferred_job_role: str = Field(default="", max_length=100)
    resume_summary: str = Field(default="", max_length=3000)


class ProfileOut(ProfileIn):
    model_config = ConfigDict(from_attributes=True)
    updated_at: datetime | None = None


@router.get("/profile", response_model=ProfileOut)
def get_profile(user: User = Depends(student), db: Session = Depends(get_db)):
    profile = db.scalar(
        select(StudentProfile).where(StudentProfile.user_id == user.id)
    )
    if not profile:
        return ProfileOut()
    return profile


@router.put("/profile", response_model=ProfileOut)
def upsert_profile(
    data: ProfileIn, user: User = Depends(student), db: Session = Depends(get_db)
):
    profile = db.scalar(
        select(StudentProfile).where(StudentProfile.user_id == user.id)
    )
    if not profile:
        profile = StudentProfile(user_id=user.id, **data.model_dump())
        db.add(profile)
    else:
        for key, value in data.model_dump().items():
            setattr(profile, key, value)
    db.commit()
    db.refresh(profile)
    return profile


# --- Assessments ---
class AssessmentIn(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    subject: str = Field(min_length=2, max_length=100)
    category: str = Field(
        default="exam", pattern="^(exam|quiz|assignment|lab|coding test|other)$"
    )
    marks_obtained: float = Field(ge=0)
    max_marks: float = Field(gt=0)
    assessed_on: date
    related_skill: str | None = Field(default=None, max_length=60)
    notes: str = Field(default="", max_length=500)

    @model_validator(mode="after")
    def check_marks(self):
        if self.marks_obtained > self.max_marks:
            raise ValueError("Marks obtained cannot exceed maximum marks")
        return self


class AssessmentOut(AssessmentIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    percentage: float = 0.0


def _serialize_assessment(item: Assessment) -> dict:
    pct = round((item.marks_obtained / item.max_marks) * 100, 1) if item.max_marks else 0.0
    return {
        "id": item.id,
        "title": item.title,
        "subject": item.subject,
        "category": item.category,
        "marks_obtained": item.marks_obtained,
        "max_marks": item.max_marks,
        "assessed_on": item.assessed_on,
        "related_skill": item.related_skill,
        "notes": item.notes,
        "percentage": pct,
    }


@router.get("/assessments", response_model=list[AssessmentOut])
def list_assessments(user: User = Depends(student), db: Session = Depends(get_db)):
    items = db.scalars(
        select(Assessment)
        .where(Assessment.user_id == user.id)
        .order_by(Assessment.assessed_on.desc(), Assessment.id.desc())
    ).all()
    return [_serialize_assessment(a) for a in items]


@router.post("/assessments", response_model=AssessmentOut, status_code=201)
def create_assessment(
    data: AssessmentIn, user: User = Depends(student), db: Session = Depends(get_db)
):
    item = Assessment(user_id=user.id, **data.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return _serialize_assessment(item)


@router.put("/assessments/{item_id}", response_model=AssessmentOut)
def update_assessment(
    item_id: int,
    data: AssessmentIn,
    user: User = Depends(student),
    db: Session = Depends(get_db),
):
    item = db.get(Assessment, item_id)
    if not item or item.user_id != user.id:
        raise HTTPException(404, "Assessment not found")
    for key, value in data.model_dump().items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return _serialize_assessment(item)


@router.delete("/assessments/{item_id}")
def delete_assessment(
    item_id: int, user: User = Depends(student), db: Session = Depends(get_db)
):
    item = db.get(Assessment, item_id)
    if not item or item.user_id != user.id:
        raise HTTPException(404, "Assessment not found")
    db.delete(item)
    db.commit()
    return {"ok": True}


# --- Action Plan Tasks ---
class TaskIn(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    description: str = Field(default="", max_length=1000)
    skill_name: str = Field(min_length=1, max_length=60)
    priority: str = Field(default="medium", pattern="^(high|medium|low)$")
    week_number: int = Field(default=1, ge=1, le=24)
    status: str = Field(default="pending", pattern="^(pending|in progress|completed)$")
    source: str = Field(default="manual", pattern="^(manual|python|gemini)$")


class TaskStatusUpdate(BaseModel):
    status: str = Field(pattern="^(pending|in progress|completed)$")


class TaskOut(TaskIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


@router.get("/action-plan", response_model=list[TaskOut])
def list_tasks(user: User = Depends(student), db: Session = Depends(get_db)):
    return db.scalars(
        select(ActionPlanTask)
        .where(ActionPlanTask.user_id == user.id)
        .order_by(ActionPlanTask.week_number, ActionPlanTask.id)
    ).all()


@router.post("/action-plan", response_model=TaskOut, status_code=201)
def create_task(
    data: TaskIn, user: User = Depends(student), db: Session = Depends(get_db)
):
    task = ActionPlanTask(user_id=user.id, **data.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.patch("/action-plan/{task_id}/status", response_model=TaskOut)
def update_task_status(
    task_id: int,
    data: TaskStatusUpdate,
    user: User = Depends(student),
    db: Session = Depends(get_db),
):
    task = db.get(ActionPlanTask, task_id)
    if not task or task.user_id != user.id:
        raise HTTPException(404, "Task not found")
    task.status = data.status
    db.commit()
    db.refresh(task)
    return task


@router.delete("/action-plan/{task_id}")
def delete_task(
    task_id: int, user: User = Depends(student), db: Session = Depends(get_db)
):
    task = db.get(ActionPlanTask, task_id)
    if not task or task.user_id != user.id:
        raise HTTPException(404, "Task not found")
    db.delete(task)
    db.commit()
    return {"ok": True}


# --- Readiness History ---
class HistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    career_goal: str
    overall_score: float
    skill_score: float
    project_score: float
    certification_score: float
    interview_score: float
    recorded_at: datetime


@router.get("/readiness/history", response_model=list[HistoryOut])
def get_readiness_history(user: User = Depends(student), db: Session = Depends(get_db)):
    return db.scalars(
        select(ReadinessHistory)
        .where(ReadinessHistory.user_id == user.id)
        .order_by(ReadinessHistory.recorded_at)
    ).all()
