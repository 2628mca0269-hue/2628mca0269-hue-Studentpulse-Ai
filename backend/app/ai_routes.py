from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analysis import ROLES, analyze
from app.database import ActionPlanTask, InterviewSession, StudentProfile, User, get_db
from app.evidence import Certification, Project
from app.gemini_service import (
    career_assistant_chat,
    evaluate_interview_answer,
    explain_skill_gaps,
    generate_action_plan_tasks,
    generate_interview_question,
    recommend_careers,
)
from app.security import require

router = APIRouter(prefix="/api/me/ai", tags=["gemini-ai"])
student = require("student")


def _build_context(user: User, db: Session) -> dict:
    skills_map = {s.name: s.score for s in user.skills}
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    projects = db.scalars(select(Project).where(Project.user_id == user.id)).all()
    certs = db.scalars(select(Certification).where(Certification.user_id == user.id)).all()

    proj_skills = [sk for p in projects for sk in (p.skills or [])]
    cert_skills = [sk for c in certs for sk in (c.skills or [])]
    analysis = analyze(user.career_goal, skills_map, proj_skills, cert_skills)

    return {
        "name": user.name,
        "career_goal": user.career_goal,
        "course": profile.course if profile else "",
        "semester": profile.semester if profile else "",
        "technical_interests": profile.technical_interests if profile else "",
        "python_skill_readiness": analysis["readiness"],
        "skills": skills_map,
        "priorities": analysis["priorities"],
        "strong_skills": [s["name"] for s in analysis["strong"]],
        "weak_skills": [s["name"] for s in analysis["weak"]],
        "missing_skills": [s["name"] for s in analysis["missing"]],
        "projects": [
            {"title": p.title, "status": p.status, "skills": p.skills} for p in projects
        ],
        "certifications": [
            {"name": c.name, "issuer": c.issuer, "skills": c.skills} for c in certs
        ],
    }


class ActionPlanRequest(BaseModel):
    weeks: int = Field(default=4, ge=1, le=12)


class AssistantRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1500)


class InterviewGenerateRequest(BaseModel):
    target_role: str | None = None
    difficulty: str = Field(
        default="intermediate", pattern="^(beginner|intermediate|advanced)$"
    )
    question_type: str = Field(
        default="technical", pattern="^(technical|conceptual|practical|scenario)$"
    )


class InterviewAnswerRequest(BaseModel):
    answer: str = Field(min_length=5, max_length=4000)


class InterviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    target_role: str
    difficulty: str
    question_type: str
    question: str
    student_answer: str | None
    feedback: dict | None
    score: int | None
    created_at: datetime


@router.post("/explain-gaps")
def api_explain_gaps(user: User = Depends(student), db: Session = Depends(get_db)):
    if not user.career_goal:
        raise HTTPException(422, "Select a career goal first.")
    ctx = _build_context(user, db)
    return {"explanation": explain_skill_gaps(ctx)}


@router.post("/career-recommendations")
def api_career_recommendations(
    user: User = Depends(student), db: Session = Depends(get_db)
):
    ctx = _build_context(user, db)
    return {"recommendations": recommend_careers(ctx)}


@router.post("/generate-action-plan")
def api_generate_action_plan(
    data: ActionPlanRequest,
    user: User = Depends(student),
    db: Session = Depends(get_db),
):
    if not user.career_goal:
        raise HTTPException(422, "Select a career goal first.")
    ctx = _build_context(user, db)
    generated = generate_action_plan_tasks(ctx, weeks=data.weeks)

    created = []
    for item in generated[:8]:
        title = str(item.get("title", "")).strip()[:160]
        if not title:
            continue
        priority = str(item.get("priority", "medium")).lower()
        if priority not in ("high", "medium", "low"):
            priority = "medium"
        try:
            week_num = max(1, min(data.weeks, int(item.get("week_number", 1))))
        except (TypeError, ValueError):
            week_num = 1

        task = ActionPlanTask(
            user_id=user.id,
            title=title,
            description=str(item.get("description", ""))[:1000],
            skill_name=str(item.get("skill_name", "General"))[:60],
            priority=priority,
            week_number=week_num,
            status="pending",
            source="gemini",
        )
        db.add(task)
        created.append(task)

    db.commit()
    for t in created:
        db.refresh(t)
    return {"added_count": len(created), "tasks": [
        {
            "id": t.id,
            "title": t.title,
            "description": t.description,
            "skill_name": t.skill_name,
            "priority": t.priority,
            "week_number": t.week_number,
            "status": t.status,
            "source": t.source,
        }
        for t in created
    ]}


@router.post("/assistant")
def api_assistant(
    data: AssistantRequest,
    user: User = Depends(student),
    db: Session = Depends(get_db),
):
    ctx = _build_context(user, db)
    return {"reply": career_assistant_chat(data.question, ctx)}


@router.get("/interviews", response_model=list[InterviewOut])
def api_list_interviews(
    user: User = Depends(student), db: Session = Depends(get_db)
):
    return db.scalars(
        select(InterviewSession)
        .where(InterviewSession.user_id == user.id)
        .order_by(InterviewSession.created_at.desc())
    ).all()


@router.post("/interviews/generate", response_model=InterviewOut, status_code=201)
def api_generate_interview(
    data: InterviewGenerateRequest,
    user: User = Depends(student),
    db: Session = Depends(get_db),
):
    role = data.target_role or user.career_goal
    if not role or role not in ROLES:
        raise HTTPException(422, "Select a valid career goal or target role first.")
    skills_map = {s.name: s.score for s in user.skills}
    question = generate_interview_question(
        role, data.difficulty, data.question_type, skills_map
    )
    session = InterviewSession(
        user_id=user.id,
        target_role=role,
        difficulty=data.difficulty,
        question_type=data.question_type,
        question=question,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.post("/interviews/{session_id}/answer", response_model=InterviewOut)
def api_answer_interview(
    session_id: int,
    data: InterviewAnswerRequest,
    user: User = Depends(student),
    db: Session = Depends(get_db),
):
    session = db.get(InterviewSession, session_id)
    if not session or session.user_id != user.id:
        raise HTTPException(404, "Interview session not found.")

    feedback = evaluate_interview_answer(
        session.target_role,
        session.difficulty,
        session.question_type,
        session.question,
        data.answer,
    )
    session.student_answer = data.answer
    session.feedback = feedback
    session.score = feedback["score"]
    db.commit()
    db.refresh(session)
    return session
