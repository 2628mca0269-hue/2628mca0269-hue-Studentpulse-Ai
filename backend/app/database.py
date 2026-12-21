from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

from app.core.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="student")
    career_goal: Mapped[str | None] = mapped_column(String(80), default=None)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    skills: Mapped[list["StudentSkill"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    profile: Mapped["StudentProfile | None"] = relationship(
        back_populates="user", cascade="all, delete-orphan", uselist=False
    )


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True
    )
    college_name: Mapped[str] = mapped_column(String(150), default="")
    course: Mapped[str] = mapped_column(String(100), default="")
    semester: Mapped[str] = mapped_column(String(40), default="")
    academic_year: Mapped[str] = mapped_column(String(40), default="")
    technical_interests: Mapped[str] = mapped_column(Text, default="")
    preferred_job_role: Mapped[str] = mapped_column(String(100), default="")
    resume_summary: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="profile")


class StudentSkill(Base):
    __tablename__ = "student_skills"
    __table_args__ = (
        UniqueConstraint("user_id", "name"),
        CheckConstraint("score BETWEEN 0 AND 100"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(60))
    score: Mapped[int] = mapped_column(Integer)

    user: Mapped["User"] = relationship(back_populates="skills")


class Assessment(Base):
    __tablename__ = "assessments"
    __table_args__ = (
        CheckConstraint("marks_obtained >= 0"),
        CheckConstraint("max_marks > 0"),
        CheckConstraint("marks_obtained <= max_marks"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(120))
    subject: Mapped[str] = mapped_column(String(100))
    category: Mapped[str] = mapped_column(String(40), default="exam")
    marks_obtained: Mapped[float] = mapped_column(Float)
    max_marks: Mapped[float] = mapped_column(Float, default=100.0)
    assessed_on: Mapped[date] = mapped_column(Date)
    related_skill: Mapped[str | None] = mapped_column(String(60), default=None)
    notes: Mapped[str] = mapped_column(Text, default="")


class ActionPlanTask(Base):
    __tablename__ = "action_plan_tasks"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'in progress', 'completed')"),
        CheckConstraint("priority IN ('high', 'medium', 'low')"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    skill_name: Mapped[str] = mapped_column(String(60))
    priority: Mapped[str] = mapped_column(String(20), default="medium")
    week_number: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    source: Mapped[str] = mapped_column(String(20), default="gemini")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    target_role: Mapped[str] = mapped_column(String(80))
    difficulty: Mapped[str] = mapped_column(String(20))
    question_type: Mapped[str] = mapped_column(String(30))
    question: Mapped[str] = mapped_column(Text)
    student_answer: Mapped[str | None] = mapped_column(Text, default=None)
    feedback: Mapped[dict | None] = mapped_column(JSON, default=None)
    score: Mapped[int | None] = mapped_column(Integer, default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class ReadinessHistory(Base):
    __tablename__ = "readiness_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    career_goal: Mapped[str] = mapped_column(String(80))
    overall_score: Mapped[float] = mapped_column(Float)
    skill_score: Mapped[float] = mapped_column(Float)
    project_score: Mapped[float] = mapped_column(Float)
    certification_score: Mapped[float] = mapped_column(Float)
    interview_score: Mapped[float] = mapped_column(Float)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


def get_db():
    with SessionLocal() as db:
        yield db
