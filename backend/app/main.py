from collections import Counter

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.ai_routes import router as ai_router


from app.analysis import ROLES, analyze, compute_component_scores
from app.core.config import settings
from app.database import (
    ActionPlanTask,
    Assessment,
    Base,
    InterviewSession,
    ReadinessHistory,
    StudentSkill,
    User,
    engine,
    get_db,
)
from app.evidence import Certification, Project
from app.evidence import router as evidence_router
from app.security import hash_password, make_token, require, verify_password
from app.student_modules import router as student_modules_router

Base.metadata.create_all(engine)

app = FastAPI(title=settings.app_name)
app.include_router(evidence_router)
app.include_router(student_modules_router)
app.include_router(ai_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class Register(Login):
    name: str = Field(min_length=2, max_length=80)


class Goal(BaseModel):
    career_goal: str


class SkillIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    score: int = Field(ge=0, le=100)


def build_student_report(user: User, db: Session) -> dict:
    skills_map = {s.name: s.score for s in user.skills}
    projects = db.scalars(select(Project).where(Project.user_id == user.id)).all()
    certs = db.scalars(select(Certification).where(Certification.user_id == user.id)).all()
    assessments = db.scalars(select(Assessment).where(Assessment.user_id == user.id)).all()
    interviews = db.scalars(
        select(InterviewSession).where(InterviewSession.user_id == user.id)
    ).all()
    tasks = db.scalars(select(ActionPlanTask).where(ActionPlanTask.user_id == user.id)).all()

    proj_skills = [sk for p in projects for sk in (p.skills or [])]
    cert_skills = [sk for c in certs for sk in (c.skills or [])]
    skill_analysis = analyze(user.career_goal, skills_map, proj_skills, cert_skills)

    assessment_pcts = [
        (a.marks_obtained / a.max_marks) * 100 for a in assessments if a.max_marks > 0
    ]
    answered_interviews = [i for i in interviews if i.student_answer]
    component_scores = compute_component_scores(
        skill_readiness=skill_analysis["readiness"],
        project_statuses=[p.status for p in projects],
        cert_count=len(certs),
        assessment_percentages=assessment_pcts,
        interview_scores=[i.score for i in answered_interviews],
        answered_interview_count=len(answered_interviews),
    )

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "career_goal": user.career_goal,
        "is_demo": user.is_demo,
        "my_skills": skills_map,
        **skill_analysis,
        "components": component_scores,
        "counts": {
            "projects_total": len(projects),
            "projects_completed": sum(1 for p in projects if p.status == "completed"),
            "certifications": len(certs),
            "assessments": len(assessments),
            "interviews_practiced": len(answered_interviews),
            "tasks_total": len(tasks),
            "tasks_completed": sum(1 for t in tasks if t.status == "completed"),
        },
    }


def record_readiness_snapshot(user: User, db: Session) -> None:
    if not user.career_goal or user.career_goal not in ROLES:
        return
    rep = build_student_report(user, db)
    comp = rep["components"]
    db.add(
        ReadinessHistory(
            user_id=user.id,
            career_goal=user.career_goal,
            overall_score=comp["overall_readiness"],
            skill_score=comp["skill_score"],
            project_score=comp["project_score"],
            certification_score=comp["certification_score"],
            interview_score=comp["interview_score"],
        )
    )
    db.commit()


@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.app_name}


@app.post("/api/register", status_code=201)
def register(data: Register, db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email already registered")
    user = User(
        name=data.name.strip(),
        email=email,
        password_hash=hash_password(data.password),
        role="student",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"token": make_token(user), "role": user.role, "name": user.name}


@app.post("/api/login")
def login(data: Login, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password")
    return {"token": make_token(user), "role": user.role, "name": user.name}


@app.get("/api/me")
def me(user: User = Depends(require("student")), db: Session = Depends(get_db)):
    return {**build_student_report(user, db), "roles": list(ROLES)}


@app.put("/api/me/goal")
def set_goal(
    data: Goal, user: User = Depends(require("student")), db: Session = Depends(get_db)
):
    if data.career_goal not in ROLES:
        raise HTTPException(422, "Unknown career goal")
    user.career_goal = data.career_goal
    db.commit()
    record_readiness_snapshot(user, db)
    return {"ok": True}


@app.put("/api/me/skills")
def save_skill(
    data: SkillIn, user: User = Depends(require("student")), db: Session = Depends(get_db)
):
    clean_name = data.name.strip()
    skill = next(
        (s for s in user.skills if s.name.lower() == clean_name.lower()), None
    )
    if skill:
        skill.score = data.score
    else:
        user.skills.append(StudentSkill(name=clean_name, score=data.score))
    db.commit()
    record_readiness_snapshot(user, db)
    return {"ok": True}


@app.delete("/api/me/skills/{name}")
def delete_skill(
    name: str, user: User = Depends(require("student")), db: Session = Depends(get_db)
):
    target = name.strip().lower()
    user.skills = [s for s in user.skills if s.name.lower() != target]
    db.commit()
    record_readiness_snapshot(user, db)
    return {"ok": True}


@app.get("/api/students")
def list_students(
    search: str = "",
    min_readiness: float = Query(default=0, ge=0, le=100),
    max_readiness: float = Query(default=100, ge=0, le=100),
    user: User = Depends(require("faculty")),
    db: Session = Depends(get_db),
):
    _ = user
    all_students = db.scalars(
        select(User).where(User.role == "student").order_by(User.name)
    ).all()
    q = search.strip().lower()
    rows = []
    for stu in all_students:
        rep = build_student_report(stu, db)
        overall = rep["components"]["overall_readiness"]
        if not (min_readiness <= overall <= max_readiness):
            continue
        if q:
            hit = (
                q in rep["name"].lower()
                or (rep["career_goal"] and q in rep["career_goal"].lower())
                or any(q in s.lower() for s in rep["my_skills"])
            )
            if not hit:
                continue
        rows.append(rep)
    return rows


@app.get("/api/faculty/overview")
def faculty_overview(
    user: User = Depends(require("faculty")), db: Session = Depends(get_db)
):
    _ = user
    all_students = db.scalars(select(User).where(User.role == "student")).all()
    reports = [build_student_report(stu, db) for stu in all_students]

    total = len(reports)
    if total == 0:
        return {
            "total_students": 0,
            "avg_readiness": 0.0,
            "needs_improvement_count": 0,
            "total_projects": 0,
            "total_certifications": 0,
            "total_interviews": 0,
            "top_skill_gaps": [],
            "students_requiring_improvement": [],
        }

    overalls = [r["components"]["overall_readiness"] for r in reports]
    needs_improvement = [r for r in reports if r["components"]["overall_readiness"] < 60]

    gap_counter: Counter[str] = Counter()
    for r in reports:
        for g in r["gaps"]:
            if g["gap"] > 0:
                gap_counter[g["skill"]] += 1

    return {
        "total_students": total,
        "avg_readiness": round(sum(overalls) / total, 1),
        "needs_improvement_count": len(needs_improvement),
        "total_projects": sum(r["counts"]["projects_total"] for r in reports),
        "total_certifications": sum(r["counts"]["certifications"] for r in reports),
        "total_interviews": sum(r["counts"]["interviews_practiced"] for r in reports),
        "top_skill_gaps": [
            {"skill": skill, "students_missing_or_weak": count}
            for skill, count in gap_counter.most_common(8)
        ],
        "students_requiring_improvement": [
            {
                "id": r["id"],
                "name": r["name"],
                "career_goal": r["career_goal"],
                "overall_readiness": r["components"]["overall_readiness"],
                "top_gap": r["priorities"][0]["skill"] if r["priorities"] else None,
            }
            for r in sorted(
                needs_improvement, key=lambda x: x["components"]["overall_readiness"]
            )[:10]
        ],
    }
