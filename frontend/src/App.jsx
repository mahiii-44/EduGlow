
import { useEffect, useState } from 'react'
import {
  BookOpen, BrainCircuit, GraduationCap, Sparkles,
  ArrowLeft, Calculator, FlaskConical, Globe,
  Languages, BookText, ChevronRight, FileText,
  Download, ExternalLink, LogIn, LogOut,
  MessageCircle, Send, RefreshCw, Trophy,
  BarChart3, ClipboardList, CheckCircle,
  XCircle, History
} from 'lucide-react'

import API from './api'
import AdminPanel from './components/AdminPanel'

// Normalize text for duplicate comparison
const normalizeText = (value) =>
  String(value || '')
    .trim()
    .toLowerCase()
    .replace(/\s+/g, ' ')

// Remove duplicate records
const removeDuplicates = (items, getKey) => {
  if (!Array.isArray(items)) return []

  const seen = new Set()

  return items.filter((item, index) => {
    const key = getKey(item, index)

    if (!key || seen.has(key)) return false

    seen.add(key)
    return true
  })
}

// Clean quiz history
const cleanQuizHistory = (items) => {
  if (!Array.isArray(items)) return []

  const completed = items.filter((item) =>
    String(item.status || '').toLowerCase() === 'completed' &&
    item.score !== undefined &&
    item.score !== null
  )

  return removeDuplicates(completed, (item) => {
    const id = item.attempt_id || item._id || item.id

    return id
      ? String(id)
      : JSON.stringify(item)
  })
}

// Clean duplicate study notes
const cleanStudyNotes = (items) =>
  removeDuplicates(items, (item) => {
    const title = normalizeText(item.title)
    const subject = normalizeText(
      item.subject_name || item.subject
    )
    const content = normalizeText(
      item.content || item.notes || item.description
    )

    return `${title}|${subject}|${content}`
  })

// Clean duplicate PDF materials
const cleanPdfMaterials = (items) =>
  removeDuplicates(items, (item) => {
    const fileName = normalizeText(
      item.filename ||
      item.file_name ||
      item.original_filename
    )

    const title = normalizeText(item.title)
    const subject = normalizeText(item.subject_name)
    const chapter = String(item.chapter_number || '')

    if (fileName) {
      return `${fileName}|${title}|${subject}|${chapter}`
    }

    const id = item.pdf_id || item._id || item.id

    return id
      ? String(id)
      : `${title}|${subject}|${chapter}`
  })

// Existing quiz ID
const QUIZ_ID = '6b1307aad282e3415af6574a'

const features = [
  {
    icon: BookOpen,
    title: 'Chapter-wise learning',
    text: 'Organised study resources for Classes 1–12.'
  },
  {
    icon: BrainCircuit,
    title: 'Multilingual AI tutor',
    text: 'Ask doubts in Tamil, English or Tanglish.'
  },
  {
    icon: GraduationCap,
    title: 'Practice & progress',
    text: 'Quizzes and learning progress in one place.'
  }
]

const subjectIcons = [
  Calculator, FlaskConical, Globe, Languages, BookText
]

export default function App() {
  const [backendStatus, setBackendStatus] = useState('Checking...')

  // Authentication
  const [currentUser, setCurrentUser] = useState(null)
  const [authChecking, setAuthChecking] = useState(true)
  const [adminChecking, setAdminChecking] = useState(false)
  const [isAdmin, setIsAdmin] = useState(false)

  const [loginEmail, setLoginEmail] = useState('')
  const [loginPassword, setLoginPassword] = useState('')
  const [loginLoading, setLoginLoading] = useState(false)
  const [loginError, setLoginError] = useState('')

  // Student registration
  const [showRegister, setShowRegister] = useState(false)
  const [registerName, setRegisterName] = useState('')
  const [registerEmail, setRegisterEmail] = useState('')
  const [registerPassword, setRegisterPassword] = useState('')
  const [registerClass, setRegisterClass] = useState('10')
  const [registerMedium, setRegisterMedium] = useState('Tamil')
  const [registerLoading, setRegisterLoading] = useState(false)
  const [registerError, setRegisterError] = useState('')
  const [registerSuccess, setRegisterSuccess] = useState('')

  // Academic navigation
  const [classes, setClasses] = useState([])
  const [selectedClass, setSelectedClass] = useState(null)
  const [subjects, setSubjects] = useState([])
  const [selectedSubject, setSelectedSubject] = useState(null)
  const [chapters, setChapters] = useState([])
  const [selectedChapter, setSelectedChapter] = useState(null)

  // Materials
  const [studyMaterials, setStudyMaterials] = useState([])
  const [pdfMaterials, setPdfMaterials] = useState([])
  const [expandedNotes, setExpandedNotes] = useState({})
  const [materialLoading, setMaterialLoading] = useState(false)
  const [pdfLoading, setPdfLoading] = useState(false)
  const [pdfError, setPdfError] = useState('')
  const [pdfActionLoading, setPdfActionLoading] = useState('')

  // Loading and errors
  const [classLoading, setClassLoading] = useState(false)
  const [subjectLoading, setSubjectLoading] = useState(false)
  const [chapterLoading, setChapterLoading] = useState(false)
  const [error, setError] = useState('')

  // AI Doubt Assistant
  const [doubtLanguage, setDoubtLanguage] = useState('Tamil')
  const [doubtQuestion, setDoubtQuestion] = useState('')
  const [doubtMessages, setDoubtMessages] = useState([])
  const [doubtConversationId, setDoubtConversationId] = useState(null)
  const [doubtLoading, setDoubtLoading] = useState(false)
  const [doubtError, setDoubtError] = useState('')

  // Quiz
  const [quiz, setQuiz] = useState(null)
  const [quizQuestions, setQuizQuestions] = useState([])
  const [quizAnswers, setQuizAnswers] = useState({})
  const [attemptId, setAttemptId] = useState(null)
  const [quizLoading, setQuizLoading] = useState(false)
  const [quizSubmitting, setQuizSubmitting] = useState(false)
  const [quizResult, setQuizResult] = useState(null)
  const [quizError, setQuizError] = useState('')
  const [quizHistory, setQuizHistory] = useState([])
  const [showQuizHistory, setShowQuizHistory] = useState(false)

  // Performance
  const [performance, setPerformance] = useState(null)
  const [performanceLoading, setPerformanceLoading] = useState(false)
  const [performanceError, setPerformanceError] = useState('')

  const medium = 'Tamil'

  // Reset AI chat
  const resetDoubtChat = () => {
    setDoubtMessages([])
    setDoubtConversationId(null)
    setDoubtQuestion('')
    setDoubtError('')
    setDoubtLanguage('Tamil')
  }

  // Reset quiz
  const resetQuiz = () => {
    setQuiz(null)
    setQuizQuestions([])
    setQuizAnswers({})
    setAttemptId(null)
    setQuizResult(null)
    setQuizError('')
    setShowQuizHistory(false)
  }

  // Backend health
  useEffect(() => {
    API.get('/health')
      .then(() => setBackendStatus('Connected'))
      .catch(() => setBackendStatus('Connection failed'))
  }, [])

  // Check existing login
  useEffect(() => {
    const checkLogin = async () => {
      const token = localStorage.getItem('eduglow_token')

      if (!token) {
        setAuthChecking(false)
        return
      }

      try {
        const response = await API.get('/auth/me')

        // Begin role verification before showing the app
        setAdminChecking(true)
        setCurrentUser(response.data)
      } catch (err) {
        console.error('Login verification:', err)
        localStorage.removeItem('eduglow_token')
        setCurrentUser(null)
        setIsAdmin(false)
      } finally {
        setAuthChecking(false)
      }
    }

    checkLogin()
  }, [])

  // Check whether logged-in user is an admin
  useEffect(() => {
    if (!currentUser) {
      setIsAdmin(false)
      setAdminChecking(false)
      return
    }

    let cancelled = false

    const checkAdmin = async () => {
      setAdminChecking(true)

      try {
        await API.get('/admin/dashboard')

        if (!cancelled) {
          setIsAdmin(true)
        }
      } catch (err) {
        if (!cancelled) {
          setIsAdmin(false)
        }
      } finally {
        if (!cancelled) {
          setAdminChecking(false)
        }
      }
    }

    checkAdmin()

    return () => {
      cancelled = true
    }
  }, [currentUser])

  // Load classes only for students
  useEffect(() => {
    if (!currentUser || adminChecking || isAdmin) {
      setClasses([])
      return
    }

    const loadClasses = async () => {
      setClassLoading(true)
      setError('')

      try {
        const response = await API.get('/academic/classes')
        setClasses(response.data.classes || [])
      } catch (err) {
        setError(
          err.response?.data?.detail ||
          'Unable to load classes.'
        )
      } finally {
        setClassLoading(false)
      }
    }

    loadClasses()
  }, [currentUser, adminChecking, isAdmin])

  // Login
  const handleLogin = async (event) => {
    event.preventDefault()
    setLoginLoading(true)
    setLoginError('')

    try {
      const response = await API.post('/auth/login', {
        email: loginEmail.trim(),
        password: loginPassword
      })

      localStorage.setItem(
        'eduglow_token',
        response.data.access_token
      )

      const profile = await API.get('/auth/me')

      setIsAdmin(false)
      setAdminChecking(true)
      setCurrentUser(profile.data)
      setLoginPassword('')
    } catch (err) {
      localStorage.removeItem('eduglow_token')
      setCurrentUser(null)
      setIsAdmin(false)
      setAdminChecking(false)

      setLoginError(
        err.response?.data?.detail ||
        'Login failed. Check your details.'
      )
    } finally {
      setLoginLoading(false)
    }
  }

  // Student registration
  const handleRegister = async (event) => {
    event.preventDefault()
    setRegisterLoading(true)
    setRegisterError('')
    setRegisterSuccess('')

    try {
      const response = await API.post('/auth/register', {
        name: registerName.trim(),
        email: registerEmail.trim().toLowerCase(),
        password: registerPassword,
        class_id: Number(registerClass),
        medium: registerMedium
      })

      setLoginEmail(registerEmail.trim().toLowerCase())
      setLoginPassword('')
      setRegisterSuccess(
        response.data?.message ||
        'Registration successful. Please login.'
      )
      setShowRegister(false)
      setRegisterName('')
      setRegisterEmail('')
      setRegisterPassword('')
      setRegisterClass('10')
      setRegisterMedium('Tamil')
    } catch (err) {
      setRegisterError(
        err.response?.data?.detail ||
        'Registration failed. Please check your details.'
      )
    } finally {
      setRegisterLoading(false)
    }
  }

  // Logout
  const handleLogout = () => {
    localStorage.removeItem('eduglow_token')

    setCurrentUser(null)
    setIsAdmin(false)
    setAdminChecking(false)

    setSelectedClass(null)
    setSelectedSubject(null)
    setSelectedChapter(null)

    setClasses([])
    setSubjects([])
    setChapters([])
    setStudyMaterials([])
    setPdfMaterials([])
    setPerformance(null)
    setQuizHistory([])

    resetDoubtChat()
    resetQuiz()
  }

  // Open class
  const openClass = async (classItem) => {
    if (!classItem?.class_id) {
      setError('Invalid class selected.')
      return
    }

    setSelectedClass(classItem)
    setSelectedSubject(null)
    setSelectedChapter(null)

    setSubjects([])
    setChapters([])
    setError('')

    resetDoubtChat()
    resetQuiz()

    setSubjectLoading(true)

    try {
      const response = await API.get(
        `/academic/classes/${classItem.class_id}/subjects`,
        { params: { medium } }
      )

      setSubjects(response.data.subjects || [])
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        'Unable to load subjects.'
      )
    } finally {
      setSubjectLoading(false)
    }
  }

  // Open subject
  const openSubject = async (subject) => {
    setSelectedSubject(subject)
    setSelectedChapter(null)
    setChapters([])
    setError('')

    resetDoubtChat()
    resetQuiz()

    setChapterLoading(true)

    try {
      const response = await API.get(
        `/academic/classes/${selectedClass.class_id}/subjects/${encodeURIComponent(subject.subject_name)}/chapters`,
        { params: { medium: subject.medium } }
      )

      setChapters(response.data.chapters || [])
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        'Unable to load chapters.'
      )
    } finally {
      setChapterLoading(false)
    }
  }

  // Open chapter and remove duplicate materials
  const openChapter = async (chapter) => {
    setSelectedChapter(chapter)

    setStudyMaterials([])
    setPdfMaterials([])
    setExpandedNotes({})
    setError('')
    setPdfError('')

    resetDoubtChat()
    resetQuiz()

    setMaterialLoading(true)
    setPdfLoading(true)

    const params = {
      class_id: selectedClass.class_id,
      subject_name: selectedSubject.subject_name,
      chapter_number: chapter.chapter_number,
      medium: selectedSubject.medium
    }

    try {
      const results = await Promise.allSettled([
        API.get('/study-materials/', { params }),
        API.get('/pdf-materials/', { params })
      ])

      if (results[0].status === 'fulfilled') {
        const materials =
          results[0].value.data.materials || []

        setStudyMaterials(cleanStudyNotes(materials))
      } else {
        setError(
          results[0].reason.response?.data?.detail ||
          'Unable to load study notes.'
        )
      }

      if (results[1].status === 'fulfilled') {
        const materials =
          results[1].value.data.materials || []

        setPdfMaterials(cleanPdfMaterials(materials))
      } else {
        setPdfError(
          results[1].reason.response?.data?.detail ||
          'Unable to load PDF materials.'
        )
      }
    } finally {
      setMaterialLoading(false)
      setPdfLoading(false)
    }
  }

  // AI Doubt Assistant
  const handleAskDoubt = async (event) => {
    event.preventDefault()

    if (!doubtQuestion.trim() || doubtLoading) return

    if (!selectedChapter) {
      setDoubtError('Please select a chapter first.')
      return
    }

    const question = doubtQuestion.trim()

    setDoubtLoading(true)
    setDoubtError('')
    setDoubtQuestion('')

    setDoubtMessages(previous => [
      ...previous,
      { role: 'user', content: question }
    ])

    try {
      const response = await API.post('/doubts/ask', {
        question,
        class_id: selectedClass.class_id,
        subject: selectedSubject.subject_name,
        language: doubtLanguage,
        chapter_number: selectedChapter.chapter_number,
        conversation_id: doubtConversationId
      })

      if (response.data.conversation_id) {
        setDoubtConversationId(response.data.conversation_id)
      }

      setDoubtMessages(previous => [
        ...previous,
        {
          role: 'assistant',
          content: response.data.answer
        }
      ])
    } catch (err) {
      setDoubtError(
        err.response?.data?.detail ||
        'Unable to get an answer.'
      )

      setDoubtMessages(previous => previous.slice(0, -1))
      setDoubtQuestion(question)
    } finally {
      setDoubtLoading(false)
    }
  }

  // View PDF through the authenticated backend as an inline PDF blob
  const viewPDF = async (pdf) => {
    const pdfWindow = window.open('about:blank', '_blank')

    if (!pdfWindow) {
      setPdfError('Please allow pop-ups in your browser.')
      return
    }

    // Prevent the opened tab from accessing the parent page.
    pdfWindow.opener = null

    setPdfActionLoading(`view-${pdf.pdf_id}`)
    setPdfError('')

    try {
      const response = await API.get(
        `/pdf-materials/${pdf.pdf_id}/view`,
        {
          responseType: 'blob',
          headers: { Accept: 'application/pdf' }
        }
      )

      const contentType =
        response.headers['content-type'] ||
        response.data?.type ||
        ''

      if (!contentType.toLowerCase().includes('application/pdf')) {
        throw new Error('The server did not return a valid PDF file.')
      }

      const pdfBlob = response.data instanceof Blob
        ? response.data
        : new Blob([response.data], { type: 'application/pdf' })

      if (pdfBlob.size < 5) {
        throw new Error('The PDF file is empty or incomplete.')
      }

      const pdfUrl = URL.createObjectURL(pdfBlob)
      pdfWindow.location.replace(pdfUrl)

      // Keep the object URL alive while the browser PDF viewer is using it.
      setTimeout(() => URL.revokeObjectURL(pdfUrl), 10 * 60 * 1000)
    } catch (err) {
      if (pdfWindow && !pdfWindow.closed) {
        pdfWindow.close()
      }

      setPdfError(
        err.response?.data?.detail ||
        err.message ||
        'Unable to open PDF.'
      )
    } finally {
      setPdfActionLoading('')
    }
  }

  // Download PDF
  const downloadPDF = async (pdf) => {
    setPdfActionLoading(`download-${pdf.pdf_id}`)
    setPdfError('')

    try {
      const response = await API.get(pdf.download_url, {
        responseType: 'blob',
        headers: { Accept: 'application/pdf' }
      })

      const type = response.headers['content-type'] || ''

      if (!type.toLowerCase().includes('application/pdf')) {
        throw new Error(
          'The server did not return a PDF file.'
        )
      }

      const url = URL.createObjectURL(response.data)
      const link = document.createElement('a')

      link.href = url
      link.download = pdf.filename || `${pdf.title}.pdf`

      document.body.appendChild(link)
      link.click()
      link.remove()

      setTimeout(() => URL.revokeObjectURL(url), 60000)
    } catch (err) {
      setPdfError(
        err.response?.data?.detail || err.message
      )
    } finally {
      setPdfActionLoading('')
    }
  }

  // Start quiz
  const startQuiz = async () => {
    setQuizLoading(true)
    setQuizError('')
    setQuizResult(null)
    setQuizAnswers({})
    setShowQuizHistory(false)

    try {
      const response = await API.post(
        `/quiz-attempts/${QUIZ_ID}/start`
      )

      setAttemptId(response.data.attempt_id)
      setQuiz(response.data.quiz)
      setQuizQuestions(response.data.questions || [])
    } catch (err) {
      setQuizError(
        err.response?.data?.detail ||
        'Unable to start quiz.'
      )
    } finally {
      setQuizLoading(false)
    }
  }

  // Select quiz answer
  const selectQuizAnswer = (questionId, answer) => {
    setQuizAnswers(previous => ({
      ...previous,
      [questionId]: answer
    }))
  }

  // Submit quiz
  const submitQuiz = async () => {
    if (!attemptId || quizSubmitting) return

    const answers = quizQuestions.map(question => ({
      question_id: question.question_id,
      selected_answer:
        quizAnswers[question.question_id] || ''
    }))

    if (answers.some(answer => !answer.selected_answer)) {
      setQuizError(
        'Please answer all questions before submitting.'
      )
      return
    }

    setQuizSubmitting(true)
    setQuizError('')

    try {
      const response = await API.post(
        `/quiz-attempts/${attemptId}/submit`,
        { answers }
      )

      setQuizResult(response.data.result || response.data)
    } catch (err) {
      setQuizError(
        err.response?.data?.detail ||
        'Unable to submit quiz.'
      )
    } finally {
      setQuizSubmitting(false)
    }
  }

  // Load completed quiz history only
  const loadQuizHistory = async () => {
    setQuizLoading(true)
    setQuizError('')

    try {
      const response = await API.get('/quiz-attempts/history')
      const history = response.data.history || []

      setQuizHistory(cleanQuizHistory(history))
      setShowQuizHistory(true)
    } catch (err) {
      setQuizError(
        err.response?.data?.detail ||
        'Unable to load quiz history.'
      )
    } finally {
      setQuizLoading(false)
    }
  }

  // Performance dashboard
  const loadPerformance = async () => {
    setPerformanceLoading(true)
    setPerformanceError('')

    try {
      const response = await API.get('/performance/dashboard')
      setPerformance(response.data)
    } catch (err) {
      setPerformanceError(
        err.response?.data?.detail ||
        'Unable to load performance dashboard.'
      )
    } finally {
      setPerformanceLoading(false)
    }
  }

  // Expand or collapse notes
  const toggleNote = (index) => {
    setExpandedNotes(previous => ({
      ...previous,
      [index]: !previous[index]
    }))
  }

  // Back navigation
  const goBack = () => {
    if (quiz || quizResult || showQuizHistory) {
      resetQuiz()
      return
    }

    if (selectedChapter) {
      setSelectedChapter(null)
      setStudyMaterials([])
      setPdfMaterials([])
      resetDoubtChat()
    } else if (selectedSubject) {
      setSelectedSubject(null)
      setChapters([])
    } else if (selectedClass) {
      setSelectedClass(null)
      setSubjects([])
    }

    setError('')
  }

  // Loading screen
  if (authChecking) {
    return (
      <main className="page-shell">
        <p style={{ textAlign: 'center', padding: 80 }}>
          Checking your login...
        </p>
      </main>
    )
  }

  // Login screen
  if (!currentUser) {
    return (
      <main className="page-shell">
        <nav className="navbar">
          <a className="brand" href="/">
            <span className="brand-mark">
              <Sparkles size={19} />
            </span>
            <span>Edu<span>Glow</span></span>
          </a>

          <span>Student Learning Platform</span>
        </nav>

        <section style={{
          minHeight: '75vh',
          display: 'grid',
          placeItems: 'center',
          padding: 20
        }}>
          {!showRegister ? (
            <form onSubmit={handleLogin} style={{
              width: '100%',
              maxWidth: 430,
              padding: 35,
              borderRadius: 22,
              background: 'white',
              border: '1px solid #e2e8f0',
              boxShadow: '0 12px 35px rgba(23,37,84,0.08)',
              boxSizing: 'border-box'
            }}>
              <div className="eyebrow">WELCOME BACK</div>
              <h2>Login to EduGlow</h2>
              <p>Sign in to continue your learning journey.</p>

              {registerSuccess && (
                <p style={{
                  color: '#15803d',
                  background: '#f0fdf4',
                  padding: 12,
                  borderRadius: 9
                }}>
                  {registerSuccess}
                </p>
              )}

              <label>Email address</label>
              <input
                type="email"
                required
                value={loginEmail}
                onChange={e => setLoginEmail(e.target.value)}
                placeholder="Enter your email"
                autoComplete="email"
                style={inputStyle}
              />

              <label>Password</label>
              <input
                type="password"
                required
                value={loginPassword}
                onChange={e => setLoginPassword(e.target.value)}
                placeholder="Enter your password"
                autoComplete="current-password"
                style={inputStyle}
              />

              {loginError && (
                <p style={errorStyle}>{loginError}</p>
              )}

              <button
                type="submit"
                disabled={loginLoading}
                className="button button-primary"
                style={{
                  width: '100%',
                  justifyContent: 'center'
                }}
              >
                <LogIn size={17} />
                {loginLoading ? 'Signing in...' : 'Login to EduGlow'}
              </button>

              <p style={{ textAlign: 'center', marginTop: 22 }}>
                New student?{' '}
                <button
                  type="button"
                  onClick={() => {
                    setShowRegister(true)
                    setLoginError('')
                    setRegisterError('')
                    setRegisterSuccess('')
                  }}
                  style={{
                    border: 'none',
                    background: 'none',
                    color: '#6D28D9',
                    fontWeight: 700,
                    cursor: 'pointer',
                    fontSize: 'inherit'
                  }}
                >
                  Create an account
                </button>
              </p>
            </form>
          ) : (
            <form onSubmit={handleRegister} style={{
              width: '100%',
              maxWidth: 430,
              padding: 35,
              borderRadius: 22,
              background: 'white',
              border: '1px solid #e2e8f0',
              boxShadow: '0 12px 35px rgba(23,37,84,0.08)',
              boxSizing: 'border-box'
            }}>
              <div className="eyebrow">JOIN EDUGLOW</div>
              <h2>Create Student Account</h2>
              <p>Register to start your learning journey.</p>

              <label>Full name</label>
              <input
                type="text"
                required
                minLength={2}
                maxLength={100}
                value={registerName}
                onChange={e => setRegisterName(e.target.value)}
                placeholder="Enter your name"
                autoComplete="name"
                style={inputStyle}
              />

              <label>Email address</label>
              <input
                type="email"
                required
                value={registerEmail}
                onChange={e => setRegisterEmail(e.target.value)}
                placeholder="Enter your email"
                autoComplete="email"
                style={inputStyle}
              />

              <label>Password</label>
              <input
                type="password"
                required
                minLength={8}
                value={registerPassword}
                onChange={e => setRegisterPassword(e.target.value)}
                placeholder="Create a password (minimum 8 characters)"
                autoComplete="new-password"
                style={inputStyle}
              />

              <label>Class</label>
              <select
                required
                value={registerClass}
                onChange={e => setRegisterClass(e.target.value)}
                style={inputStyle}
              >
                {Array.from({ length: 12 }, (_, index) => index + 1).map(
                  classNumber => (
                    <option key={classNumber} value={String(classNumber)}>
                      Class {classNumber}
                    </option>
                  )
                )}
              </select>

              <label>Medium</label>
              <select
                required
                value={registerMedium}
                onChange={e => setRegisterMedium(e.target.value)}
                style={inputStyle}
              >
                <option value="Tamil">Tamil Medium</option>
                <option value="English">English Medium</option>
              </select>

              {registerError && (
                <p style={errorStyle}>{registerError}</p>
              )}

              <button
                type="submit"
                disabled={registerLoading}
                className="button button-primary"
                style={{
                  width: '100%',
                  justifyContent: 'center'
                }}
              >
                <GraduationCap size={17} />
                {registerLoading ? 'Creating account...' : 'Create Account'}
              </button>

              <p style={{ textAlign: 'center', marginTop: 22 }}>
                Already have an account?{' '}
                <button
                  type="button"
                  onClick={() => {
                    setShowRegister(false)
                    setRegisterError('')
                  }}
                  style={{
                    border: 'none',
                    background: 'none',
                    color: '#6D28D9',
                    fontWeight: 700,
                    cursor: 'pointer',
                    fontSize: 'inherit'
                  }}
                >
                  Login
                </button>
              </p>
            </form>
          )}
        </section>

        <footer>EduGlow · Learning, made brighter.</footer>
      </main>
    )
  }

  // Wait until admin access verification completes
  if (adminChecking) {
    return (
      <main className="page-shell">
        <p style={{ textAlign: 'center', padding: 80 }}>
          Checking your account access...
        </p>
      </main>
    )
  }

  // Admin dashboard
  if (isAdmin) {
    return <AdminPanel onLogout={handleLogout} />
  }

  // Student dashboard
  return (
    <main className="page-shell">
      <nav className="navbar">
        <a className="brand" href="/">
          <span className="brand-mark">
            <Sparkles size={19} />
          </span>
          <span>Edu<span>Glow</span></span>
        </a>

        <div className="nav-links">
          <a href="#classes">Classes</a>
          <a href="#features">Features</a>
        </div>

        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: 12
        }}>
          <span>{currentUser.name}</span>

          <button
            type="button"
            className="button button-secondary"
            onClick={handleLogout}
          >
            <LogOut size={16} /> Logout
          </button>
        </div>
      </nav>

      <div style={{ textAlign: 'center', padding: 10 }}>
        Backend Status: <strong>{backendStatus}</strong>
      </div>

      {/* HOME */}
      {!selectedClass ? (
        <>
          <section className="hero">
            <div className="hero-copy">
              <div className="eyebrow">
                A BRIGHTER WAY TO LEARN
              </div>

              <h1>
                Your learning journey <span>starts here.</span>
              </h1>

              <p>
                Tamil Nadu State Board learning, chapter notes,
                practice and multilingual doubt support.
              </p>

              <div className="hero-actions">
                <a
                  className="button button-primary"
                  href="#classes"
                >
                  Explore classes →
                </a>

                <a
                  className="button button-secondary"
                  href="#features"
                >
                  Discover EduGlow
                </a>
              </div>

              <div className="hero-note">
                ✓ Designed for Classes 1–12
              </div>
            </div>

            <div className="hero-art">
              <div className="study-card">
                <div className="study-card-top">
                  <BookOpen size={20} />
                  <span className="card-label">
                    YOUR STUDY SPACE
                  </span>
                </div>

                <h2>Learn at your pace.</h2>
                <p>Small steps. Big progress.</p>

                <strong>தமிழ் · English · Tanglish</strong>
              </div>
            </div>
          </section>

          <section className="classes-section" id="classes">
            <div className="section-heading">
              <div>
                <div className="eyebrow">PICK YOUR LEVEL</div>
                <h2>Every class has a place here.</h2>
              </div>

              <p>Choose your class to begin learning.</p>
            </div>

            {classLoading ? (
              <p>Loading classes...</p>
            ) : error ? (
              <p style={errorStyle}>{error}</p>
            ) : (
              <div className="class-grid">
                {classes.map(item => (
                  <button
                    className={`class-tile tone-${((item.class_id - 1) % 4) + 1}`}
                    key={item.class_id}
                    type="button"
                    onClick={() => openClass(item)}
                  >
                    <span className="class-number">
                      {String(item.class_id).padStart(2, '0')}
                    </span>

                    <span>{item.class_name}</span>
                    <span className="tile-arrow">↗</span>
                  </button>
                ))}
              </div>
            )}
          </section>

          <section className="features-section" id="features">
            <div className="eyebrow">MADE FOR YOUR GROWTH</div>
            <h2>Learning that moves with you.</h2>

            <div className="feature-grid">
              {features.map(({ icon: Icon, title, text }) => (
                <button
                  type="button"
                  className="feature-card"
                  key={title}
                  onClick={() => {
                    document.getElementById('classes')?.scrollIntoView({
                      behavior: 'smooth'
                    })
                  }}
                  style={{
                    border: '1px solid #e2e8f0',
                    textAlign: 'left',
                    cursor: 'pointer',
                    fontFamily: 'inherit',
                    color: 'inherit',
                    background: 'white',
                    width: '100%'
                  }}
                >
                  <div className="feature-icon">
                    <Icon size={22} />
                  </div>

                  <h3>{title}</h3>
                  <p>{text}</p>

                  <span style={{
                    color: '#6D28D9',
                    fontWeight: 600
                  }}>
                    Explore now →
                  </span>
                </button>
              ))}
            </div>
          </section>
        </>
      ) : (
        <section
          className="classes-section"
          style={{ minHeight: '65vh' }}
        >
          <button
            className="button button-secondary"
            type="button"
            onClick={goBack}
            style={{ marginBottom: 25 }}
          >
            <ArrowLeft size={17} /> Back
          </button>

          {/* SUBJECTS */}
          {!selectedSubject ? (
            <>
              <div className="eyebrow">YOUR LEARNING SPACE</div>

              <h2>
                {selectedClass.class_name} – Select Your Subject
              </h2>

              {subjectLoading ? (
                <p>Loading subjects...</p>
              ) : error ? (
                <p style={errorStyle}>{error}</p>
              ) : (
                <div className="feature-grid">
                  {subjects.map((subject, index) => {
                    const Icon =
                      subjectIcons[index % subjectIcons.length]

                    return (
                      <button
                        key={subject.subject_name}
                        type="button"
                        className="feature-card"
                        onClick={() => openSubject(subject)}
                      >
                        <div className="feature-icon">
                          <Icon size={22} />
                        </div>

                        <h3>{subject.subject_name}</h3>
                        <p>{subject.medium} Medium</p>
                        <ChevronRight />
                      </button>
                    )
                  })}
                </div>
              )}
            </>
          ) : !selectedChapter ? (
            <>
              <div className="eyebrow">
                CHAPTER-WISE LEARNING
              </div>

              <h2>
                {selectedClass.class_name} – {selectedSubject.subject_name}
              </h2>

              <p>
                {selectedSubject.medium} Medium · Select a chapter.
              </p>

              {chapterLoading ? (
                <p>Loading chapters...</p>
              ) : error ? (
                <p style={errorStyle}>{error}</p>
              ) : (
                <div style={{
                  display: 'grid',
                  gap: 14
                }}>
                  {chapters.map(chapter => (
                    <button
                      key={chapter.chapter_number}
                      type="button"
                      onClick={() => openChapter(chapter)}
                      style={chapterButtonStyle}
                    >
                      <strong>
                        {String(chapter.chapter_number).padStart(2, '0')}
                      </strong>

                      <span style={{ flex: 1 }}>
                        <b>{chapter.chapter_title}</b>

                        <small style={{ display: 'block' }}>
                          Chapter {chapter.chapter_number}
                        </small>
                      </span>

                      <ChevronRight />
                    </button>
                  ))}
                </div>
              )}
            </>
          ) : (
            <>
              <div className="eyebrow">YOUR STUDY SPACE</div>

              <h2>{selectedChapter.chapter_title}</h2>

              <p>
                {selectedClass.class_name} · {selectedSubject.subject_name}
                {' · '}Chapter {selectedChapter.chapter_number}
              </p>

              {/* QUICK ACTIONS */}
              <div
                className="feature-grid"
                style={{ margin: '25px 0' }}
              >
                <button
                  type="button"
                  className="feature-card"
                  onClick={startQuiz}
                  disabled={quizLoading}
                >
                  <div className="feature-icon">
                    <ClipboardList />
                  </div>

                  <h3>Practice Quiz</h3>
                  <p>Start Class 10 Mathematics Test 1.</p>

                  {quizLoading ? 'Starting...' : 'Start Quiz →'}
                </button>

                <button
                  type="button"
                  className="feature-card"
                  onClick={loadPerformance}
                  disabled={performanceLoading}
                >
                  <div className="feature-icon">
                    <BarChart3 />
                  </div>

                  <h3>My Performance</h3>
                  <p>View scores and learning progress.</p>

                  {performanceLoading
                    ? 'Loading...'
                    : 'View Dashboard →'}
                </button>

                <button
                  type="button"
                  className="feature-card"
                  onClick={loadQuizHistory}
                  disabled={quizLoading}
                >
                  <div className="feature-icon">
                    <History />
                  </div>

                  <h3>Quiz History</h3>
                  <p>Review your previous attempts.</p>
                  View History →
                </button>
              </div>

              {quizError && (
                <p style={errorStyle}>{quizError}</p>
              )}

              {/* QUIZ */}
              {quiz && !quizResult && (
                <section style={panelStyle}>
                  <h3>
                    <ClipboardList size={22} /> {quiz.title}
                  </h3>

                  <p>
                    Duration: {quiz.duration_minutes} minutes ·
                    Questions: {quiz.total_questions}
                  </p>

                  {quizQuestions.map((question, index) => (
                    <div
                      key={question.question_id}
                      style={{
                        padding: 18,
                        marginTop: 18,
                        border: '1px solid #e2e8f0',
                        borderRadius: 12
                      }}
                    >
                      <strong>
                        {index + 1}. {question.question}
                      </strong>

                      <div style={{
                        display: 'grid',
                        gap: 10,
                        marginTop: 14
                      }}>
                        {(question.options || []).map((option, optionIndex) => (
                          <label
                            key={optionIndex}
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              gap: 10,
                              padding: 12,
                              borderRadius: 9,
                              background:
                                quizAnswers[question.question_id] === option
                                  ? '#EDE9FE'
                                  : '#F8FAFC',
                              cursor: 'pointer'
                            }}
                          >
                            <input
                              type="radio"
                              name={question.question_id}
                              checked={
                                quizAnswers[question.question_id] === option
                              }
                              onChange={() => selectQuizAnswer(
                                question.question_id,
                                option
                              )}
                            />

                            {option}
                          </label>
                        ))}
                      </div>
                    </div>
                  ))}

                  <button
                    type="button"
                    className="button button-primary"
                    onClick={submitQuiz}
                    disabled={quizSubmitting}
                    style={{ marginTop: 20 }}
                  >
                    {quizSubmitting
                      ? 'Submitting...'
                      : 'Submit Quiz'}
                  </button>
                </section>
              )}

              {/* QUIZ RESULT */}
              {quizResult && (
                <section style={panelStyle}>
                  <h3>
                    <Trophy color="#6D28D9" /> Quiz Result
                  </h3>

                  <h2 style={{ color: '#6D28D9' }}>
                    {quizResult.percentage}%
                  </h2>

                  <p>
                    Score: {quizResult.score} / {quizResult.total_questions}
                  </p>

                  {(quizResult.answers || []).map((answer, index) => (
                    <div
                      key={answer.question_id || index}
                      style={{
                        padding: 15,
                        marginTop: 12,
                        border: '1px solid #e2e8f0',
                        borderRadius: 10
                      }}
                    >
                      <strong>
                        {answer.is_correct
                          ? <CheckCircle color="green" size={17} />
                          : <XCircle color="red" size={17} />}
                        {' '}{answer.question}
                      </strong>

                      <p>Your answer: {answer.selected_answer}</p>
                      <p>Correct answer: {answer.correct_answer}</p>
                      <p>{answer.explanation}</p>
                    </div>
                  ))}

                  <button
                    type="button"
                    className="button button-primary"
                    onClick={resetQuiz}
                  >
                    Continue Learning
                  </button>
                </section>
              )}

              {/* QUIZ HISTORY */}
              {showQuizHistory && (
                <section style={panelStyle}>
                  <h3>
                    <History /> Quiz History
                  </h3>

                  {quizHistory.length === 0 ? (
                    <p>No completed quiz attempts found.</p>
                  ) : (
                    quizHistory.map((item, index) => (
                      <div
                        key={
                          item.attempt_id ||
                          item._id ||
                          item.id ||
                          index
                        }
                        style={{
                          padding: 14,
                          borderBottom: '1px solid #e2e8f0'
                        }}
                      >
                        <strong>{item.subject}</strong>

                        <p>
                          Score: {item.score}/{item.total_questions}
                          {' · '} {item.percentage}%
                        </p>

                        <small>Status: {item.status}</small>
                      </div>
                    ))
                  )}
                </section>
              )}

              {/* PERFORMANCE DASHBOARD */}
              {performanceError && (
                <p style={errorStyle}>{performanceError}</p>
              )}

              {performance && (
                <section style={panelStyle}>
                  <h3>
                    <BarChart3 /> My Performance Dashboard
                  </h3>

                  <p>
                    Student: {performance.student?.name}
                  </p>

                  <div className="feature-grid">
                    <div className="feature-card">
                      <h3>Total Quizzes</h3>

                      <h2>
                        {performance.overall_performance?.total_quizzes ?? 0}
                      </h2>
                    </div>

                    <div className="feature-card">
                      <h3>Average Score</h3>

                      <h2>
                        {performance.overall_performance?.average_percentage ?? 0}%
                      </h2>
                    </div>

                    <div className="feature-card">
                      <h3>Highest Score</h3>

                      <h2>
                        {performance.overall_performance?.highest_percentage ?? 0}%
                      </h2>
                    </div>
                  </div>

                  <h3>Subject-wise Performance</h3>

                  {(performance.subject_wise_performance || []).map(
                    (item, index) => (
                      <div
                        key={item.subject || index}
                        style={{
                          padding: 14,
                          marginTop: 10,
                          background: '#F8FAFC',
                          borderRadius: 10
                        }}
                      >
                        <strong>{item.subject}</strong>

                        <p>
                          Average: {item.average_percentage ?? 0}%
                        </p>
                      </div>
                    )
                  )}

                  <h3 style={{ marginTop: 25 }}>
                    Recent Attempts
                  </h3>

                  {(performance.recent_attempts || []).map(
                    (item, index) => (
                      <div
                        key={item.attempt_id || index}
                        style={{
                          padding: 12,
                          borderBottom: '1px solid #e2e8f0'
                        }}
                      >
                        {item.subject}: {item.score}/{item.total_questions}
                        {' · '}{item.percentage}%
                      </div>
                    )
                  )}
                </section>
              )}

              {/* AI DOUBT ASSISTANT */}
              <section style={panelStyle}>
                <div style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  flexWrap: 'wrap',
                  gap: 12
                }}>
                  <h3>
                    <BrainCircuit color="#6D28D9" />
                    {' '}EduGlow AI Doubt Assistant
                  </h3>

                  <button
                    type="button"
                    className="button button-secondary"
                    onClick={resetDoubtChat}
                    disabled={doubtLoading}
                  >
                    <RefreshCw size={15} /> New Chat
                  </button>
                </div>

                <label>Answer Language</label>

                <select
                  value={doubtLanguage}
                  onChange={e => setDoubtLanguage(e.target.value)}
                  disabled={doubtLoading}
                  style={inputStyle}
                >
                  <option value="Tamil">தமிழ் (Tamil)</option>
                  <option value="English">English</option>
                  <option value="Tanglish">Tanglish</option>
                </select>

                <div style={{
                  marginTop: 18,
                  padding: 15,
                  minHeight: 120,
                  maxHeight: 400,
                  overflowY: 'auto',
                  background: '#F8FAFC',
                  borderRadius: 12
                }}>
                  {doubtMessages.length === 0 && (
                    <p style={{
                      textAlign: 'center',
                      color: '#64748b'
                    }}>
                      <MessageCircle size={30} />
                      <br />
                      Have a question? Ask EduGlow AI!
                    </p>
                  )}

                  {doubtMessages.map((message, index) => (
                    <div
                      key={index}
                      style={{
                        padding: 12,
                        marginBottom: 10,
                        borderRadius: 10,
                        background:
                          message.role === 'user'
                            ? '#EDE9FE'
                            : 'white',
                        border: '1px solid #e2e8f0',
                        whiteSpace: 'pre-wrap',
                        lineHeight: 1.8
                      }}
                    >
                      <strong>
                        {message.role === 'user'
                          ? 'You'
                          : 'EduGlow AI'}
                      </strong>

                      <p>{message.content}</p>
                    </div>
                  ))}

                  {doubtLoading && (
                    <p>EduGlow AI is thinking...</p>
                  )}
                </div>

                {doubtError && (
                  <p style={errorStyle}>{doubtError}</p>
                )}

                <form
                  onSubmit={handleAskDoubt}
                  style={{ marginTop: 15 }}
                >
                  <textarea
                    value={doubtQuestion}
                    onChange={e => setDoubtQuestion(e.target.value)}
                    placeholder="உங்கள் சந்தேகத்தை இங்கே கேளுங்கள்..."
                    rows={3}
                    minLength={2}
                    maxLength={2000}
                    required
                    disabled={doubtLoading}
                    style={inputStyle}
                  />

                  <button
                    type="submit"
                    className="button button-primary"
                    disabled={
                      doubtLoading ||
                      doubtQuestion.trim().length < 2
                    }
                  >
                    <Send size={17} />

                    {doubtLoading
                      ? 'Getting answer...'
                      : 'Ask EduGlow AI'}
                  </button>
                </form>
              </section>

              {/* STUDY NOTES */}
              <h3>
                <FileText size={20} /> Study Notes
              </h3>

              {materialLoading ? (
                <p>Loading study materials...</p>
              ) : studyMaterials.length > 0 ? (
                <div style={{
                  display: 'grid',
                  gap: 15
                }}>
                  {studyMaterials.map((material, index) => (
                    <article
                      key={material.material_id || index}
                      style={panelStyle}
                    >
                      <button
                        type="button"
                        onClick={() => toggleNote(index)}
                        style={plainButtonStyle}
                      >
                        <FileText color="#6D28D9" />

                        <strong>{material.title}</strong>

                        <span>
                          {expandedNotes[index]
                            ? 'Show less ↑'
                            : 'Read notes ↓'}
                        </span>
                      </button>

                      {expandedNotes[index] && (
                        <div style={{
                          marginTop: 18,
                          whiteSpace: 'pre-wrap',
                          lineHeight: 1.9
                        }}>
                          {material.content}
                        </div>
                      )}
                    </article>
                  ))}
                </div>
              ) : (
                <p>
                  No study notes available for this chapter yet.
                </p>
              )}

              {/* TEXTBOOK PDF */}
              <h3 style={{ marginTop: 30 }}>
                <BookOpen color="#6D28D9" /> Textbook PDFs
              </h3>

              {pdfLoading ? (
                <p>Loading PDF materials...</p>
              ) : (
                <>
                  {pdfError && (
                    <p style={errorStyle}>{pdfError}</p>
                  )}

                  {pdfMaterials.length > 0 ? (
                    <div style={{
                      display: 'grid',
                      gap: 15
                    }}>
                      {pdfMaterials.map((pdf, index) => (
                        <article
                          key={pdf.pdf_id || pdf._id || index}
                          style={panelStyle}
                        >
                          <strong>{pdf.title}</strong>
                          <p>{pdf.filename}</p>

                          <div style={{
                            display: 'flex',
                            gap: 10,
                            flexWrap: 'wrap'
                          }}>
                            <button
                              type="button"
                              className="button button-primary"
                              disabled={!!pdfActionLoading}
                              onClick={() => viewPDF(pdf)}
                            >
                              <ExternalLink size={16} />

                              {pdfActionLoading === `view-${pdf.pdf_id}`
                                ? 'Opening...'
                                : 'View PDF'}
                            </button>

                            <button
                              type="button"
                              className="button button-secondary"
                              disabled={!!pdfActionLoading}
                              onClick={() => downloadPDF(pdf)}
                            >
                              <Download size={16} />

                              {pdfActionLoading === `download-${pdf.pdf_id}`
                                ? 'Downloading...'
                                : 'Download'}
                            </button>
                          </div>
                        </article>
                      ))}
                    </div>
                  ) : (
                    <div style={panelStyle}>
                      <FileText size={35} />
                      <h3>No PDFs available</h3>

                      <p>
                        Textbook PDFs will appear here once uploaded by the admin.
                      </p>
                    </div>
                  )}
                </>
              )}
            </>
          )}
        </section>
      )}

      <footer>
        <span className="brand">
          <Sparkles size={16} /> EduGlow
        </span>

        <span>Learning, made brighter.</span>
      </footer>
    </main>
  )
}

const inputStyle = {
  display: 'block',
  width: '100%',
  boxSizing: 'border-box',
  padding: 13,
  margin: '8px 0 18px',
  border: '1px solid #cbd5e1',
  borderRadius: 10,
  fontSize: 15,
  fontFamily: 'inherit'
}

const errorStyle = {
  color: '#dc2626',
  background: '#fef2f2',
  padding: 12,
  borderRadius: 9
}

const panelStyle = {
  padding: 22,
  margin: '20px 0',
  border: '1px solid #e2e8f0',
  borderRadius: 16,
  background: 'white',
  boxShadow: '0 4px 16px rgba(23,37,84,0.04)'
}

const chapterButtonStyle = {
  display: 'flex',
  alignItems: 'center',
  gap: 16,
  width: '100%',
  padding: 20,
  border: '1px solid #e2e8f0',
  borderRadius: 14,
  background: 'white',
  cursor: 'pointer',
  textAlign: 'left',
  fontFamily: 'inherit'
}

const plainButtonStyle = {
  display: 'flex',
  alignItems: 'center',
  gap: 12,
  width: '100%',
  border: 'none',
  background: 'transparent',
  cursor: 'pointer',
  textAlign: 'left',
  fontFamily: 'inherit'
}