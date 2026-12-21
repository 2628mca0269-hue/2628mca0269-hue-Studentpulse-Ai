import { useEffect, useState } from "react";
import { Bot, Compass, MessageSquareCode, Send, Sparkles } from "lucide-react";

const getMsg = (err) => {
  const detail = err?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg;
  return "AI request failed. Check your GEMINI_API_KEY and backend logs.";
};

export function AIAssistantTab({ api }) {
  const [explanation, setExplanation] = useState("");
  const [recommendations, setRecommendations] = useState("");
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState("");
  const [error, setError] = useState("");

  const runAction = (kind, path, setter, key) => {
    setLoading(kind);
    setError("");
    api
      .post(path)
      .then((r) => setter(r.data[key]))
      .catch((err) => setError(getMsg(err)))
      .finally(() => setLoading(""));
  };

  const askAssistant = (e) => {
    e.preventDefault();
    const q = question.trim();
    if (!q) return;
    setLoading("chat");
    setError("");
    setMessages((prev) => [...prev, { role: "user", text: q }]);
    setQuestion("");
    api
      .post("/api/me/ai/assistant", { question: q })
      .then((r) => {
        setMessages((prev) => [...prev, { role: "ai", text: r.data.reply }]);
      })
      .catch((err) => setError(getMsg(err)))
      .finally(() => setLoading(""));
  };

  return (
    <div className="d-flex flex-column gap-4">
      {error && <div className="alert alert-danger py-2 mb-0">{error}</div>}

      <div className="row g-3">
        <div className="col-lg-6">
          <div className="sp-card h-100">
            <div className="d-flex justify-content-between align-items-center mb-3">
              <h5 className="accent mb-0 d-flex align-items-center gap-2">
                <Sparkles size={18} /> Skill-Gap Explanation
              </h5>
              <button
                className="btn-sp-primary btn-sm"
                disabled={loading === "explain"}
                onClick={() =>
                  runAction("explain", "/api/me/ai/explain-gaps", setExplanation, "explanation")
                }
              >
                {loading === "explain" ? "Analyzing..." : "Explain My Gaps"}
              </button>
            </div>
            {explanation ? (
              <div className="small" style={{ whiteSpace: "pre-wrap", lineHeight: 1.6 }}>
                {explanation}
              </div>
            ) : (
              <p className="text-muted-sp small mb-0">
                Get a Gemini-powered breakdown of your Python-calculated skill gaps and what to learn first.
              </p>
            )}
          </div>
        </div>

        <div className="col-lg-6">
          <div className="sp-card h-100">
            <div className="d-flex justify-content-between align-items-center mb-3">
              <h5 className="accent mb-0 d-flex align-items-center gap-2">
                <Compass size={18} /> Career Recommendations
              </h5>
              <button
                className="btn-sp-primary btn-sm"
                disabled={loading === "careers"}
                onClick={() =>
                  runAction(
                    "careers",
                    "/api/me/ai/career-recommendations",
                    setRecommendations,
                    "recommendations"
                  )
                }
              >
                {loading === "careers" ? "Generating..." : "Suggest Roles"}
              </button>
            </div>
            {recommendations ? (
              <div className="small" style={{ whiteSpace: "pre-wrap", lineHeight: 1.6 }}>
                {recommendations}
              </div>
            ) : (
              <p className="text-muted-sp small mb-0">
                Receive tailored career suggestions based on your skills, projects, certifications, and goal.
              </p>
            )}
          </div>
        </div>
      </div>

      <div className="sp-card">
        <h5 className="accent mb-3 d-flex align-items-center gap-2">
          <Bot size={18} /> AI Career Assistant
        </h5>

        <div className="d-flex flex-column gap-2 mb-3" style={{ maxHeight: 340, overflowY: "auto" }}>
          {messages.length === 0 ? (
            <p className="text-muted-sp small mb-0">
              Ask about roadmaps, project ideas, interview prep, or how to close your biggest skill gap.
            </p>
          ) : (
            messages.map((m, idx) => (
              <div
                key={idx}
                className="sp-item-card"
                style={{
                  borderColor: m.role === "ai" ? "rgba(155,229,75,0.28)" : "rgba(255,255,255,0.1)",
                  whiteSpace: "pre-wrap",
                }}
              >
                <div className="small fw-semibold accent mb-1">
                  {m.role === "ai" ? "StudentPulse AI" : "You"}
                </div>
                <div className="small" style={{ lineHeight: 1.55 }}>
                  {m.text}
                </div>
              </div>
            ))
          )}
        </div>

        <form onSubmit={askAssistant} className="d-flex gap-2">
          <input
            className="form-control"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="e.g. Which project should I build next to improve React & API Integration?"
            required
          />
          <button
            className="btn-sp-primary d-inline-flex align-items-center gap-1"
            disabled={loading === "chat"}
          >
            <Send size={15} /> {loading === "chat" ? "Thinking..." : "Ask"}
          </button>
        </form>
      </div>
    </div>
  );
}

export function InterviewTab({ api, roles, defaultRole, onChange }) {
  const [sessions, setSessions] = useState([]);
  const [role, setRole] = useState(defaultRole || (roles?.[0] ?? ""));
  const [difficulty, setDifficulty] = useState("intermediate");
  const [qtype, setQtype] = useState("technical");
  const [answers, setAnswers] = useState({});
  const [loading, setLoading] = useState("");
  const [error, setError] = useState("");

  const load = () =>
    api
      .get("/api/me/ai/interviews")
      .then((r) => setSessions(r.data))
      .catch((err) => setError(getMsg(err)));

  useEffect(() => {
    load();
  }, []);

  const generate = (e) => {
    e.preventDefault();
    setLoading("gen");
    setError("");
    api
      .post("/api/me/ai/interviews/generate", {
        target_role: role || defaultRole,
        difficulty,
        question_type: qtype,
      })
      .then(() => load())
      .catch((err) => setError(getMsg(err)))
      .finally(() => setLoading(""));
  };

  const submitAnswer = (sessionId) => {
    const answerText = (answers[sessionId] || "").trim();
    if (answerText.length < 5) {
      setError("Please enter a slightly longer answer (at least 5 characters).");
      return;
    }
    setLoading(`ans-${sessionId}`);
    setError("");
    api
      .post(`/api/me/ai/interviews/${sessionId}/answer`, { answer: answerText })
      .then(() => {
        setAnswers((prev) => ({ ...prev, [sessionId]: "" }));
        load();
        onChange?.();
      })
      .catch((err) => setError(getMsg(err)))
      .finally(() => setLoading(""));
  };

  return (
    <div className="d-flex flex-column gap-4">
      <div className="sp-card">
        <h4 className="accent mb-3 d-flex align-items-center gap-2">
          <MessageSquareCode size={20} /> AI Interview Practice
        </h4>
        {error && <div className="alert alert-danger py-2">{error}</div>}

        <form onSubmit={generate} className="row g-2">
          <div className="col-md-4">
            <select className="form-select" value={role} onChange={(e) => setRole(e.target.value)} required>
              <option value="" disabled>Select role</option>
              {(roles || []).map((r) => (
                <option key={r} value={r}>{r}</option>
              ))}
            </select>
          </div>
          <div className="col-md-3">
            <select className="form-select" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
              <option value="beginner">beginner</option>
              <option value="intermediate">intermediate</option>
              <option value="advanced">advanced</option>
            </select>
          </div>
          <div className="col-md-3">
            <select className="form-select" value={qtype} onChange={(e) => setQtype(e.target.value)}>
              <option value="technical">technical</option>
              <option value="conceptual">conceptual</option>
              <option value="practical">practical</option>
              <option value="scenario">scenario</option>
            </select>
          </div>
          <div className="col-md-2 d-grid">
            <button className="btn-sp-primary" disabled={loading === "gen"}>
              {loading === "gen" ? "Generating..." : "New Question"}
            </button>
          </div>
        </form>
      </div>

      {sessions.length === 0 ? (
        <div className="sp-card">
          <p className="text-muted-sp mb-0">
            No interview sessions yet. Generate your first role-specific question above.
          </p>
        </div>
      ) : (
        sessions.map((s) => (
          <div key={s.id} className="sp-card">
            <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
              <div className="d-flex flex-wrap gap-2">
                <span className="sp-pill">{s.target_role}</span>
                <span className="sp-pill sp-badge-weak">{s.difficulty}</span>
                <span className="sp-pill">{s.question_type}</span>
              </div>
              {s.score !== null && (
                <span className={`sp-pill ${s.score >= 70 ? "sp-badge-strong" : "sp-badge-weak"}`}>
                  Score: {s.score}/100
                </span>
              )}
            </div>

            <p className="fw-semibold mb-3">{s.question}</p>

            {!s.student_answer ? (
              <div className="d-flex flex-column gap-2">
                <textarea
                  rows="3"
                  className="form-control"
                  placeholder="Write your answer here..."
                  value={answers[s.id] || ""}
                  onChange={(e) =>
                    setAnswers((prev) => ({ ...prev, [s.id]: e.target.value }))
                  }
                />
                <div>
                  <button
                    className="btn-sp-primary btn-sm"
                    disabled={loading === `ans-${s.id}`}
                    onClick={() => submitAnswer(s.id)}
                  >
                    {loading === `ans-${s.id}` ? "Evaluating..." : "Submit Answer for AI Feedback"}
                  </button>
                </div>
              </div>
            ) : (
              <div className="d-flex flex-column gap-2">
                <div className="sp-item-card">
                  <div className="small text-muted-sp mb-1">Your Answer</div>
                  <div className="small" style={{ whiteSpace: "pre-wrap" }}>{s.student_answer}</div>
                </div>
                {s.feedback && (
                  <div className="sp-item-card" style={{ borderColor: "rgba(155,229,75,0.28)" }}>
                    <div className="accent fw-semibold small mb-2">Gemini Structured Feedback</div>
                    <div className="small mb-1"><strong>Correctness:</strong> {s.feedback.conceptual_correctness}</div>
                    <div className="small mb-1"><strong>Clarity:</strong> {s.feedback.clarity}</div>
                    {Array.isArray(s.feedback.missing_points) && s.feedback.missing_points.length > 0 && (
                      <div className="small mb-1">
                        <strong>Missing Points:</strong> {s.feedback.missing_points.join(" • ")}
                      </div>
                    )}
                    <div className="small mb-1"><strong>How to Improve:</strong> {s.feedback.suggested_improvements}</div>
                    <div className="small"><strong>Sample Stronger Answer:</strong> {s.feedback.sample_improved_answer}</div>
                  </div>
                )}
              </div>
            )}
          </div>
        ))
      )}
    </div>
  );
}
