import { useEffect, useState } from "react";
import axios from "axios";
import { AIAssistantTab, InterviewTab } from "./AIWorkspace.jsx";

import {
  AlertTriangle,
  Award,
  Bot,
  CheckSquare,
  FolderKanban,
  LayoutDashboard,
  LogOut,
  MessageSquareCode,
  Search,
  Sparkles,
  Target,
  Trash2,
  TrendingUp,
  User as UserIcon,
  Users,
  X,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import Evidence from "./Evidence.jsx";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000",
});

api.interceptors.request.use((config) => {
  const saved = JSON.parse(localStorage.getItem("session") || "null");
  if (saved?.token) {
    config.headers.Authorization = `Bearer ${saved.token}`;
  }
  return config;
});

api.interceptors.response.use(undefined, (err) => {
  if (err.response?.status === 401 && localStorage.getItem("session")) {
    localStorage.removeItem("session");
    window.location.reload();
  }
  return Promise.reject(err);
});

const getMsg = (err) => {
  const detail = err?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg;
  return "Request failed. Check your input and ensure the backend is running.";
};

const formData = (e) => {
  e.preventDefault();
  return Object.fromEntries(new FormData(e.target));
};

function Auth({ onLogin }) {
  const [isRegister, setIsRegister] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = (e) => {
    const body = formData(e);
    setLoading(true);
    setError("");
    api
      .post(isRegister ? "/api/register" : "/api/login", body)
      .then((r) => onLogin(r.data))
      .catch((err) => setError(getMsg(err)))
      .finally(() => setLoading(false));
  };

  return (
    <div className="d-flex align-items-center justify-content-center min-vh-100 p-3">
      <div className="sp-card sp-card-accent p-4" style={{ width: "100%", maxWidth: 430 }}>
        <div className="text-center mb-4">
          <h1 className="accent fw-bold mb-1">StudentPulse AI</h1>
          <p className="text-muted-sp small mb-0">
            Skill Analysis &amp; Career Readiness Platform
          </p>
        </div>

        <form onSubmit={submit} className="d-flex flex-column gap-3">
          {isRegister && (
            <input
              className="form-control"
              name="name"
              placeholder="Full name"
              required
              minLength={2}
            />
          )}
          <input
            className="form-control"
            name="email"
            type="email"
            placeholder="Email address"
            required
          />
          <input
            className="form-control"
            name="password"
            type="password"
            placeholder="Password (min 8 characters)"
            required
            minLength={8}
          />
          {error && <div className="alert alert-danger py-2 mb-0 small">{error}</div>}
          <button className="btn-sp-primary py-2" disabled={loading}>
            {loading ? "Please wait..." : isRegister ? "Create Student Account" : "Sign In"}
          </button>
        </form>

        <div className="text-center mt-3">
          <button
            type="button"
            className="btn btn-link accent text-decoration-none small"
            onClick={() => {
              setIsRegister(!isRegister);
              setError("");
            }}
          >
            {isRegister ? "Already have an account? Sign in" : "New student? Register here"}
          </button>
        </div>
      </div>
    </div>
  );
}

function StudentDashboard({ onLogout }) {
  const [data, setData] = useState(null);
  const [tab, setTab] = useState("overview");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const load = () =>
    api
      .get("/api/me")
      .then((r) => {
        setData(r.data);
        setError("");
      })
      .catch((err) => setError(getMsg(err)));

  const send = (req, okMsg = "Saved.") =>
    req
      .then(() => {
        setNotice(okMsg);
        setError("");
        return load();
      })
      .catch((err) => setError(getMsg(err)));

  useEffect(() => {
    load();
  }, []);

  if (!data) {
    return (
      <div className="d-flex justify-content-center align-items-center min-vh-100">
        <p className={error ? "text-danger" : "text-muted-sp"}>
          {error || "Loading your dashboard..."}
        </p>
      </div>
    );
  }

  const comp = data.components || {
    overall_readiness: 0,
    skill_score: 0,
    project_score: 0,
    certification_score: 0,
    assessment_score: 0,
    interview_score: 0,
  };
  const counts = data.counts || {};
  const chartData = (data.skills || []).map((s) => ({
    name: s.name.length > 14 ? s.name.slice(0, 14) + "…" : s.name,
    Current: s.current ?? 0,
    Required: s.required,
  }));

    const navItems = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    { id: "skills", label: "Skills & Gaps", icon: Target },
    { id: "evidence", label: "Evidence", icon: FolderKanban },
    { id: "plan", label: "Action Plan", icon: CheckSquare },
    { id: "interviews", label: "Interview Prep", icon: MessageSquareCode },
    { id: "ai", label: "AI Assistant", icon: Bot },
    { id: "profile", label: "Profile", icon: UserIcon },
  ];


  return (
    <div className="sp-shell">
      <aside className="sp-sidebar">
        <div className="sp-brand">StudentPulse AI</div>
        {navItems.map((n) => {
          const Icon = n.icon;
          return (
            <button
              key={n.id}
              className={`sp-nav-btn ${tab === n.id ? "active" : ""}`}
              onClick={() => {
                setTab(n.id);
                setNotice("");
              }}
            >
              <Icon size={17} /> {n.label}
            </button>
          );
        })}
        <button className="sp-nav-btn mt-auto" onClick={onLogout}>
          <LogOut size={17} /> Log out
        </button>
      </aside>

      <main className="sp-main">
        <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
          <div>
            <h2 className="fw-bold mb-0">Welcome, {data.name}</h2>
            <p className="text-muted-sp small mb-0">
              Career Goal:{" "}
              <span className="accent fw-semibold">
                {data.career_goal || "Not selected yet"}
              </span>
            </p>
          </div>
          <select
            className="form-select"
            style={{ width: "auto", minWidth: 220 }}
            value={data.career_goal || ""}
            onChange={(e) =>
              send(
                api.put("/api/me/goal", { career_goal: e.target.value }),
                "Career goal updated."
              )
            }
          >
            <option value="" disabled>
              Select career goal
            </option>
            {(data.roles || []).map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
        </div>

        {error && <div className="alert alert-danger py-2">{error}</div>}
        {notice && <div className="alert alert-success py-2">{notice}</div>}

        {tab === "overview" && (
          <div className="d-flex flex-column gap-4">
            <div className="row g-3">
              <div className="col-6 col-lg-3">
                <div className="sp-card sp-card-accent h-100">
                  <div className="text-muted-sp small mb-1">Overall Readiness</div>
                  <div className="sp-kpi-value">{comp.overall_readiness}%</div>
                </div>
              </div>
              <div className="col-6 col-lg-3">
                <div className="sp-card h-100">
                  <div className="text-muted-sp small mb-1">Technical Skills</div>
                  <div className="sp-kpi-value">{comp.skill_score}%</div>
                </div>
              </div>
              <div className="col-6 col-lg-3">
                <div className="sp-card h-100">
                  <div className="text-muted-sp small mb-1">Projects</div>
                  <div className="sp-kpi-value">
                    {counts.projects_completed || 0}/{counts.projects_total || 0}
                  </div>
                </div>
              </div>
              <div className="col-6 col-lg-3">
                <div className="sp-card h-100">
                  <div className="text-muted-sp small mb-1">Certifications</div>
                  <div className="sp-kpi-value">{counts.certifications || 0}</div>
                </div>
              </div>
            </div>

            <div className="row g-3">
              <div className="col-lg-7">
                <div className="sp-card h-100">
                  <h5 className="accent mb-3">Skill Gap Comparison</h5>
                  {chartData.length === 0 ? (
                    <p className="text-muted-sp mb-0">
                      Select a career goal above to compare your skills against role requirements.
                    </p>
                  ) : (
                    <div style={{ width: "100%", height: 280 }}>
                      <ResponsiveContainer>
                        <BarChart data={chartData}>
                          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.08)" />
                          <XAxis dataKey="name" stroke="#98aab8" fontSize={12} />
                          <YAxis domain={[0, 100]} stroke="#98aab8" fontSize={12} />
                          <Tooltip
                            contentStyle={{
                              backgroundColor: "#0b1620",
                              border: "1px solid rgba(155,229,75,0.25)",
                              borderRadius: 10,
                            }}
                          />
                          <Legend />
                          <Bar dataKey="Current" fill="#9be54b" radius={[6, 6, 0, 0]} />
                          <Bar dataKey="Required" fill="#2c5364" radius={[6, 6, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  )}
                </div>
              </div>

              <div className="col-lg-5">
                <div className="sp-card h-100">
                  <h5 className="accent mb-3">Readiness Pillars</h5>
                  {[
                    ["Technical Skills (50%)", comp.skill_score, "#9be54b"],
                    ["Projects (20%)", comp.project_score, "#38bdf8"],
                    ["Certifications (10%)", comp.certification_score, "#a78bfa"],
                    ["Assessments (10%)", comp.assessment_score, "#fbbf24"],
                    ["Interview Prep (10%)", comp.interview_score, "#34d399"],
                  ].map(([label, val, color]) => (
                    <div key={label} className="mb-3">
                      <div className="d-flex justify-content-between small mb-1">
                        <span>{label}</span>
                        <span className="fw-semibold">{val}%</span>
                      </div>
                      <div className="sp-progress-track">
                        <div
                          className="sp-progress-fill"
                          style={{ width: `${Math.min(100, val)}%`, background: color }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            <div className="sp-card">
              <h5 className="accent mb-3">Top Improvement Priorities</h5>
              {(data.priorities || []).length === 0 ? (
                <p className="text-muted-sp mb-0">
                  {data.career_goal
                    ? "Great job—you meet or exceed all required skills for this role!"
                    : "Choose a career goal to calculate your top skill gaps."}
                </p>
              ) : (
                <div className="d-flex flex-wrap gap-2">
                  {data.priorities.map((p) => (
                    <div key={p.name} className="sp-item-card" style={{ minWidth: 200 }}>
                      <div className="fw-semibold">{p.name}</div>
                      <div className="small text-muted-sp">
                        Current: {p.current ?? 0} / Target: {p.required}
                      </div>
                      <span className={`sp-pill mt-1 ${p.status === "missing" ? "sp-badge-missing" : "sp-badge-weak"}`}>
                        Gap: {p.gap} pts ({p.status})
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {tab === "skills" && (
          <div className="d-flex flex-column gap-4">
            <div className="sp-card">
              <h5 className="accent mb-3">Add or Update Skill</h5>
              <form
                className="row g-2"
                onSubmit={(e) => {
                  const f = formData(e);
                  send(
                    api.put("/api/me/skills", {
                      name: f.name.trim(),
                      score: Number(f.score),
                    }),
                    "Skill updated."
                  );
                  e.target.reset();
                }}
              >
                <div className="col-md-6">
                  <input
                    className="form-control"
                    name="name"
                    list="skill-suggestions"
                    placeholder="Skill name (e.g. React, Python, SQL)"
                    required
                  />
                  <datalist id="skill-suggestions">
                    {(data.skills || []).map((s) => (
                      <option key={s.name} value={s.name} />
                    ))}
                  </datalist>
                </div>
                <div className="col-md-4">
                  <input
                    className="form-control"
                    name="score"
                    type="number"
                    min="0"
                    max="100"
                    placeholder="Self-assessed score (0-100)"
                    required
                  />
                </div>
                <div className="col-md-2 d-grid">
                  <button className="btn-sp-primary">Save</button>
                </div>
              </form>

              <div className="d-flex flex-wrap gap-2 mt-3">
                {Object.entries(data.my_skills || {}).length === 0 ? (
                  <p className="text-muted-sp small mb-0">No skills added yet.</p>
                ) : (
                  Object.entries(data.my_skills).map(([name, score]) => (
                    <button
                      key={name}
                      className="sp-pill bg-transparent"
                      onClick={() =>
                        send(
                          api.delete(`/api/me/skills/${encodeURIComponent(name)}`),
                          `Removed ${name}.`
                        )
                      }
                      title="Click to remove"
                    >
                      {name}: {score} <X size={13} />
                    </button>
                  ))
                )}
              </div>
            </div>

            <div className="sp-card">
              <h5 className="accent mb-3">Role Skill-Gap Breakdown</h5>
              {(data.skills || []).length === 0 ? (
                <p className="text-muted-sp mb-0">Select a career goal to view gaps.</p>
              ) : (
                <div className="table-responsive">
                  <table className="table-sp">
                    <thead>
                      <tr>
                        <th>Skill</th>
                        <th>Current</th>
                        <th>Required</th>
                        <th>Gap</th>
                        <th>Status</th>
                        <th>Evidence</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.skills.map((s) => (
                        <tr key={s.name}>
                          <td className="fw-semibold">{s.name}</td>
                          <td>{s.current ?? 0}</td>
                          <td>{s.required}</td>
                          <td>{s.gap}</td>
                          <td>
                            <span
                              className={`sp-pill ${
                                s.status === "strong"
                                  ? "sp-badge-strong"
                                  : s.status === "missing"
                                  ? "sp-badge-missing"
                                  : "sp-badge-weak"
                              }`}
                            >
                              {s.status}
                            </span>
                          </td>
                          <td className="small text-muted-sp">
                            {s.project_backed ? "Project ✓ " : ""}
                            {s.cert_backed ? "Cert ✓" : ""}
                            {!s.project_backed && !s.cert_backed ? "—" : ""}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        )}

        {tab === "evidence" && <Evidence api={api} onChange={load} />}
        {tab === "plan" && <ActionPlanTab api={api} onChange={load} />}
        {tab === "profile" && <ProfileTab api={api} />}
        {tab === "interviews" && (
          <InterviewTab
            api={api}
            roles={data.roles}
            defaultRole={data.career_goal}
            onChange={load}
          />
        )}
        {tab === "ai" && <AIAssistantTab api={api} />}

      </main>
    </div>
  );
}

function ActionPlanTab({ api, onChange }) {
  const [tasks, setTasks] = useState([]);
  const [error, setError] = useState("");

  const load = () =>
    api
      .get("/api/me/action-plan")
      .then((r) => setTasks(r.data))
      .catch((e) => setError(getMsg(e)));

  useEffect(() => {
    load();
  }, []);

  const addTask = (e) => {
    const raw = formData(e);
    api
      .post("/api/me/action-plan", {
        ...raw,
        week_number: Number(raw.week_number),
        source: "manual",
      })
      .then(() => {
        e.target.reset();
        load();
        onChange?.();
      })
      .catch((err) => setError(getMsg(err)));
  };

  const setStatus = (id, status) => {
    api
      .patch(`/api/me/action-plan/${id}/status`, { status })
      .then(() => {
        load();
        onChange?.();
      })
      .catch((err) => setError(getMsg(err)));
  };

  const remove = (id) => {
    api
      .delete(`/api/me/action-plan/${id}`)
      .then(() => {
        load();
        onChange?.();
      })
      .catch((err) => setError(getMsg(err)));
  };

  return (
    <div className="sp-card">
      <h4 className="accent mb-3">Personalized Action Plan</h4>
        <div className="mb-3">
        <button
          className="btn-sp-primary d-inline-flex align-items-center gap-2"
          onClick={() =>
            api
              .post("/api/me/ai/generate-action-plan", { weeks: 4 })
              .then(() => {
                load();
                onChange?.();
              })
              .catch((err) => setError(getMsg(err)))
          }
        >
          <Sparkles size={15} /> Generate 4-Week AI Plan from My Skill Gaps
        </button>
      </div>
      {error && <div className="alert alert-danger py-2">{error}</div>}
      <form onSubmit={addTask} className="row g-2 mb-4">
        <div className="col-md-5">
          <input name="title" className="form-control" placeholder="Task title (e.g. Build REST API with FastAPI)" required />
        </div>
        <div className="col-md-3">
          <input name="skill_name" className="form-control" placeholder="Target skill" required />
        </div>
        <div className="col-md-2">
          <select name="priority" className="form-select" defaultValue="high">
            <option value="high">high</option>
            <option value="medium">medium</option>
            <option value="low">low</option>
          </select>
        </div>
        <div className="col-md-2">
          <input name="week_number" type="number" min="1" max="24" defaultValue="1" className="form-control" placeholder="Week" required />
        </div>
        <div className="col-12">
          <button className="btn-sp-primary">Add Task</button>
        </div>
      </form>

      {tasks.length === 0 ? (
        <p className="text-muted-sp mb-0">
          No action plan tasks yet. Add tasks manually now—AI-generated plans arrive in the next step!
        </p>
      ) : (
        <div className="d-flex flex-column gap-2">
          {tasks.map((t) => (
            <div key={t.id} className="sp-item-card d-flex flex-wrap justify-content-between align-items-center gap-2">
              <div>
                <div className="fw-semibold">
                  Week {t.week_number}: {t.title}
                </div>
                <div className="small text-muted-sp">
                  Skill: {t.skill_name} • Priority: {t.priority}
                </div>
              </div>
              <div className="d-flex align-items-center gap-2">
                <select
                  className="form-select form-select-sm"
                  style={{ width: 140 }}
                  value={t.status}
                  onChange={(e) => setStatus(t.id, e.target.value)}
                >
                  <option value="pending">pending</option>
                  <option value="in progress">in progress</option>
                  <option value="completed">completed</option>
                </select>
                <button className="btn btn-sm btn-outline-danger" onClick={() => remove(t.id)}>
                  <Trash2 size={13} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function ProfileTab({ api }) {
  const [profile, setProfile] = useState(null);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get("/api/me/profile")
      .then((r) => setProfile(r.data))
      .catch((e) => setError(getMsg(e)));
  }, []);

  if (!profile) return <p className="text-muted-sp">{error || "Loading profile..."}</p>;

  const save = (e) => {
    const body = formData(e);
    api
      .put("/api/me/profile", body)
      .then((r) => {
        setProfile(r.data);
        setNotice("Profile saved.");
        setError("");
      })
      .catch((err) => setError(getMsg(err)));
  };

  return (
    <div className="sp-card">
      <h4 className="accent mb-3">Student Profile</h4>
      {error && <div className="alert alert-danger py-2">{error}</div>}
      {notice && <div className="alert alert-success py-2">{notice}</div>}
      <form onSubmit={save} className="row g-3">
        <div className="col-md-6">
          <label className="form-label small text-muted-sp">College Name</label>
          <input name="college_name" className="form-control" defaultValue={profile.college_name} />
        </div>
        <div className="col-md-6">
          <label className="form-label small text-muted-sp">Course / Program</label>
          <input name="course" className="form-control" defaultValue={profile.course} />
        </div>
        <div className="col-md-4">
          <label className="form-label small text-muted-sp">Semester</label>
          <input name="semester" className="form-control" defaultValue={profile.semester} />
        </div>
        <div className="col-md-4">
          <label className="form-label small text-muted-sp">Academic Year</label>
          <input name="academic_year" className="form-control" defaultValue={profile.academic_year} />
        </div>
        <div className="col-md-4">
          <label className="form-label small text-muted-sp">Preferred Job Role</label>
          <input name="preferred_job_role" className="form-control" defaultValue={profile.preferred_job_role} />
        </div>
        <div className="col-12">
          <label className="form-label small text-muted-sp">Technical Interests</label>
          <input name="technical_interests" className="form-control" defaultValue={profile.technical_interests} />
        </div>
        <div className="col-12">
          <label className="form-label small text-muted-sp">Resume Summary</label>
          <textarea name="resume_summary" rows="4" className="form-control" defaultValue={profile.resume_summary} />
        </div>
        <div className="col-12">
          <button className="btn-sp-primary">Save Profile</button>
        </div>
      </form>
    </div>
  );
}

function FacultyDashboard({ onLogout }) {
  const [overview, setOverview] = useState(null);
  const [rows, setRows] = useState([]);
  const [search, setSearch] = useState("");
  const [minScore, setMinScore] = useState(0);
  const [maxScore, setMaxScore] = useState(100);
  const [selected, setSelected] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get("/api/faculty/overview")
      .then((r) => setOverview(r.data))
      .catch((err) => setError(getMsg(err)));
  }, []);

  useEffect(() => {
    api
      .get("/api/students", {
        params: { search, min_readiness: minScore, max_readiness: maxScore },
      })
      .then((r) => setRows(r.data))
      .catch((err) => setError(getMsg(err)));
  }, [search, minScore, maxScore]);

  return (
    <div className="sp-shell">
      <aside className="sp-sidebar">
        <div className="sp-brand">StudentPulse AI</div>
        <div className="sp-nav-btn active">
          <Users size={17} /> Faculty / Placement
        </div>
        <button className="sp-nav-btn mt-auto" onClick={onLogout}>
          <LogOut size={17} /> Log out
        </button>
      </aside>

      <main className="sp-main">
        <div className="mb-4">
          <h2 className="fw-bold mb-0">Faculty &amp; Placement Dashboard</h2>
          <p className="text-muted-sp small mb-0">
            Cohort readiness overview, skill-gap distribution, and student progress monitoring
          </p>
        </div>

        {error && <div className="alert alert-danger py-2">{error}</div>}

        {overview && (
          <>
            <div className="row g-3 mb-4">
              <div className="col-6 col-lg-3">
                <div className="sp-card sp-card-accent h-100">
                  <div className="text-muted-sp small mb-1 d-flex align-items-center gap-1">
                    <Users size={14} /> Registered Students
                  </div>
                  <div className="sp-kpi-value">{overview.total_students}</div>
                </div>
              </div>
              <div className="col-6 col-lg-3">
                <div className="sp-card h-100">
                  <div className="text-muted-sp small mb-1 d-flex align-items-center gap-1">
                    <TrendingUp size={14} /> Average Readiness
                  </div>
                  <div className="sp-kpi-value">{overview.avg_readiness}%</div>
                </div>
              </div>
              <div className="col-6 col-lg-3">
                <div className="sp-card h-100">
                  <div className="text-muted-sp small mb-1 d-flex align-items-center gap-1">
                    <AlertTriangle size={14} /> Needs Improvement
                  </div>
                  <div className="sp-kpi-value text-warning">
                    {overview.needs_improvement_count}
                  </div>
                </div>
              </div>
              <div className="col-6 col-lg-3">
                <div className="sp-card h-100">
                  <div className="text-muted-sp small mb-1 d-flex align-items-center gap-1">
                    <Award size={14} /> Projects / Certs
                  </div>
                  <div className="sp-kpi-value">
                    {overview.total_projects} / {overview.total_certifications}
                  </div>
                </div>
              </div>
            </div>

            <div className="row g-3 mb-4">
              <div className="col-lg-7">
                <div className="sp-card h-100">
                  <h5 className="accent mb-3">Top Skill Gaps Across Cohort</h5>
                  {(overview.top_skill_gaps || []).length === 0 ? (
                    <p className="text-muted-sp mb-0">No skill-gap data yet.</p>
                  ) : (
                    <div style={{ width: "100%", height: 260 }}>
                      <ResponsiveContainer>
                        <BarChart data={overview.top_skill_gaps}>
                          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.08)" />
                          <XAxis dataKey="skill" stroke="#98aab8" fontSize={11} />
                          <YAxis allowDecimals={false} stroke="#98aab8" fontSize={12} />
                          <Tooltip
                            contentStyle={{
                              backgroundColor: "#0b1620",
                              border: "1px solid rgba(155,229,75,0.25)",
                              borderRadius: 10,
                            }}
                          />
                          <Bar
                            dataKey="students_missing_or_weak"
                            name="Students needing help"
                            fill="#fbbf24"
                            radius={[6, 6, 0, 0]}
                          />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  )}
                </div>
              </div>

              <div className="col-lg-5">
                <div className="sp-card h-100">
                  <h5 className="accent mb-3">Students Requiring Improvement (&lt;60%)</h5>
                  {(overview.students_requiring_improvement || []).length === 0 ? (
                    <p className="text-muted-sp mb-0">All students are at or above 60% readiness.</p>
                  ) : (
                    <div className="d-flex flex-column gap-2">
                      {overview.students_requiring_improvement.map((s) => (
                        <div key={s.id} className="sp-item-card d-flex justify-content-between align-items-center">
                          <div>
                            <div className="fw-semibold">{s.name}</div>
                            <div className="small text-muted-sp">
                              {s.career_goal || "No goal"} • Top gap: {s.top_gap || "—"}
                            </div>
                          </div>
                          <span className="sp-pill sp-badge-missing">{s.overall_readiness}%</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          </>
        )}

        <div className="sp-card">
          <div className="row g-2 align-items-center mb-3">
            <div className="col-md-6">
              <div className="position-relative">
                <Search size={16} className="position-absolute text-muted-sp" style={{ top: 12, left: 12 }} />
                <input
                  className="form-control ps-5"
                  placeholder="Search by student name, goal, or skill..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
              </div>
            </div>
            <div className="col-6 col-md-3">
              <input
                type="number"
                min="0"
                max="100"
                className="form-control"
                value={minScore}
                onChange={(e) => setMinScore(Number(e.target.value))}
                placeholder="Min readiness"
              />
            </div>
            <div className="col-6 col-md-3">
              <input
                type="number"
                min="0"
                max="100"
                className="form-control"
                value={maxScore}
                onChange={(e) => setMaxScore(Number(e.target.value))}
                placeholder="Max readiness"
              />
            </div>
          </div>

          <div className="table-responsive">
            <table className="table-sp">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Career Goal</th>
                  <th>Overall Readiness</th>
                  <th>Skill Score</th>
                  <th>Projects / Certs</th>
                  <th>Top Gap</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {rows.length === 0 ? (
                  <tr>
                    <td colSpan="7" className="text-muted-sp text-center py-4">
                      No matching students found.
                    </td>
                  </tr>
                ) : (
                  rows.map((r) => (
                    <tr key={r.id}>
                      <td className="fw-semibold">{r.name}</td>
                      <td>{r.career_goal || "—"}</td>
                      <td className="accent fw-bold">{r.components.overall_readiness}%</td>
                      <td>{r.components.skill_score}%</td>
                      <td>
                        {r.counts.projects_total} / {r.counts.certifications}
                      </td>
                      <td>{r.priorities[0]?.name || "—"}</td>
                      <td className="text-end">
                        <button
                          className="btn-sp-outline btn-sm"
                          onClick={() => setSelected(r)}
                        >
                          Details
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        {selected && (
          <div className="sp-card sp-card-accent mt-4">
            <div className="d-flex justify-content-between align-items-center mb-3">
              <div>
                <h5 className="accent mb-0">{selected.name} — Performance Details</h5>
                <span className="small text-muted-sp">
                  {selected.email} • Goal: {selected.career_goal || "Not selected"}
                </span>
              </div>
              <button className="btn-sp-outline btn-sm" onClick={() => setSelected(null)}>
                <X size={15} /> Close
              </button>
            </div>
            <div className="row g-2">
              {selected.skills.map((s) => (
                <div key={s.name} className="col-md-4">
                  <div className="sp-item-card">
                    <div className="fw-semibold">{s.name}</div>
                    <div className="small text-muted-sp">
                      {s.current ?? 0} / {s.required} ({s.status})
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default function App() {
  const [session, setSession] = useState(() =>
    JSON.parse(localStorage.getItem("session") || "null")
  );

  const login = (s) => {
    localStorage.setItem("session", JSON.stringify(s));
    setSession(s);
  };

  const logout = () => {
    localStorage.removeItem("session");
    setSession(null);
  };

  if (!session) return <Auth onLogin={login} />;
  return session.role === "faculty" ? (
    <FacultyDashboard onLogout={logout} />
  ) : (
    <StudentDashboard onLogout={logout} />
  );
}
