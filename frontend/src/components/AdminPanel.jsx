
import { useEffect, useState } from "react";
import API from "../api";
import "../styles/admin.css";

const TABS = [
  { id: "dashboard", label: "Dashboard", icon: "📊" },
  { id: "students", label: "Students", icon: "👨‍🎓" },
  { id: "materials", label: "Study Materials", icon: "📚" },
  { id: "quizzes", label: "Quizzes", icon: "📝" },
  { id: "questions", label: "Question Bank", icon: "❓" },
  { id: "feedback", label: "Feedback", icon: "💬" },
  { id: "analytics", label: "Analytics", icon: "📈" },
];

const emptyMaterial = {
  class_id: 10,
  subject_name: "Mathematics",
  chapter_number: 1,
  medium: "Tamil",
  title: "",
  content: "",
  pdf_url: "",
};

const emptyQuiz = {
  title: "",
  description: "",
  class_id: 10,
  subject: "Mathematics",
  duration_minutes: 30,
  total_questions: 10,
};

const emptyQuestion = {
  question: "",
  options: ["", "", "", ""],
  correct_answer: "",
  explanation: "",
  class_id: 10,
  subject: "Mathematics",
  chapter: "",
  difficulty: "Medium",
};

function AdminPanel({ onLogout }) {
  const [activeTab, setActiveTab] = useState("dashboard");
  const [dashboard, setDashboard] = useState(null);
  const [students, setStudents] = useState([]);
  const [materials, setMaterials] = useState([]);
  const [quizzes, setQuizzes] = useState([]);
  const [questions, setQuestions] = useState([]);
  const [feedback, setFeedback] = useState([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [saving, setSaving] = useState(false);

  const [modal, setModal] = useState("");
  const [editingId, setEditingId] = useState(null);

  const [materialForm, setMaterialForm] = useState(emptyMaterial);
  const [quizForm, setQuizForm] = useState(emptyQuiz);
  const [questionForm, setQuestionForm] = useState(emptyQuestion);

  const [search, setSearch] = useState("");

  const loadDashboard = async () => {
    const [dashboardRes, studentsRes] = await Promise.all([
      API.get("/admin/dashboard"),
      API.get("/admin/students"),
    ]);

    setDashboard(dashboardRes.data);
    setStudents(studentsRes.data.students || []);
  };

  const loadMaterials = async () => {
    const response = await API.get("/study-materials/admin/all");
    setMaterials(response.data.materials || []);
  };

  const loadQuizzes = async () => {
    const response = await API.get("/quizzes/");
    setQuizzes(response.data.quizzes || []);
  };

  const loadQuestions = async () => {
    const response = await API.get("/questions/admin/all");
    setQuestions(response.data.questions || []);
  };

  const loadFeedback = async () => {
    const response = await API.get("/feedback/admin/all");
    setFeedback(response.data.feedback || []);
  };

  const loadAllData = async () => {
    try {
      setLoading(true);
      setError("");
      setNotice("");

      await Promise.all([
        loadDashboard(),
        loadMaterials(),
        loadQuizzes(),
        loadQuestions(),
        loadFeedback(),
      ]);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to load admin data. Please check your login and backend."
      );
    } finally {
      setLoading(false);
    }
  };

  const refreshCurrentTab = async () => {
    try {
      setLoading(true);
      setError("");

      if (activeTab === "dashboard" || activeTab === "analytics") {
        await loadDashboard();
      } else if (activeTab === "students") {
        await loadDashboard();
      } else if (activeTab === "materials") {
        await loadMaterials();
      } else if (activeTab === "quizzes") {
        await loadQuizzes();
      } else if (activeTab === "questions") {
        await loadQuestions();
      } else if (activeTab === "feedback") {
        await loadFeedback();
      }

      setNotice("Data refreshed successfully.");
    } catch (err) {
      setError(
        err.response?.data?.detail || "Unable to refresh data."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAllData();
  }, []);

  const closeModal = () => {
    setModal("");
    setEditingId(null);
    setMaterialForm(emptyMaterial);
    setQuizForm(emptyQuiz);
    setQuestionForm(emptyQuestion);
  };

  const openMaterialForm = (item = null) => {
    setEditingId(item?.material_id || null);
    setMaterialForm(
      item
        ? {
            class_id: item.class_id,
            subject_name: item.subject_name,
            chapter_number: item.chapter_number,
            medium: item.medium,
            title: item.title || "",
            content: item.content || "",
            pdf_url: item.pdf_url || "",
          }
        : emptyMaterial
    );
    setModal("material");
  };

  const openQuizForm = (item = null) => {
    setEditingId(item?.quiz_id || null);
    setQuizForm(
      item
        ? {
            title: item.title || "",
            description: item.description || "",
            class_id: item.class_id,
            subject: item.subject || "",
            duration_minutes: item.duration_minutes,
            total_questions: item.total_questions,
          }
        : emptyQuiz
    );
    setModal("quiz");
  };

  const openQuestionForm = (item = null) => {
    setEditingId(item?.question_id || null);
    setQuestionForm(
      item
        ? {
            question: item.question || "",
            options: [
              ...(item.options || []),
              "",
              "",
              "",
              "",
            ].slice(0, 4),
            correct_answer: item.correct_answer || "",
            explanation: item.explanation || "",
            class_id: item.class_id,
            subject: item.subject || "",
            chapter: item.chapter || "",
            difficulty: item.difficulty || "Medium",
          }
        : emptyQuestion
    );
    setModal("question");
  };

  const saveMaterial = async (event) => {
    event.preventDefault();

    try {
      setSaving(true);
      const payload = {
        ...materialForm,
        class_id: Number(materialForm.class_id),
        chapter_number: Number(materialForm.chapter_number),
        pdf_url: materialForm.pdf_url.trim() || null,
      };

      if (editingId) {
        await API.put(`/study-materials/${editingId}`, payload);
      } else {
        await API.post("/study-materials/", payload);
      }

      closeModal();
      await loadMaterials();
      await loadDashboard();
      setNotice(editingId ? "Study material updated." : "Study material added.");
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to save study material.");
    } finally {
      setSaving(false);
    }
  };

  const saveQuiz = async (event) => {
    event.preventDefault();

    try {
      setSaving(true);

      const payload = {
        ...quizForm,
        class_id: Number(quizForm.class_id),
        duration_minutes: Number(quizForm.duration_minutes),
        total_questions: Number(quizForm.total_questions),
      };

      if (editingId) {
        await API.put(`/quizzes/${editingId}`, payload);
      } else {
        await API.post("/quizzes/", payload);
      }

      closeModal();
      await loadQuizzes();
      await loadDashboard();
      setNotice(editingId ? "Quiz updated." : "Quiz created.");
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to save quiz.");
    } finally {
      setSaving(false);
    }
  };

  const saveQuestion = async (event) => {
    event.preventDefault();

    try {
      setSaving(true);

      const payload = {
        ...questionForm,
        class_id: Number(questionForm.class_id),
        options: questionForm.options.map((option) => option.trim()),
      };

      if (payload.options.some((option) => !option)) {
        setError("Please fill all four options.");
        setSaving(false);
        return;
      }

      if (!payload.options.includes(payload.correct_answer)) {
        setError("Correct answer must exactly match one of the four options.");
        setSaving(false);
        return;
      }

      if (editingId) {
        await API.put(`/questions/${editingId}`, payload);
      } else {
        await API.post("/questions/", payload);
      }

      closeModal();
      await loadQuestions();
      await loadDashboard();
      setNotice(editingId ? "Question updated." : "Question created.");
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to save question.");
    } finally {
      setSaving(false);
    }
  };

  const deleteItem = async (type, id) => {
    const confirmed = window.confirm(
      "Are you sure you want to delete this item?"
    );

    if (!confirmed) return;

    try {
      setError("");
      if (type === "material") {
        await API.delete(`/study-materials/${id}`);
        await loadMaterials();
      } else if (type === "quiz") {
        await API.delete(`/quizzes/${id}`);
        await loadQuizzes();
      } else if (type === "question") {
        await API.delete(`/questions/${id}`);
        await loadQuestions();
      }

      await loadDashboard();
      setNotice("Item deleted successfully.");
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to delete item.");
    }
  };

  const updateFeedbackStatus = async (item) => {
    const nextStatus = window.prompt(
      "Enter the new feedback status:",
      item.status || "Reviewed"
    );

    if (!nextStatus || !nextStatus.trim()) return;

    try {
      await API.put(
        `/feedback/admin/${item.feedback_id}/status`,
        { status: nextStatus.trim() }
      );

      await loadFeedback();
      setNotice("Feedback status updated.");
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to update feedback status. Check the feedback status schema."
      );
    }
  };

  const stats = dashboard?.statistics || {};

  const statCards = [
    { label: "Total Students", value: stats.total_students ?? 0, icon: "👨‍🎓" },
    { label: "Total Admins", value: stats.total_admins ?? 0, icon: "🛡️" },
    { label: "Total Quizzes", value: stats.total_quizzes ?? 0, icon: "📝" },
    { label: "Study Materials", value: stats.total_study_materials ?? 0, icon: "📚" },
    { label: "Total Questions", value: stats.total_questions ?? 0, icon: "❓" },
    { label: "Feedback", value: stats.total_feedback ?? 0, icon: "💬" },
  ];

  const filtered = (items, fields) => {
    const term = search.trim().toLowerCase();
    if (!term) return items;

    return items.filter((item) =>
      fields.some((field) =>
        String(item[field] ?? "").toLowerCase().includes(term)
      )
    );
  };

  if (loading) {
    return <div className="admin-loading">Loading EduGlow Admin Panel...</div>;
  }

  if (error && !dashboard) {
    return (
      <div className="admin-error">
        <h2>Unable to load Admin Panel</h2>
        <p>{error}</p>
        <button onClick={loadAllData}>Try Again</button>
      </div>
    );
  }

  return (
    <div className="admin-layout">
      <aside className="admin-sidebar">
        <div className="admin-brand">
          <h2>🌟 EduGlow</h2>
          <span>ADMIN CONSOLE</span>
        </div>

        <nav className="admin-nav">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              className={activeTab === tab.id ? "active" : ""}
              onClick={() => {
                setActiveTab(tab.id);
                setSearch("");
                setError("");
                setNotice("");
              }}
            >
              <span>{tab.icon}</span>
              {tab.label}
            </button>
          ))}
        </nav>

        <button className="admin-logout" onClick={onLogout}>
          🚪 Logout
        </button>
      </aside>

      <main className="admin-main">
        <header className="admin-header">
          <div>
            <h1>
              {TABS.find((tab) => tab.id === activeTab)?.label}
            </h1>
            <p>
              Welcome, {dashboard?.admin?.name || "EduGlow Admin"}!
            </p>
          </div>

          <button className="admin-refresh" onClick={refreshCurrentTab}>
            ↻ Refresh
          </button>
        </header>

        {error && (
          <div className="admin-alert admin-alert-error">
            {error}
            <button onClick={() => setError("")}>×</button>
          </div>
        )}

        {notice && (
          <div className="admin-alert admin-alert-success">
            {notice}
            <button onClick={() => setNotice("")}>×</button>
          </div>
        )}

        {activeTab === "dashboard" && (
          <>
            <div className="admin-welcome">
              <div>
                <span>EDUGLOW MANAGEMENT</span>
                <h2>Welcome back, Admin! 👋</h2>
                <p>Manage your learning platform from one place.</p>
              </div>
              <div className="admin-welcome-icon">🎓</div>
            </div>

            <div className="admin-stats">
              {statCards.map((card) => (
                <div className="admin-stat-card" key={card.label}>
                  <span className="admin-stat-icon">{card.icon}</span>
                  <div>
                    <p>{card.label}</p>
                    <h2>{card.value}</h2>
                  </div>
                </div>
              ))}
            </div>

            <section className="admin-section">
              <div className="admin-section-heading">
                <div>
                  <h2>Recently Registered Students</h2>
                  <p>{students.length} registered students</p>
                </div>
                <button onClick={() => setActiveTab("students")}>
                  View All →
                </button>
              </div>

              <StudentTable students={students.slice(0, 5)} />
            </section>
          </>
        )}

        {activeTab === "students" && (
          <section className="admin-section">
            <div className="admin-section-heading">
              <div>
                <h2>Student Management</h2>
                <p>View registered student accounts.</p>
              </div>
              <span className="admin-count">{students.length} Students</span>
            </div>
            <StudentTable students={filtered(students, ["name", "email", "medium"])} />
          </section>
        )}

        {activeTab === "materials" && (
          <section className="admin-section">
            <div className="admin-section-heading">
              <div>
                <h2>Study Materials</h2>
                <p>Create and manage class learning materials.</p>
              </div>
              <button className="admin-primary" onClick={() => openMaterialForm()}>
                + Add Material
              </button>
            </div>

            <SearchBox value={search} onChange={setSearch} />

            <div className="admin-table-wrapper">
              <table className="admin-table">
                <thead>
                  <tr>
                    <th>Title</th>
                    <th>Class</th>
                    <th>Subject</th>
                    <th>Chapter</th>
                    <th>Medium</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {filtered(materials, ["title", "subject_name", "medium"]).map((item) => (
                    <tr key={item.material_id}>
                      <td>{item.title}</td>
                      <td>{item.class_id}</td>
                      <td>{item.subject_name}</td>
                      <td>{item.chapter_number}</td>
                      <td>{item.medium}</td>
                      <td>
                        <ActionButtons
                          onEdit={() => openMaterialForm(item)}
                          onDelete={() => deleteItem("material", item.material_id)}
                        />
                      </td>
                    </tr>
                  ))}
                  {materials.length === 0 && <EmptyRow columns={6} />}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {activeTab === "quizzes" && (
          <section className="admin-section">
            <div className="admin-section-heading">
              <div>
                <h2>Quiz Management</h2>
                <p>Create, edit and manage practice quizzes.</p>
              </div>
              <button className="admin-primary" onClick={() => openQuizForm()}>
                + Create Quiz
              </button>
            </div>

            <SearchBox value={search} onChange={setSearch} />

            <div className="admin-table-wrapper">
              <table className="admin-table">
                <thead>
                  <tr>
                    <th>Quiz Title</th>
                    <th>Class</th>
                    <th>Subject</th>
                    <th>Duration</th>
                    <th>Questions</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {filtered(quizzes, ["title", "subject", "description"]).map((item) => (
                    <tr key={item.quiz_id}>
                      <td>{item.title}</td>
                      <td>{item.class_id}</td>
                      <td>{item.subject}</td>
                      <td>{item.duration_minutes} min</td>
                      <td>{item.total_questions}</td>
                      <td>
                        <ActionButtons
                          onEdit={() => openQuizForm(item)}
                          onDelete={() => deleteItem("quiz", item.quiz_id)}
                        />
                      </td>
                    </tr>
                  ))}
                  {quizzes.length === 0 && <EmptyRow columns={6} />}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {activeTab === "questions" && (
          <section className="admin-section">
            <div className="admin-section-heading">
              <div>
                <h2>Question Bank</h2>
                <p>Manage questions and their correct answers.</p>
              </div>
              <button className="admin-primary" onClick={() => openQuestionForm()}>
                + Add Question
              </button>
            </div>

            <SearchBox value={search} onChange={setSearch} />

            <div className="admin-table-wrapper">
              <table className="admin-table">
                <thead>
                  <tr>
                    <th>Question</th>
                    <th>Class</th>
                    <th>Subject</th>
                    <th>Chapter</th>
                    <th>Difficulty</th>
                    <th>Correct Answer</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {filtered(questions, ["question", "subject", "chapter", "difficulty"]).map((item) => (
                    <tr key={item.question_id}>
                      <td className="admin-question-cell">{item.question}</td>
                      <td>{item.class_id}</td>
                      <td>{item.subject}</td>
                      <td>{item.chapter}</td>
                      <td><span className="admin-tag">{item.difficulty}</span></td>
                      <td>{item.correct_answer || "-"}</td>
                      <td>
                        <ActionButtons
                          onEdit={() => openQuestionForm(item)}
                          onDelete={() => deleteItem("question", item.question_id)}
                        />
                      </td>
                    </tr>
                  ))}
                  {questions.length === 0 && <EmptyRow columns={7} />}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {activeTab === "feedback" && (
          <section className="admin-section">
            <div className="admin-section-heading">
              <div>
                <h2>Student Feedback</h2>
                <p>Read feedback and update its status.</p>
              </div>
              <span className="admin-count">{feedback.length} Feedback</span>
            </div>

            <div className="admin-table-wrapper">
              <table className="admin-table">
                <thead>
                  <tr>
                    <th>Student</th>
                    <th>Category</th>
                    <th>Message</th>
                    <th>Rating</th>
                    <th>Status</th>
                    <th>Date</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {feedback.map((item) => (
                    <tr key={item.feedback_id}>
                      <td>{item.student_name}</td>
                      <td>{item.category}</td>
                      <td className="admin-question-cell">{item.message}</td>
                      <td>{"⭐".repeat(Math.max(0, Math.min(5, Number(item.rating) || 0)))}</td>
                      <td><span className="admin-tag">{item.status || "Pending"}</span></td>
                      <td>
                        {item.created_at
                          ? new Date(item.created_at).toLocaleDateString("en-IN")
                          : "-"}
                      </td>
                      <td>
                        <button
                          className="admin-edit-button"
                          onClick={() => updateFeedbackStatus(item)}
                        >
                          Update Status
                        </button>
                      </td>
                    </tr>
                  ))}
                  {feedback.length === 0 && <EmptyRow columns={7} />}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {activeTab === "analytics" && (
          <section className="admin-section">
            <div className="admin-section-heading">
              <div>
                <h2>Platform Analytics</h2>
                <p>Overview of current EduGlow platform data.</p>
              </div>
            </div>

            <div className="admin-stats">
              {statCards.map((card) => (
                <div className="admin-stat-card" key={card.label}>
                  <span className="admin-stat-icon">{card.icon}</span>
                  <div>
                    <p>{card.label}</p>
                    <h2>{card.value}</h2>
                  </div>
                </div>
              ))}
            </div>

            <div className="admin-analytics-grid">
              <div className="admin-analytics-card">
                <h3>Learning Resources</h3>
                <p>Study Materials</p>
                <strong>{stats.total_study_materials ?? 0}</strong>
                <p>Questions in Question Bank</p>
                <strong>{stats.total_questions ?? 0}</strong>
              </div>
              <div className="admin-analytics-card">
                <h3>Student Activity</h3>
                <p>Registered Students</p>
                <strong>{stats.total_students ?? 0}</strong>
                <p>Available Quizzes</p>
                <strong>{stats.total_quizzes ?? 0}</strong>
              </div>
              <div className="admin-analytics-card">
                <h3>Student Feedback</h3>
                <p>Total Feedback Entries</p>
                <strong>{stats.total_feedback ?? 0}</strong>
                <p>Feedback received by the platform</p>
              </div>
            </div>
            <p className="admin-muted">
              These analytics reflect the counts returned by the backend dashboard API.
            </p>
          </section>
        )}
      </main>

      {modal === "material" && (
        <Modal title={editingId ? "Edit Study Material" : "Add Study Material"} onClose={closeModal}>
          <form className="admin-form" onSubmit={saveMaterial}>
            <Field label="Title" value={materialForm.title} onChange={(v) => setMaterialForm({ ...materialForm, title: v })} required />
            <div className="admin-form-grid">
              <Field label="Class" type="number" value={materialForm.class_id} onChange={(v) => setMaterialForm({ ...materialForm, class_id: v })} required />
              <Field label="Subject" value={materialForm.subject_name} onChange={(v) => setMaterialForm({ ...materialForm, subject_name: v })} required />
              <Field label="Chapter Number" type="number" value={materialForm.chapter_number} onChange={(v) => setMaterialForm({ ...materialForm, chapter_number: v })} required />
              <SelectField label="Medium" value={materialForm.medium} options={["Tamil", "English"]} onChange={(v) => setMaterialForm({ ...materialForm, medium: v })} />
            </div>
            <TextAreaField label="Content" value={materialForm.content} onChange={(v) => setMaterialForm({ ...materialForm, content: v })} rows={5} />
            <Field label="PDF URL (optional)" value={materialForm.pdf_url} onChange={(v) => setMaterialForm({ ...materialForm, pdf_url: v })} />
            <FormActions onCancel={closeModal} saving={saving} />
          </form>
        </Modal>
      )}

      {modal === "quiz" && (
        <Modal title={editingId ? "Edit Quiz" : "Create Quiz"} onClose={closeModal}>
          <form className="admin-form" onSubmit={saveQuiz}>
            <Field label="Quiz Title" value={quizForm.title} onChange={(v) => setQuizForm({ ...quizForm, title: v })} required />
            <TextAreaField label="Description" value={quizForm.description} onChange={(v) => setQuizForm({ ...quizForm, description: v })} rows={3} />
            <div className="admin-form-grid">
              <Field label="Class" type="number" value={quizForm.class_id} onChange={(v) => setQuizForm({ ...quizForm, class_id: v })} required />
              <Field label="Subject" value={quizForm.subject} onChange={(v) => setQuizForm({ ...quizForm, subject: v })} required />
              <Field label="Duration (minutes)" type="number" value={quizForm.duration_minutes} onChange={(v) => setQuizForm({ ...quizForm, duration_minutes: v })} required />
              <Field label="Total Questions" type="number" value={quizForm.total_questions} onChange={(v) => setQuizForm({ ...quizForm, total_questions: v })} required />
            </div>
            <FormActions onCancel={closeModal} saving={saving} />
          </form>
        </Modal>
      )}

      {modal === "question" && (
        <Modal title={editingId ? "Edit Question" : "Add Question"} onClose={closeModal}>
          <form className="admin-form" onSubmit={saveQuestion}>
            <TextAreaField label="Question" value={questionForm.question} onChange={(v) => setQuestionForm({ ...questionForm, question: v })} rows={3} required />

            <div className="admin-form-grid">
              {questionForm.options.map((option, index) => (
                <Field
                  key={index}
                  label={`Option ${index + 1}`}
                  value={option}
                  onChange={(v) => {
                    const options = [...questionForm.options];
                    options[index] = v;
                    setQuestionForm({ ...questionForm, options });
                  }}
                  required
                />
              ))}
            </div>

            <Field
              label="Correct Answer (must match one option exactly)"
              value={questionForm.correct_answer}
              onChange={(v) => setQuestionForm({ ...questionForm, correct_answer: v })}
              required
            />

            <TextAreaField label="Explanation" value={questionForm.explanation} onChange={(v) => setQuestionForm({ ...questionForm, explanation: v })} rows={3} />

            <div className="admin-form-grid">
              <Field label="Class" type="number" value={questionForm.class_id} onChange={(v) => setQuestionForm({ ...questionForm, class_id: v })} required />
              <Field label="Subject" value={questionForm.subject} onChange={(v) => setQuestionForm({ ...questionForm, subject: v })} required />
              <Field label="Chapter" value={questionForm.chapter} onChange={(v) => setQuestionForm({ ...questionForm, chapter: v })} required />
              <SelectField label="Difficulty" value={questionForm.difficulty} options={["Easy", "Medium", "Hard"]} onChange={(v) => setQuestionForm({ ...questionForm, difficulty: v })} />
            </div>

            <FormActions onCancel={closeModal} saving={saving} />
          </form>
        </Modal>
      )}
    </div>
  );
}

function StudentTable({ students }) {
  return (
    <div className="admin-table-wrapper">
      <table className="admin-table">
        <thead>
          <tr>
            <th>Name</th>
            <th>Email</th>
            <th>Class</th>
            <th>Medium</th>
            <th>Joined Date</th>
          </tr>
        </thead>
        <tbody>
          {students.length > 0 ? students.map((student) => (
            <tr key={student.student_id || student.email}>
              <td>{student.name}</td>
              <td>{student.email}</td>
              <td>Class {student.class_id}</td>
              <td>{student.medium}</td>
              <td>
                {student.created_at
                  ? new Date(student.created_at).toLocaleDateString("en-IN")
                  : "-"}
              </td>
            </tr>
          )) : <EmptyRow columns={5} />}
        </tbody>
      </table>
    </div>
  );
}

function SearchBox({ value, onChange }) {
  return (
    <input
      className="admin-search"
      value={value}
      onChange={(event) => onChange(event.target.value)}
      placeholder="Search..."
    />
  );
}

function ActionButtons({ onEdit, onDelete }) {
  return (
    <div className="admin-actions">
      <button className="admin-edit-button" onClick={onEdit}>Edit</button>
      <button className="admin-delete-button" onClick={onDelete}>Delete</button>
    </div>
  );
}

function EmptyRow({ columns }) {
  return (
    <tr>
      <td colSpan={columns} className="admin-empty">No records found.</td>
    </tr>
  );
}

function Modal({ title, onClose, children }) {
  return (
    <div className="admin-modal-backdrop" onMouseDown={onClose}>
      <div className="admin-modal" onMouseDown={(event) => event.stopPropagation()}>
        <div className="admin-modal-header">
          <h2>{title}</h2>
          <button type="button" onClick={onClose}>×</button>
        </div>
        {children}
      </div>
    </div>
  );
}

function Field({ label, value, onChange, type = "text", required = false }) {
  return (
    <label className="admin-field">
      <span>{label}</span>
      <input
        type={type}
        value={value ?? ""}
        onChange={(event) => onChange(event.target.value)}
        required={required}
      />
    </label>
  );
}

function TextAreaField({ label, value, onChange, rows = 4, required = false }) {
  return (
    <label className="admin-field">
      <span>{label}</span>
      <textarea
        rows={rows}
        value={value ?? ""}
        onChange={(event) => onChange(event.target.value)}
        required={required}
      />
    </label>
  );
}

function SelectField({ label, value, options, onChange }) {
  return (
    <label className="admin-field">
      <span>{label}</span>
      <select value={value} onChange={(event) => onChange(event.target.value)}>
        {options.map((option) => (
          <option key={option} value={option}>{option}</option>
        ))}
      </select>
    </label>
  );
}

function FormActions({ onCancel, saving }) {
  return (
    <div className="admin-form-actions">
      <button type="button" className="admin-cancel-button" onClick={onCancel}>
        Cancel
      </button>
      <button type="submit" className="admin-primary" disabled={saving}>
        {saving ? "Saving..." : "Save"}
      </button>
    </div>
  );
}

export default AdminPanel;
