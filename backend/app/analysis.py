from collections.abc import Iterable

# Role -> Skill -> {"required": 0..100, "weight": relative weight (sums to 100)}
ROLES: dict[str, dict[str, dict[str, int]]] = {
    "Data Analyst": {
        "Python": {"required": 80, "weight": 25},
        "SQL": {"required": 85, "weight": 25},
        "Statistics": {"required": 75, "weight": 20},
        "Data Visualization": {"required": 75, "weight": 15},
        "Excel": {"required": 70, "weight": 15},
    },
    "Frontend Developer": {
        "HTML": {"required": 85, "weight": 15},
        "CSS": {"required": 80, "weight": 15},
        "JavaScript": {"required": 85, "weight": 25},
        "React": {"required": 85, "weight": 25},
        "API Integration": {"required": 75, "weight": 20},
    },
    "Backend Developer": {
        "Python": {"required": 85, "weight": 25},
        "SQL": {"required": 85, "weight": 20},
        "REST APIs": {"required": 85, "weight": 25},
        "Database Management": {"required": 80, "weight": 15},
        "Git": {"required": 70, "weight": 15},
    },
    "Full Stack Developer": {
        "HTML": {"required": 80, "weight": 10},
        "CSS": {"required": 75, "weight": 10},
        "JavaScript": {"required": 85, "weight": 20},
        "React": {"required": 80, "weight": 20},
        "Python": {"required": 80, "weight": 20},
        "SQL": {"required": 80, "weight": 10},
        "REST APIs": {"required": 80, "weight": 10},
    },
    "Software Engineer": {
        "Programming": {"required": 85, "weight": 20},
        "Data Structures & Algorithms": {"required": 85, "weight": 25},
        "Operating Systems": {"required": 75, "weight": 15},
        "Database Management": {"required": 80, "weight": 20},
        "Software Engineering": {"required": 80, "weight": 20},
    },
    "Java Developer": {
        "Java": {"required": 90, "weight": 30},
        "Data Structures & Algorithms": {"required": 80, "weight": 20},
        "SQL": {"required": 80, "weight": 20},
        "REST APIs": {"required": 80, "weight": 15},
        "Software Engineering": {"required": 75, "weight": 15},
    },
}

# Overall readiness weights (sums to 100%)
READINESS_WEIGHTS = {
    "skills": 0.50,
    "projects": 0.20,
    "certifications": 0.10,
    "assessments": 0.10,
    "interviews": 0.10,
}


def analyze(
    career_goal: str | None,
    skills: dict[str, int],
    project_skills: Iterable[str] = (),
    cert_skills: Iterable[str] = (),
) -> dict:
    """Deterministic weighted skill-gap analysis for a student's career goal."""
    if not career_goal or career_goal not in ROLES:
        return {
            "readiness": None,
            "skills": [],
            "strong": [],
            "weak": [],
            "missing": [],
            "gaps": [],
            "priorities": [],
            "evidence_coverage": {},
            "message": "Select a career goal to generate your skill-gap analysis.",
        }

    student_lookup = {
        name.strip().lower(): max(0, min(100, int(score)))
        for name, score in skills.items()
    }
    proj_set = {s.strip().lower() for s in project_skills if s and s.strip()}
    cert_set = {s.strip().lower() for s in cert_skills if s and s.strip()}

    role_req = ROLES[career_goal]
    total_weight = sum(meta["weight"] for meta in role_req.values()) or 1

    strong: list[dict] = []
    weak: list[dict] = []
    missing: list[dict] = []
    gaps: list[dict] = []
    weighted_sum = 0.0
    evidence_coverage: dict[str, dict[str, bool]] = {}

    for skill_name, meta in role_req.items():
        key = skill_name.lower()
        required = meta["required"]
        weight = meta["weight"]
        has_skill = key in student_lookup
        current = student_lookup.get(key, 0)
        gap = max(0, required - current)

        attainment = min(1.0, current / required) if required > 0 else 1.0
        weighted_sum += attainment * weight

        in_projects = any(key == p or key in p or p in key for p in proj_set)
        in_certs = any(key == c or key in c or c in key for c in cert_set)
        evidence_coverage[skill_name] = {
            "project_backed": in_projects,
            "cert_backed": in_certs,
        }

        status = (
            "missing"
            if not has_skill or current == 0
            else ("strong" if current >= required else "weak")
        )
        entry = {
            "name": skill_name,      # used by existing App.jsx
            "skill": skill_name,     # used by ESE modules / API consumers
            "current": current if has_skill else None,
            "required": required,
            "weight": weight,
            "gap": gap,
            "weighted_gap": round((gap / 100.0) * weight, 2),
            "status": status,
            "project_backed": in_projects,
            "cert_backed": in_certs,
        }
        gaps.append(entry)
        if status == "strong":
            strong.append(entry)
        elif status == "missing":
            missing.append(entry)
        else:
            weak.append(entry)

    readiness = round((weighted_sum / total_weight) * 100, 1)
    priorities = sorted(
        [g for g in gaps if g["gap"] > 0],
        key=lambda x: (x["weighted_gap"], x["gap"], x["weight"]),
        reverse=True,
    )

    return {
        "readiness": readiness,
        "skills": gaps,  # backward-compatible key for App.jsx
        "strong": strong,
        "weak": weak,
        "missing": missing,
        "gaps": gaps,
        "priorities": priorities,
        "evidence_coverage": evidence_coverage,
        "message": None,
    }


def compute_component_scores(
    skill_readiness: float | None,
    project_statuses: Iterable[str],
    cert_count: int,
    assessment_percentages: Iterable[float],
    interview_scores: Iterable[int | None],
    answered_interview_count: int,
) -> dict:
    """Compute transparent 0-100 scores per readiness pillar and weighted overall readiness."""
    safe_skill_readiness = float(skill_readiness or 0.0)

    proj_pts = 0.0
    for st in project_statuses:
        s = (st or "").lower()
        if s == "completed":
            proj_pts += 35.0
        elif s == "in progress":
            proj_pts += 20.0
        else:
            proj_pts += 10.0
    project_score = round(min(100.0, proj_pts), 1)

    certification_score = round(min(100.0, cert_count * 35.0), 1)

    pcts = [max(0.0, min(100.0, p)) for p in assessment_percentages]
    assessment_score = round(sum(pcts) / len(pcts), 1) if pcts else 0.0

    valid_scores = [s for s in interview_scores if s is not None]
    if valid_scores:
        interview_score = round(
            sum(max(0, min(100, s)) for s in valid_scores) / len(valid_scores), 1
        )
    else:
        interview_score = round(min(100.0, answered_interview_count * 20.0), 1)

    overall = (
        safe_skill_readiness * READINESS_WEIGHTS["skills"]
        + project_score * READINESS_WEIGHTS["projects"]
        + certification_score * READINESS_WEIGHTS["certifications"]
        + assessment_score * READINESS_WEIGHTS["assessments"]
        + interview_score * READINESS_WEIGHTS["interviews"]
    )

    return {
        "overall_readiness": round(overall, 1),
        "skill_score": round(safe_skill_readiness, 1),
        "project_score": project_score,
        "certification_score": certification_score,
        "assessment_score": assessment_score,
        "interview_score": interview_score,
        "weights": READINESS_WEIGHTS,
    }
