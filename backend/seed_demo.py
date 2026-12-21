from datetime import date

from sqlalchemy import select

from app.analysis import analyze, compute_component_scores
from app.database import (
    ActionPlanTask,
    Assessment,
    Base,
    InterviewSession,
    ReadinessHistory,
    SessionLocal,
    StudentProfile,
    StudentSkill,
    User,
    engine,
)
from app.evidence import Certification, Project
from app.security import hash_password

DEMO_STUDENTS = [
    {
        "name": "Aarav Sharma (Demo)",
        "email": "aarav.demo@studentpulse.edu",
        "password": "DemoPass@123",
        "career_goal": "Frontend Developer",
        "profile": {
            "college_name": "Demo Institute of Technology",
            "course": "MCA",
            "semester": "3",
            "academic_year": "2025-2026",
            "technical_interests": "UI Engineering, React, Accessibility",
            "preferred_job_role": "Frontend Developer",
            "resume_summary": "MCA student focused on responsive React interfaces and REST API integration.",
        },
        "skills": {
            "HTML": 90,
            "CSS": 82,
            "JavaScript": 78,
            "React": 70,
            "API Integration": 60,
        },
        "projects": [
            {
                "title": "Portfolio Builder UI",
                "description": "Responsive React portfolio generator with dark mode and live preview.",
                "tech_stack": "React, Bootstrap, Vite",
                "category": "Web App",
                "status": "completed",
                "link": "https://github.com/example/portfolio-builder",
                "skills": ["HTML", "CSS", "JavaScript", "React"],
            },
            {
                "title": "Weather Live Dashboard",
                "description": "Fetches and visualizes live forecasts via REST APIs.",
                "tech_stack": "React, Axios",
                "category": "Web App",
                "status": "in progress",
                "link": "https://github.com/example/weather-dashboard",
                "skills": ["JavaScript", "React", "API Integration"],
            },
        ],
        "certs": [
            {
                "name": "Responsive Web Design",
                "issuer": "freeCodeCamp",
                "completed_on": date(2026, 2, 14),
                "url": "https://www.freecodecamp.org/certification/example/responsive-web-design",
                "skills": ["HTML", "CSS"],
            }
        ],
        "assessments": [
            ("Web Tech Midterm", "Web Technologies", "exam", 42, 50, date(2026, 3, 10), "JavaScript"),
            ("React Lab Test", "Frontend Lab", "lab", 26, 30, date(2026, 4, 2), "React"),
        ],
        "interview": (
            "Frontend Developer",
            "intermediate",
            "technical",
            "Explain the difference between useEffect dependencies and cleanup functions in React.",
            "useEffect runs after render whenever values in its dependency array change, and the returned cleanup function runs before re-running or unmounting to prevent memory leaks.",
            {
                "score": 82,
                "conceptual_correctness": "Accurate explanation of dependencies and cleanup lifecycle.",
                "missing_points": ["Could mention empty dependency array [] vs omitted array."],
                "clarity": "Clear and concise.",
                "suggested_improvements": "Give a brief event-listener or timer example.",
                "sample_improved_answer": "useEffect executes side effects when dependencies change; returning a cleanup function cancels subscriptions or timers before the next run or unmount.",
            },
            82,
        ),
    },
    {
        "name": "Priya Verma (Demo)",
        "email": "priya.demo@studentpulse.edu",
        "password": "DemoPass@123",
        "career_goal": "Data Analyst",
        "profile": {
            "college_name": "Demo Institute of Technology",
            "course": "MCA",
            "semester": "3",
            "academic_year": "2025-2026",
            "technical_interests": "SQL Analytics, Python, BI Dashboards",
            "preferred_job_role": "Data Analyst",
            "resume_summary": "Analytical student building SQL queries and Python visual reports.",
        },
        "skills": {
            "Python": 85,
            "SQL": 90,
            "Statistics": 65,
            "Data Visualization": 60,
            "Excel": 75,
        },
        "projects": [
            {
                "title": "Sales KPI SQL Tracker",
                "description": "PostgreSQL views and summary charts for regional sales.",
                "tech_stack": "PostgreSQL, Python",
                "category": "Analytics",
                "status": "completed",
                "link": "https://github.com/example/sales-kpi-tracker",
                "skills": ["Python", "SQL", "Data Visualization"],
            }
        ],
        "certs": [
            {
                "name": "SQL (Intermediate)",
                "issuer": "HackerRank",
                "completed_on": date(2026, 1, 20),
                "url": "https://www.hackerrank.com/certificates/example",
                "skills": ["SQL"],
            }
        ],
        "assessments": [
            ("DBMS End-Sem", "Database Management", "exam", 86, 100, date(2026, 3, 22), "SQL"),
        ],
        "interview": None,
    },
    {
        "name": "Rohan Patel (Demo)",
        "email": "rohan.demo@studentpulse.edu",
        "password": "DemoPass@123",
        "career_goal": "Backend Developer",
        "profile": {
            "college_name": "Demo Institute of Technology",
            "course": "B.Tech CS",
            "semester": "6",
            "academic_year": "2025-2026",
            "technical_interests": "APIs, Databases, System Design",
            "preferred_job_role": "Backend Developer",
            "resume_summary": "Aspiring backend developer learning FastAPI and PostgreSQL.",
        },
        "skills": {
            "Python": 55,
            "SQL": 45,
            "REST APIs": 40,
            "Git": 50,
        },
        "projects": [
            {
                "title": "Notes REST API",
                "description": "CRUD backend for personal study notes.",
                "tech_stack": "FastAPI, PostgreSQL",
                "category": "Backend API",
                "status": "planned",
                "link": None,
                "skills": ["Python", "REST APIs"],
            }
        ],
        "certs": [],
        "assessments": [
            ("Python Quiz 1", "Python Programming", "quiz", 11, 20, date(2026, 3, 18), "Python"),
        ],
        "interview": None,
    },
    {
        "name": "Sneha Nair (Demo)",
        "email": "sneha.demo@studentpulse.edu",
        "password": "DemoPass@123",
        "career_goal": "Software Engineer",
        "profile": {
            "college_name": "Demo Institute of Technology",
            "course": "MCA",
            "semester": "4",
            "academic_year": "2025-2026",
            "technical_interests": "DSA, OS, Clean Architecture",
            "preferred_job_role": "Software Engineer",
            "resume_summary": "Final-year MCA student preparing for software engineering placements.",
        },
        "skills": {
            "Programming": 82,
            "Data Structures & Algorithms": 68,
            "Operating Systems": 55,
            "Database Management": 72,
            "Software Engineering": 78,
        },
        "projects": [
            {
                "title": "Issue Tracker Lite",
                "description": "Full-stack bug tracker with role-based access.",
                "tech_stack": "React, FastAPI, PostgreSQL",
                "category": "Full Stack",
                "status": "completed",
                "link": "https://github.com/example/issue-tracker-lite",
                "skills": ["Programming", "Database Management", "Software Engineering"],
            }
        ],
        "certs": [
            {
                "name": "Software Engineering Foundations",
                "issuer": "Coursera",
                "completed_on": date(2026, 5, 1),
                "url": "https://www.coursera.org/verify/example",
                "skills": ["Software Engineering"],
            }
        ],
        "assessments": [
            ("DSA Coding Test", "DSA", "coding test", 74, 100, date(2026, 4, 12), "Data Structures & Algorithms"),
        ],
        "interview": None,
    },
]


def seed() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        for item in DEMO_STUDENTS:
            existing = db.scalar(select(User).where(User.email == item["email"]))
            if existing:
                print(f"Skipped existing: {item['email']}")
                continue

            user = User(
                name=item["name"],
                email=item["email"],
                password_hash=hash_password(item["password"]),
                role="student",
                career_goal=item["career_goal"],
                is_demo=True,
            )
            db.add(user)
            db.flush()

            db.add(StudentProfile(user_id=user.id, **item["profile"]))

            for sk_name, sk_score in item["skills"].items():
                db.add(StudentSkill(user_id=user.id, name=sk_name, score=sk_score))

            for p in item["projects"]:
                db.add(Project(user_id=user.id, **p))

            for c in item["certs"]:
                db.add(Certification(user_id=user.id, **c))

            assess_pcts = []
            for title, subject, cat, marks, max_m, d, rel_sk in item["assessments"]:
                db.add(
                    Assessment(
                        user_id=user.id,
                        title=title,
                        subject=subject,
                        category=cat,
                        marks_obtained=marks,
                        max_marks=max_m,
                        assessed_on=d,
                        related_skill=rel_sk,
                    )
                )
                assess_pcts.append((marks / max_m) * 100)

            iv_scores = []
            answered_count = 0
            if item["interview"]:
                role, diff, qtype, q, ans, fb, sc = item["interview"]
                db.add(
                    InterviewSession(
                        user_id=user.id,
                        target_role=role,
                        difficulty=diff,
                        question_type=qtype,
                        question=q,
                        student_answer=ans,
                        feedback=fb,
                        score=sc,
                    )
                )
                iv_scores.append(sc)
                answered_count = 1

            proj_skills = [sk for p in item["projects"] for sk in p["skills"]]
            cert_skills = [sk for c in item["certs"] for sk in c["skills"]]
            analysis = analyze(item["career_goal"], item["skills"], proj_skills, cert_skills)

            for idx, prio in enumerate(analysis["priorities"][:2], start=1):
                db.add(
                    ActionPlanTask(
                        user_id=user.id,
                        title=f"Close gap in {prio['name']}",
                        description=f"Raise {prio['name']} from {prio['current'] or 0} to {prio['required']}.",
                        skill_name=prio["name"],
                        priority="high" if idx == 1 else "medium",
                        week_number=idx,
                        status="pending",
                        source="python",
                    )
                )

            comp = compute_component_scores(
                skill_readiness=analysis["readiness"],
                project_statuses=[p["status"] for p in item["projects"]],
                cert_count=len(item["certs"]),
                assessment_percentages=assess_pcts,
                interview_scores=iv_scores,
                answered_interview_count=answered_count,
            )
            db.add(
                ReadinessHistory(
                    user_id=user.id,
                    career_goal=item["career_goal"],
                    overall_score=comp["overall_readiness"],
                    skill_score=comp["skill_score"],
                    project_score=comp["project_score"],
                    certification_score=comp["certification_score"],
                    interview_score=comp["interview_score"],
                )
            )
            print(f"Seeded demo student: {item['email']} (overall={comp['overall_readiness']}%)")

        db.commit()
    print("Demo seeding complete.")


if __name__ == "__main__":
    seed()
