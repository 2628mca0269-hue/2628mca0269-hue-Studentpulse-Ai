import { useEffect, useState } from "react";
import { Award, ClipboardCheck, ExternalLink, FolderKanban, Pencil, Trash2 } from "lucide-react";

const getErrorMsg = (err) => {
  const detail = err?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg;
  return "Request failed. Check your input and ensure the backend is running.";
};

export default function Evidence({ api, onChange }) {
  const [tab, setTab] = useState("projects");

  return (
    <div className="d-flex flex-column gap-3">
      <div className="d-flex flex-wrap gap-2">
        <button
          className={`btn-sp-outline d-inline-flex align-items-center gap-2 ${tab === "projects" ? "border-success text-success" : ""}`}
          onClick={() => setTab("projects")}
        >
          <FolderKanban size={16} /> Projects
        </button>
        <button
          className={`btn-sp-outline d-inline-flex align-items-center gap-2 ${tab === "certifications" ? "border-success text-success" : ""}`}
          onClick={() => setTab("certifications")}
        >
          <Award size={16} /> Certifications
        </button>
        <button
          className={`btn-sp-outline d-inline-flex align-items-center gap-2 ${tab === "assessments" ? "border-success text-success" : ""}`}
          onClick={() => setTab("assessments")}
        >
          <ClipboardCheck size={16} /> Assessments
        </button>
      </div>

      {tab === "projects" && <ProjectsSection api={api} onChange={onChange} />}
      {tab === "certifications" && <CertificationsSection api={api} onChange={onChange} />}
      {tab === "assessments" && <AssessmentsSection api={api} onChange={onChange} />}
    </div>
  );
}

function ProjectsSection({ api, onChange }) {
  const [items, setItems] = useState([]);
  const [editing, setEditing] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const load = () =>
    api
      .get("/api/me/projects")
      .then((r) => setItems(r.data))
      .catch((e) => setError(getErrorMsg(e)));

  useEffect(() => {
    load();
  }, []);

  const save = (e) => {
    e.preventDefault();
    const form = e.target;
    const raw = Object.fromEntries(new FormData(form));
    const body = {
      ...raw,
      link: raw.link?.trim() || null,
      skills: raw.skills
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean),
    };
    const req = editing
      ? api.put(`/api/me/projects/${editing.id}`, body)
      : api.post("/api/me/projects", body);
    req
      .then(() => {
        setError("");
        setNotice(editing ? "Project updated." : "Project added.");
        setEditing(null);
        form.reset();
        load();
        onChange?.();
      })
      .catch((err) => setError(getErrorMsg(err)));
  };

  const remove = (id) => {
    api
      .delete(`/api/me/projects/${id}`)
      .then(() => {
        setNotice("Project deleted.");
        load();
        onChange?.();
      })
      .catch((err) => setError(getErrorMsg(err)));
  };

  return (
    <div className="sp-card">
      <h4 className="accent mb-3 d-flex align-items-center gap-2">
        <FolderKanban size={20} /> Projects
      </h4>
      {error && <div className="alert alert-danger py-2">{error}</div>}
      {notice && <div className="alert alert-success py-2">{notice}</div>}

      <form key={editing?.id ?? "new-proj"} onSubmit={save} className="row g-2 mb-4">
        <div className="col-md-6">
          <input name="title" className="form-control" placeholder="Project title" required defaultValue={editing?.title ?? ""} />
        </div>
        <div className="col-md-3">
          <input name="category" className="form-control" placeholder="Category (e.g. Web App)" required defaultValue={editing?.category ?? ""} />
        </div>
        <div className="col-md-3">
          <select name="status" className="form-select" defaultValue={editing?.status ?? "planned"}>
            <option value="planned">planned</option>
            <option value="in progress">in progress</option>
            <option value="completed">completed</option>
          </select>
        </div>
        <div className="col-12">
          <textarea name="description" rows="2" className="form-control" placeholder="Short description of what you built" required defaultValue={editing?.description ?? ""} />
        </div>
        <div className="col-md-4">
          <input name="tech_stack" className="form-control" placeholder="Tech stack (e.g. React, FastAPI)" required defaultValue={editing?.tech_stack ?? ""} />
        </div>
        <div className="col-md-4">
          <input name="link" type="url" className="form-control" placeholder="Project / GitHub URL (optional)" defaultValue={editing?.link ?? ""} />
        </div>
        <div className="col-md-4">
          <input name="skills" className="form-control" placeholder="Skills (comma separated)" required defaultValue={editing?.skills?.join(", ") ?? ""} />
        </div>
        <div className="col-12 d-flex gap-2">
          <button className="btn-sp-primary">{editing ? "Update Project" : "Add Project"}</button>
          {editing && (
            <button type="button" className="btn-sp-outline" onClick={() => setEditing(null)}>
              Cancel
            </button>
          )}
        </div>
      </form>

      {items.length === 0 ? (
        <p className="text-muted-sp mb-0">No projects added yet. Add one to boost your practical readiness score.</p>
      ) : (
        <div className="d-flex flex-column gap-2">
          {items.map((item) => (
            <div key={item.id} className="sp-item-card d-flex flex-wrap justify-content-between align-items-start gap-2">
              <div style={{ maxWidth: "75%" }}>
                <div className="d-flex flex-wrap align-items-center gap-2 mb-1">
                  <strong>{item.title}</strong>
                  <span className={`sp-pill ${item.status === "completed" ? "sp-badge-strong" : "sp-badge-weak"}`}>
                    {item.status}
                  </span>
                  <span className="text-muted-sp small">{item.category}</span>
                </div>
                <p className="text-muted-sp small mb-2">{item.description}</p>
                <div className="d-flex flex-wrap gap-1 mb-1">
                  {(item.skills || []).map((s) => (
                    <span key={s} className="sp-pill">{s}</span>
                  ))}
                </div>
                {item.link && (
                  <a href={item.link} target="_blank" rel="noopener noreferrer" className="accent small d-inline-flex align-items-center gap-1 mt-1 text-decoration-none">
                    <ExternalLink size={14} /> View Project
                  </a>
                )}
              </div>
              <div className="d-flex gap-2">
                <button className="btn-sp-outline btn-sm" onClick={() => setEditing(item)} title="Edit">
                  <Pencil size={14} />
                </button>
                <button className="btn btn-sm btn-outline-danger" onClick={() => remove(item.id)} title="Delete">
                  <Trash2 size={14} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function CertificationsSection({ api, onChange }) {
  const [items, setItems] = useState([]);
  const [editing, setEditing] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const load = () =>
    api
      .get("/api/me/certifications")
      .then((r) => setItems(r.data))
      .catch((e) => setError(getErrorMsg(e)));

  useEffect(() => {
    load();
  }, []);

  const save = (e) => {
    e.preventDefault();
    const form = e.target;
    const raw = Object.fromEntries(new FormData(form));
    const body = {
      ...raw,
      url: raw.url?.trim() || null,
      skills: raw.skills
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean),
    };
    const req = editing
      ? api.put(`/api/me/certifications/${editing.id}`, body)
      : api.post("/api/me/certifications", body);
    req
      .then(() => {
        setError("");
        setNotice(editing ? "Certification updated." : "Certification added.");
        setEditing(null);
        form.reset();
        load();
        onChange?.();
      })
      .catch((err) => setError(getErrorMsg(err)));
  };

  const remove = (id) => {
    api
      .delete(`/api/me/certifications/${id}`)
      .then(() => {
        setNotice("Certification deleted.");
        load();
        onChange?.();
      })
      .catch((err) => setError(getErrorMsg(err)));
  };

  return (
    <div className="sp-card">
      <h4 className="accent mb-3 d-flex align-items-center gap-2">
        <Award size={20} /> Certifications
      </h4>
      {error && <div className="alert alert-danger py-2">{error}</div>}
      {notice && <div className="alert alert-success py-2">{notice}</div>}

      <form key={editing?.id ?? "new-cert"} onSubmit={save} className="row g-2 mb-4">
        <div className="col-md-6">
          <input name="name" className="form-control" placeholder="Certification name" required defaultValue={editing?.name ?? ""} />
        </div>
        <div className="col-md-3">
          <input name="issuer" className="form-control" placeholder="Issuer (e.g. Coursera)" required defaultValue={editing?.issuer ?? ""} />
        </div>
        <div className="col-md-3">
          <input name="completed_on" type="date" className="form-control" required defaultValue={editing?.completed_on ?? ""} />
        </div>
        <div className="col-md-6">
          <input name="url" type="url" className="form-control" placeholder="Certificate URL (optional)" defaultValue={editing?.url ?? ""} />
        </div>
        <div className="col-md-6">
          <input name="skills" className="form-control" placeholder="Related skills (comma separated)" required defaultValue={editing?.skills?.join(", ") ?? ""} />
        </div>
        <div className="col-12 d-flex gap-2">
          <button className="btn-sp-primary">{editing ? "Update Certificate" : "Add Certificate"}</button>
          {editing && (
            <button type="button" className="btn-sp-outline" onClick={() => setEditing(null)}>
              Cancel
            </button>
          )}
        </div>
      </form>

      {items.length === 0 ? (
        <p className="text-muted-sp mb-0">No certifications added yet.</p>
      ) : (
        <div className="d-flex flex-column gap-2">
          {items.map((item) => (
            <div key={item.id} className="sp-item-card d-flex flex-wrap justify-content-between align-items-start gap-2">
              <div>
                <div className="d-flex flex-wrap align-items-center gap-2 mb-1">
                  <strong>{item.name}</strong>
                  <span className="text-muted-sp small">by {item.issuer}</span>
                  <span className="text-muted-sp small">• {item.completed_on}</span>
                </div>
                <div className="d-flex flex-wrap gap-1 mb-1">
                  {(item.skills || []).map((s) => (
                    <span key={s} className="sp-pill">{s}</span>
                  ))}
                </div>
                {item.url ? (
                  <a href={item.url} target="_blank" rel="noopener noreferrer" className="accent small d-inline-flex align-items-center gap-1 mt-1 text-decoration-none">
                    <ExternalLink size={14} /> View Certificate
                  </a>
                ) : (
                  <span className="text-muted-sp small">No certificate link added</span>
                )}
              </div>
              <div className="d-flex gap-2">
                <button className="btn-sp-outline btn-sm" onClick={() => setEditing(item)} title="Edit">
                  <Pencil size={14} />
                </button>
                <button className="btn btn-sm btn-outline-danger" onClick={() => remove(item.id)} title="Delete">
                  <Trash2 size={14} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function AssessmentsSection({ api, onChange }) {
  const [items, setItems] = useState([]);
  const [editing, setEditing] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const load = () =>
    api
      .get("/api/me/assessments")
      .then((r) => setItems(r.data))
      .catch((e) => setError(getErrorMsg(e)));

  useEffect(() => {
    load();
  }, []);

  const save = (e) => {
    e.preventDefault();
    const form = e.target;
    const raw = Object.fromEntries(new FormData(form));
    const body = {
      ...raw,
      marks_obtained: Number(raw.marks_obtained),
      max_marks: Number(raw.max_marks),
      related_skill: raw.related_skill?.trim() || null,
    };
    const req = editing
      ? api.put(`/api/me/assessments/${editing.id}`, body)
      : api.post("/api/me/assessments", body);
    req
      .then(() => {
        setError("");
        setNotice(editing ? "Assessment updated." : "Assessment added.");
        setEditing(null);
        form.reset();
        load();
        onChange?.();
      })
      .catch((err) => setError(getErrorMsg(err)));
  };

  const remove = (id) => {
    api
      .delete(`/api/me/assessments/${id}`)
      .then(() => {
        setNotice("Assessment deleted.");
        load();
        onChange?.();
      })
      .catch((err) => setError(getErrorMsg(err)));
  };

  return (
    <div className="sp-card">
      <h4 className="accent mb-3 d-flex align-items-center gap-2">
        <ClipboardCheck size={20} /> Assessments & Subject Marks
      </h4>
      {error && <div className="alert alert-danger py-2">{error}</div>}
      {notice && <div className="alert alert-success py-2">{notice}</div>}

      <form key={editing?.id ?? "new-assess"} onSubmit={save} className="row g-2 mb-4">
        <div className="col-md-4">
          <input name="title" className="form-control" placeholder="Title (e.g. Midterm Exam)" required defaultValue={editing?.title ?? ""} />
        </div>
        <div className="col-md-4">
          <input name="subject" className="form-control" placeholder="Subject (e.g. DBMS)" required defaultValue={editing?.subject ?? ""} />
        </div>
        <div className="col-md-4">
          <select name="category" className="form-select" defaultValue={editing?.category ?? "exam"}>
            <option value="exam">exam</option>
            <option value="quiz">quiz</option>
            <option value="assignment">assignment</option>
            <option value="lab">lab</option>
            <option value="coding test">coding test</option>
            <option value="other">other</option>
          </select>
        </div>
        <div className="col-md-3">
          <input name="marks_obtained" type="number" step="0.5" min="0" className="form-control" placeholder="Marks obtained" required defaultValue={editing?.marks_obtained ?? ""} />
        </div>
        <div className="col-md-3">
          <input name="max_marks" type="number" step="0.5" min="1" className="form-control" placeholder="Max marks" required defaultValue={editing?.max_marks ?? 100} />
        </div>
        <div className="col-md-3">
          <input name="assessed_on" type="date" className="form-control" required defaultValue={editing?.assessed_on ?? ""} />
        </div>
        <div className="col-md-3">
          <input name="related_skill" className="form-control" placeholder="Related skill (optional)" defaultValue={editing?.related_skill ?? ""} />
        </div>
        <div className="col-12 d-flex gap-2">
          <button className="btn-sp-primary">{editing ? "Update Assessment" : "Add Assessment"}</button>
          {editing && (
            <button type="button" className="btn-sp-outline" onClick={() => setEditing(null)}>
              Cancel
            </button>
          )}
        </div>
      </form>

      {items.length === 0 ? (
        <p className="text-muted-sp mb-0">No assessments recorded yet.</p>
      ) : (
        <div className="table-responsive">
          <table className="table-sp">
            <thead>
              <tr>
                <th>Title</th>
                <th>Subject</th>
                <th>Type</th>
                <th>Score</th>
                <th>Skill</th>
                <th>Date</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {items.map((a) => (
                <tr key={a.id}>
                  <td>{a.title}</td>
                  <td>{a.subject}</td>
                  <td><span className="sp-pill">{a.category}</span></td>
                  <td className="accent fw-semibold">{a.marks_obtained}/{a.max_marks} ({a.percentage}%)</td>
                  <td className="text-muted-sp">{a.related_skill || "-"}</td>
                  <td className="text-muted-sp">{a.assessed_on}</td>
                  <td className="text-end">
                    <div className="d-inline-flex gap-1">
                      <button className="btn-sp-outline btn-sm" onClick={() => setEditing(a)}><Pencil size={13} /></button>
                      <button className="btn btn-sm btn-outline-danger" onClick={() => remove(a.id)}><Trash2 size={13} /></button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
