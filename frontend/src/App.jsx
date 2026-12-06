import { useEffect, useState } from 'react'
import {
  BookOpen, BrainCircuit, GraduationCap, Sparkles,
  ArrowLeft, Calculator, FlaskConical, Globe,
  Languages, BookText, ChevronRight, FileText,
  Download, ExternalLink, BookMarked, LogIn,
  LogOut, Mail, Lock
} from 'lucide-react'

import API from './api'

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
  Calculator,
  FlaskConical,
  Globe,
  Languages,
  BookText
]

// Read API errors, including Blob responses
const getPdfErrorMessage = async (err) => {
  const data = err.response?.data

  if (data instanceof Blob) {
    try {
      const errorText = await data.text()

      try {
        const errorJson = JSON.parse(errorText)
        return errorJson.detail || errorJson.message || errorText
      } catch {
        return errorText || 'Unable to read PDF response.'
      }
    } catch {
      return 'Unable to read the server error response.'
    }
  }

  return (
    data?.detail ||
    data?.message ||
    err.message ||
    'Unable to process PDF. Please try again.'
  )
}

export default function App() {
  const [backendStatus, setBackendStatus] = useState('Checking...')

  const [currentUser, setCurrentUser] = useState(null)
  const [authChecking, setAuthChecking] = useState(true)
  const [loginEmail, setLoginEmail] = useState('')
  const [loginPassword, setLoginPassword] = useState('')
  const [loginLoading, setLoginLoading] = useState(false)
  const [loginError, setLoginError] = useState('')

  const [classes, setClasses] = useState([])
  const [selectedClass, setSelectedClass] = useState(null)
  const [subjects, setSubjects] = useState([])
  const [selectedSubject, setSelectedSubject] = useState(null)
  const [chapters, setChapters] = useState([])
  const [selectedChapter, setSelectedChapter] = useState(null)

  const [studyMaterials, setStudyMaterials] = useState([])
  const [pdfMaterials, setPdfMaterials] = useState([])
  const [expandedNotes, setExpandedNotes] = useState({})
  const [pdfLoading, setPdfLoading] = useState(false)
  const [pdfError, setPdfError] = useState('')
  const [pdfActionLoading, setPdfActionLoading] = useState('')

  const [classLoading, setClassLoading] = useState(false)
  const [subjectLoading, setSubjectLoading] = useState(false)
  const [chapterLoading, setChapterLoading] = useState(false)
  const [materialLoading, setMaterialLoading] = useState(false)

  const [error, setError] = useState('')

  const medium = 'Tamil'

  useEffect(() => {
    API.get('/health')
      .then(() => setBackendStatus('Connected'))
      .catch((err) => {
        console.error('Backend health error:', err)
        setBackendStatus('Connection failed')
      })
  }, [])

  useEffect(() => {
    const checkLogin = async () => {
      const token = localStorage.getItem('eduglow_token')

      if (!token) {
        setAuthChecking(false)
        return
      }

      try {
        const response = await API.get('/auth/me')
        setCurrentUser(response.data)
      } catch (err) {
        console.error('Login verification failed:', err)
        localStorage.removeItem('eduglow_token')
        setCurrentUser(null)
      } finally {
        setAuthChecking(false)
      }
    }

    checkLogin()
  }, [])

  useEffect(() => {
    if (!currentUser) {
      setClasses([])
      setClassLoading(false)
      return
    }

    const loadClasses = async () => {
      setClassLoading(true)
      setError('')

      try {
        const response = await API.get('/academic/classes')
        console.log('CLASSES API RESPONSE:', response.data)

        setClasses(response.data.classes || [])
      } catch (err) {
        console.error('Classes API error:', err)
        setError(
          err.response?.data?.detail ||
          'Unable to load classes.'
        )
      } finally {
        setClassLoading(false)
      }
    }

    loadClasses()
  }, [currentUser])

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

      setCurrentUser(profile.data)
      setLoginPassword('')
      setSelectedClass(null)
      setSelectedSubject(null)
      setSelectedChapter(null)
    } catch (err) {
      console.error('Login error:', err)
      localStorage.removeItem('eduglow_token')

      setLoginError(
        err.response?.data?.detail ||
        'Login failed. Please check your email and password.'
      )
    } finally {
      setLoginLoading(false)
    }
  }

  const handleLogout = () => {
    localStorage.removeItem('eduglow_token')

    setCurrentUser(null)
    setSelectedClass(null)
    setSelectedSubject(null)
    setSelectedChapter(null)

    setSubjects([])
    setChapters([])
    setStudyMaterials([])
    setPdfMaterials([])
    setExpandedNotes({})
    setError('')
    setPdfError('')
    setLoginError('')
  }

  // Open selected class and load its subjects
  const openClass = async (classItem) => {
    console.log('CLASS CLICKED - openClass called:', classItem)

    if (!classItem || !classItem.class_id) {
      console.error('Invalid class data:', classItem)
      setError('Invalid class selected. Please try again.')
      return
    }

    setSelectedClass(classItem)
    setSelectedSubject(null)
    setSelectedChapter(null)

    setSubjects([])
    setChapters([])
    setStudyMaterials([])
    setPdfMaterials([])
    setExpandedNotes({})
    setError('')
    setSubjectLoading(true)

    try {
      const url = `/academic/classes/${classItem.class_id}/subjects`

      console.log('SUBJECTS API REQUEST:', url)
      console.log('SELECTED MEDIUM:', medium)

      const response = await API.get(url, {
        params: { medium }
      })

      console.log('SUBJECTS API RESPONSE:', response.data)

      setSubjects(response.data.subjects || [])
    } catch (err) {
      console.error('Subjects API error:', err)

      setError(
        err.response?.data?.detail ||
        err.message ||
        'Unable to load subjects. Please try again.'
      )
    } finally {
      setSubjectLoading(false)
    }
  }

  const openSubject = async (subject) => {
    setSelectedSubject(subject)
    setSelectedChapter(null)

    setChapters([])
    setStudyMaterials([])
    setPdfMaterials([])
    setExpandedNotes({})
    setError('')
    setChapterLoading(true)

    try {
      const response = await API.get(
        `/academic/classes/${selectedClass.class_id}/subjects/${encodeURIComponent(subject.subject_name)}/chapters`,
        {
          params: { medium: subject.medium }
        }
      )

      console.log('CHAPTERS API RESPONSE:', response.data)

      setChapters(response.data.chapters || [])
    } catch (err) {
      console.error('Chapters API error:', err)

      setError(
        err.response?.data?.detail ||
        'Unable to load chapters. Please try again.'
      )
    } finally {
      setChapterLoading(false)
    }
  }
    // Open chapter and fetch notes + PDFs
  const openChapter = async (chapter) => {
    setSelectedChapter(chapter)

    setStudyMaterials([])
    setPdfMaterials([])
    setExpandedNotes({})
    setError('')
    setPdfError('')

    setMaterialLoading(true)
    setPdfLoading(true)

    const commonParams = {
      class_id: selectedClass.class_id,
      subject_name: selectedSubject.subject_name,
      chapter_number: chapter.chapter_number,
      medium: selectedSubject.medium
    }

    const [notesResult, pdfResult] = await Promise.allSettled([
      API.get('/study-materials/', {
        params: commonParams
      }),
      API.get('/pdf-materials/', {
        params: commonParams
      })
    ])

    if (notesResult.status === 'fulfilled') {
      setStudyMaterials(
        notesResult.value.data.materials || []
      )
    } else {
      console.error('Study materials API error:', notesResult.reason)

      setError(
        notesResult.reason.response?.data?.detail ||
        'Unable to load study notes.'
      )
    }

    if (pdfResult.status === 'fulfilled') {
      const pdfData = pdfResult.value.data

      console.log('PDF API RESPONSE:', pdfData)

      const receivedPDFs = Array.isArray(pdfData.materials)
        ? pdfData.materials
        : []

      setPdfMaterials(receivedPDFs)

      if (receivedPDFs.length === 0) {
        setPdfError('No PDF files found for this chapter.')
      }
    } else {
      console.error('PDF API ERROR:', pdfResult.reason)

      setPdfMaterials([])

      setPdfError(
        pdfResult.reason.response?.data?.detail ||
        pdfResult.reason.message ||
        'Unable to load PDF materials.'
      )
    }

    setMaterialLoading(false)
    setPdfLoading(false)
  }

  const toggleNote = (index) => {
    setExpandedNotes((previous) => ({
      ...previous,
      [index]: !previous[index]
    }))
  }

  // View PDF in a new browser tab
  const viewPDF = async (pdf) => {
    const pdfWindow = window.open('about:blank', '_blank')

    if (!pdfWindow) {
      setPdfError(
        'Please allow pop-ups in your browser to view the PDF.'
      )
      return
    }

    setPdfActionLoading(`view-${pdf.pdf_id}`)
    setPdfError('')

    try {
      const response = await API.get(pdf.download_url, {
        responseType: 'blob',
        headers: {
          Accept: 'application/pdf'
        }
      })

      const contentType = response.headers['content-type'] || ''

      if (!contentType.toLowerCase().includes('application/pdf')) {
        const responseText = await response.data.text().catch(() => '')

        throw new Error(
          responseText || `Server returned ${contentType || 'an unknown file type'}.`
        )
      }

      const pdfBlob = response.data instanceof Blob
        ? response.data
        : new Blob([response.data], {
            type: 'application/pdf'
          })

      if (pdfBlob.size === 0) {
        throw new Error('The PDF file is empty.')
      }

      const pdfUrl = URL.createObjectURL(pdfBlob)

      pdfWindow.location.replace(pdfUrl)

      // Keep URL alive while the browser PDF viewer is using it.
      // Do not revoke immediately.
    } catch (err) {
      console.error('PDF view error:', {
        message: err.message,
        status: err.response?.status,
        url: pdf.download_url,
        response: err.response?.data
      })

      if (!pdfWindow.closed) {
        pdfWindow.close()
      }

      setPdfError(await getPdfErrorMessage(err))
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
        headers: {
          Accept: 'application/pdf'
        }
      })

      const contentType = response.headers['content-type'] || ''

      if (!contentType.toLowerCase().includes('application/pdf')) {
        const responseText = await response.data.text().catch(() => '')

        throw new Error(
          responseText || `Server returned ${contentType || 'an unknown file type'}.`
        )
      }

      const pdfBlob = response.data instanceof Blob
        ? response.data
        : new Blob([response.data], {
            type: 'application/pdf'
          })

      if (pdfBlob.size === 0) {
        throw new Error('The PDF file is empty.')
      }

      const pdfUrl = URL.createObjectURL(pdfBlob)
      const link = document.createElement('a')

      link.href = pdfUrl
      link.download = pdf.filename || `${pdf.title}.pdf`

      document.body.appendChild(link)
      link.click()
      link.remove()

      setTimeout(() => {
        URL.revokeObjectURL(pdfUrl)
      }, 60000)

    } catch (err) {
      console.error('PDF download error:', {
        message: err.message,
        status: err.response?.status,
        url: pdf.download_url,
        response: err.response?.data
      })

      setPdfError(await getPdfErrorMessage(err))
    } finally {
      setPdfActionLoading('')
    }
  }

  const goBack = () => {
    if (selectedChapter) {
      setSelectedChapter(null)
      setStudyMaterials([])
      setPdfMaterials([])
      setExpandedNotes({})
      setPdfError('')
    } else if (selectedSubject) {
      setSelectedSubject(null)
      setChapters([])
    } else if (selectedClass) {
      setSelectedClass(null)
      setSubjects([])
    }

    setError('')
  }

  if (authChecking) {
    return (
      <main className="page-shell">
        <div style={{
          minHeight: '70vh',
          display: 'grid',
          placeItems: 'center',
          color: '#172554'
        }}>
          Checking your login...
        </div>
      </main>
    )
  }

  if (!currentUser) {
    return (
      <main className="page-shell">
        <nav className="navbar">
          <a className="brand" href="/" aria-label="EduGlow home">
            <span className="brand-mark">
              <Sparkles size={19} />
            </span>
            <span>Edu<span>Glow</span></span>
          </a>

          <span style={{ color: '#64748b', fontSize: '14px' }}>
            Student Learning Platform
          </span>
        </nav>

        <section style={{
          minHeight: '75vh',
          display: 'grid',
          placeItems: 'center',
          padding: '30px 18px'
        }}>
          <form
            onSubmit={handleLogin}
            style={{
              width: '100%',
              maxWidth: '430px',
              padding: '35px',
              borderRadius: '22px',
              background: 'white',
              border: '1px solid #e2e8f0',
              boxShadow: '0 12px 35px rgba(23,37,84,0.08)'
            }}
          >
            <div style={{
              width: '58px',
              height: '58px',
              borderRadius: '16px',
              background: '#EDE9FE',
              color: '#6D28D9',
              display: 'grid',
              placeItems: 'center',
              marginBottom: '22px'
            }}>
              <LogIn size={27} />
            </div>

            <div className="eyebrow">WELCOME BACK</div>

            <h2 style={{
              color: '#172554',
              margin: '10px 0'
            }}>
              Login to EduGlow
            </h2>

            <p style={{
              color: '#64748b',
              marginBottom: '28px',
              lineHeight: 1.6
            }}>
              Sign in to continue your learning journey.
            </p>

            <label style={{
              display: 'block',
              color: '#334155',
              fontWeight: 600,
              marginBottom: '8px'
            }}>
              Email address
            </label>

            <div style={{ position: 'relative', marginBottom: '20px' }}>
              <Mail
                size={18}
                style={{
                  position: 'absolute',
                  left: '13px',
                  top: '14px',
                  color: '#94a3b8'
                }}
              />

              <input
                type="email"
                required
                value={loginEmail}
                onChange={(event) => setLoginEmail(event.target.value)}
                placeholder="Enter your email"
                autoComplete="email"
                style={{
                  width: '100%',
                  boxSizing: 'border-box',
                  padding: '13px 14px 13px 42px',
                  border: '1px solid #cbd5e1',
                  borderRadius: '10px',
                  fontSize: '15px',
                  outlineColor: '#6D28D9'
                }}
              />
            </div>

            <label style={{
              display: 'block',
              color: '#334155',
              fontWeight: 600,
              marginBottom: '8px'
            }}>
              Password
            </label>

            <div style={{ position: 'relative', marginBottom: '20px' }}>
              <Lock
                size={18}
                style={{
                  position: 'absolute',
                  left: '13px',
                  top: '14px',
                  color: '#94a3b8'
                }}
              />

              <input
                type="password"
                required
                value={loginPassword}
                onChange={(event) => setLoginPassword(event.target.value)}
                placeholder="Enter your password"
                autoComplete="current-password"
                style={{
                  width: '100%',
                  boxSizing: 'border-box',
                  padding: '13px 14px 13px 42px',
                  border: '1px solid #cbd5e1',
                  borderRadius: '10px',
                  fontSize: '15px',
                  outlineColor: '#6D28D9'
                }}
              />
            </div>

            {loginError && (
              <p style={{
                color: '#dc2626',
                background: '#fef2f2',
                padding: '12px',
                borderRadius: '9px',
                fontSize: '14px'
              }}>
                {loginError}
              </p>
            )}

            <button
              type="submit"
              disabled={loginLoading}
              className="button button-primary"
              style={{
                width: '100%',
                justifyContent: 'center',
                marginTop: '8px',
                opacity: loginLoading ? 0.7 : 1,
                cursor: loginLoading ? 'wait' : 'pointer'
              }}
            >
              {loginLoading ? 'Signing in...' : 'Login to EduGlow'}
              {!loginLoading && <ChevronRight size={18} />}
            </button>

            <p style={{
              textAlign: 'center',
              color: '#64748b',
              fontSize: '13px',
              marginTop: '22px'
            }}>
              Use your registered EduGlow student account.
            </p>
          </form>
        </section>

        <footer>
          <span>EduGlow · Learning, made brighter.</span>
        </footer>
      </main>
    )
  }
    return (
    <main className="page-shell">
      <nav className="navbar">
        <a className="brand" href="/" aria-label="EduGlow home">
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
          gap: '12px'
        }}>
          <span style={{
            color: '#64748b',
            fontSize: '13px'
          }}>
            {currentUser.name}
          </span>

          <button
            type="button"
            onClick={handleLogout}
            className="button button-secondary"
            style={{ cursor: 'pointer' }}
          >
            <LogOut size={16} />
            Logout
          </button>
        </div>
      </nav>

      <div style={{
        textAlign: 'center',
        padding: '10px',
        fontSize: '14px'
      }}>
        Backend Status: <strong>{backendStatus}</strong>
      </div>

      {!selectedClass ? (
        <>
          <section className="hero">
            <div className="hero-copy">
              <div className="eyebrow">
                <span className="eyebrow-dot" />
                A brighter way to learn
              </div>

              <h1>
                Your learning journey <span>starts here.</span>
              </h1>

              <p>
                One welcoming place for Tamil Nadu State Board learning,
                chapter notes, practice and multilingual doubt support.
              </p>

              <div className="hero-actions">
                <a className="button button-primary" href="#classes">
                  Explore classes <span>→</span>
                </a>

                <a className="button button-secondary" href="#features">
                  Discover EduGlow
                </a>
              </div>

              <div className="hero-note">
                <span className="note-check">✓</span>
                Designed for Classes 1–12
              </div>
            </div>

            <div className="hero-art" aria-label="Learning illustration">
              <div className="orb orb-one" />
              <div className="orb orb-two" />

              <div className="study-card">
                <div className="study-card-top">
                  <span className="mini-icon">
                    <BookOpen size={18} />
                  </span>
                  <span className="card-label">YOUR STUDY SPACE</span>
                  <span className="sparkle">✦</span>
                </div>

                <div className="study-title">
                  Learn at your pace.
                </div>

                <div className="study-subtitle">
                  Small steps. Big progress.
                </div>

                <div className="progress-label">
                  <span>Learning journey</span>
                  <strong>Getting started</strong>
                </div>

                <div className="progress-track">
                  <span />
                </div>

                <div className="study-bottom">
                  <span className="avatar-stack">
                    <i>அ</i>
                    <i>✦</i>
                    <i>∑</i>
                  </span>
                  <span>Curiosity looks good on you.</span>
                </div>
              </div>

              <div className="floating-chip chip-top">
                ✦ Learn something new
              </div>

              <div className="floating-chip chip-bottom">
                தமிழ் · English · Tanglish
              </div>
            </div>
          </section>

          <section className="classes-section" id="classes">
            <div className="section-heading">
              <div>
                <div className="eyebrow">PICK YOUR LEVEL</div>
                <h2>Every class has a place here.</h2>
              </div>

              <p>
                Choose your class to begin exploring your learning space.
              </p>
            </div>

            {classLoading ? (
              <p className="scaffold-note">Loading classes...</p>
            ) : error ? (
              <p className="scaffold-note">{error}</p>
            ) : (
              <div className="class-grid">
                {classes.map((item) => (
                  <button
                    className={`class-tile tone-${((item.class_id - 1) % 4) + 1}`}
                    key={item.class_id}
                    type="button"
                    onClick={() => {
                      console.log('CLASS TILE BUTTON CLICKED:', item)
                      openClass(item)
                    }}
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
                <article className="feature-card" key={title}>
                  <div className="feature-icon">
                    <Icon size={22} />
                  </div>
                  <h3>{title}</h3>
                  <p>{text}</p>
                </article>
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
            style={{
              marginBottom: '28px',
              cursor: 'pointer'
            }}
          >
            <ArrowLeft size={17} />
            Back
          </button>

          {!selectedSubject ? (
            <>
              <div className="eyebrow">YOUR LEARNING SPACE</div>

              <h2>
                {selectedClass.class_name} – Select Your Subject
              </h2>

              <p style={{ color: '#64748b', marginBottom: '28px' }}>
                Choose a subject to continue learning.
              </p>

              {subjectLoading ? (
                <p className="scaffold-note">Loading subjects...</p>
              ) : error ? (
                <p className="scaffold-note">{error}</p>
              ) : subjects.length > 0 ? (
                <div className="feature-grid">
                  {subjects.map((subject, index) => {
                    const Icon = subjectIcons[index % subjectIcons.length]

                    return (
                      <button
                        className="feature-card"
                        key={`${subject.subject_name}-${subject.medium}`}
                        type="button"
                        onClick={() => openSubject(subject)}
                        style={{
                          border: '1px solid #e2e8f0',
                          textAlign: 'left',
                          cursor: 'pointer',
                          fontFamily: 'inherit',
                          color: 'inherit',
                          background: 'white'
                        }}
                      >
                        <div className="feature-icon">
                          <Icon size={22} />
                        </div>

                        <h3>{subject.subject_name}</h3>
                        <p>{subject.medium} Medium</p>
                        <ChevronRight size={18} />
                      </button>
                    )
                  })}
                </div>
              ) : (
                <p className="scaffold-note">
                  No subjects available for this class yet.
                </p>
              )}
            </>
          ) : !selectedChapter ? (
            <>
              <div className="eyebrow">CHAPTER-WISE LEARNING</div>

              <h2>
                {selectedClass.class_name} – {selectedSubject.subject_name}
              </h2>

              <p style={{ color: '#64748b', marginBottom: '28px' }}>
                {selectedSubject.medium} Medium · Select a chapter to begin.
              </p>

              {chapterLoading ? (
                <p className="scaffold-note">Loading chapters...</p>
              ) : error ? (
                <p className="scaffold-note">{error}</p>
              ) : chapters.length > 0 ? (
                <div style={{ display: 'grid', gap: '14px' }}>
                  {chapters.map((chapter) => (
                    <button
                      key={`${chapter.chapter_number}-${chapter.chapter_title}`}
                      type="button"
                      onClick={() => openChapter(chapter)}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '16px',
                        width: '100%',
                        padding: '20px',
                        border: '1px solid #e2e8f0',
                        borderRadius: '14px',
                        background: 'white',
                        cursor: 'pointer',
                        textAlign: 'left',
                        fontFamily: 'inherit'
                      }}
                    >
                      <span style={{
                        background: '#EDE9FE',
                        color: '#6D28D9',
                        borderRadius: '12px',
                        padding: '12px',
                        fontWeight: 700
                      }}>
                        {String(chapter.chapter_number).padStart(2, '0')}
                      </span>

                      <span style={{ flex: 1 }}>
                        <strong style={{
                          display: 'block',
                          color: '#172554'
                        }}>
                          {chapter.chapter_title}
                        </strong>

                        <small style={{ color: '#64748b' }}>
                          Chapter {chapter.chapter_number}
                        </small>
                      </span>

                      <ChevronRight size={20} />
                    </button>
                  ))}
                </div>
              ) : (
                <p className="scaffold-note">
                  No chapters available for this subject yet.
                </p>
              )}
            </>
          ) : (
            <div>
              <div className="eyebrow">YOUR STUDY SPACE</div>

              <h2>{selectedChapter.chapter_title}</h2>

              <p style={{ color: '#64748b', marginBottom: '8px' }}>
                {selectedClass.class_name} · {selectedSubject.subject_name} · {selectedSubject.medium} Medium
              </p>

              <p style={{ color: '#64748b', marginBottom: '28px' }}>
                Chapter {selectedChapter.chapter_number}
              </p>

              <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: '12px',
                padding: '18px',
                borderRadius: '14px',
                background: '#EDE9FE',
                marginBottom: '24px'
              }}>
                <BookMarked size={25} color="#6D28D9" />

                <div>
                  <strong style={{ color: '#172554' }}>
                    Chapter Study Materials
                  </strong>

                  <p style={{
                    margin: '4px 0 0',
                    color: '#64748b',
                    fontSize: '14px'
                  }}>
                    Read your notes and access available textbook PDFs.
                  </p>
                </div>
              </div>

              {/* Study Notes */}
              <h3 style={{ color: '#172554', marginBottom: '16px' }}>
                <FileText
                  size={20}
                  style={{ verticalAlign: 'middle', marginRight: '8px' }}
                />
                Study Notes
              </h3>

              {materialLoading ? (
                <p className="scaffold-note">
                  Loading study materials...
                </p>
              ) : (
                <>
                  {error && (
                    <p className="scaffold-note">{error}</p>
                  )}

                  {studyMaterials.length > 0 ? (
                    <div style={{
                      display: 'grid',
                      gap: '18px',
                      marginBottom: '32px'
                    }}>
                      {studyMaterials.map((material, index) => {
                        const isExpanded = !!expandedNotes[index]

                        return (
                          <article
                            key={material.material_id || `${material.title}-${index}`}
                            style={{
                              padding: '22px',
                              border: '1px solid #e2e8f0',
                              borderRadius: '16px',
                              background: 'white',
                              boxShadow: '0 4px 16px rgba(23,37,84,0.04)'
                            }}
                          >
                            <button
                              type="button"
                              onClick={() => toggleNote(index)}
                              aria-expanded={isExpanded}
                              style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: '12px',
                                width: '100%',
                                border: 'none',
                                background: 'transparent',
                                cursor: 'pointer',
                                textAlign: 'left',
                                fontFamily: 'inherit',
                                padding: 0
                              }}
                            >
                              <FileText size={23} color="#6D28D9" />

                              <strong style={{
                                flex: 1,
                                color: '#172554',
                                fontSize: '17px'
                              }}>
                                {material.title}
                              </strong>

                              <span style={{
                                color: '#6D28D9',
                                fontWeight: 600,
                                fontSize: '14px',
                                whiteSpace: 'nowrap'
                              }}>
                                {isExpanded ? 'Show less ↑' : 'Read notes ↓'}
                              </span>
                            </button>

                            {isExpanded && (
                              <div style={{
                                marginTop: '20px',
                                color: '#475569',
                                lineHeight: 1.9,
                                whiteSpace: 'pre-wrap',
                                overflowWrap: 'anywhere',
                                borderTop: '1px solid #e2e8f0',
                                paddingTop: '18px'
                              }}>
                                {material.content}
                              </div>
                            )}
                          </article>
                        )
                      })}
                    </div>
                  ) : (
                    <p className="scaffold-note" style={{ marginBottom: '32px' }}>
                      No study notes available for this chapter yet.
                    </p>
                  )}
                </>
              )}

              {/* Textbook PDFs */}
              <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: '12px',
                margin: '28px 0 16px'
              }}>
                <BookOpen size={22} color="#6D28D9" />

                <h3 style={{
                  color: '#172554',
                  margin: 0
                }}>
                  Textbook PDFs
                </h3>
              </div>

              {pdfLoading ? (
                <p className="scaffold-note">
                  Loading PDF materials...
                </p>
              ) : (
                <>
                  {pdfError && (
                    <p style={{
                      color: '#dc2626',
                      background: '#fef2f2',
                      padding: '12px',
                      borderRadius: '9px'
                    }}>
                      {pdfError}
                    </p>
                  )}

                  {pdfMaterials.length > 0 ? (
                    <div style={{
                      display: 'grid',
                      gap: '16px'
                    }}>
                      {pdfMaterials.map((pdf) => (
                        <article
                          key={pdf.pdf_id}
                          style={{
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'space-between',
                            gap: '16px',
                            flexWrap: 'wrap',
                            padding: '20px',
                            border: '1px solid #e2e8f0',
                            borderRadius: '16px',
                            background: 'white',
                            boxShadow: '0 4px 16px rgba(23,37,84,0.04)'
                          }}
                        >
                          <div style={{
                            display: 'flex',
                            alignItems: 'center',
                            gap: '14px',
                            flex: 1,
                            minWidth: '200px'
                          }}>
                            <div style={{
                              width: '48px',
                              height: '48px',
                              display: 'grid',
                              placeItems: 'center',
                              borderRadius: '12px',
                              background: '#FEE2E2',
                              color: '#DC2626'
                            }}>
                              <FileText size={25} />
                            </div>

                            <div>
                              <strong style={{
                                display: 'block',
                                color: '#172554'
                              }}>
                                {pdf.title}
                              </strong>

                              <small style={{
                                color: '#64748b'
                              }}>
                                {pdf.filename} · {(
                                  pdf.file_size / (1024 * 1024)
                                ).toFixed(2)} MB
                              </small>
                            </div>
                          </div>

                          <div style={{
                            display: 'flex',
                            gap: '10px',
                            flexWrap: 'wrap'
                          }}>
                            <button
                              type="button"
                              className="button button-primary"
                              disabled={!!pdfActionLoading}
                              onClick={() => viewPDF(pdf)}
                              style={{
                                cursor: pdfActionLoading ? 'wait' : 'pointer',
                                opacity: pdfActionLoading ? 0.6 : 1
                              }}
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
                              style={{
                                cursor: pdfActionLoading ? 'wait' : 'pointer',
                                opacity: pdfActionLoading ? 0.6 : 1
                              }}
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
                    <div style={{
                      textAlign: 'center',
                      padding: '35px 20px',
                      border: '1px dashed #cbd5e1',
                      borderRadius: '16px',
                      background: '#f8fafc'
                    }}>
                      <FileText size={36} color="#94a3b8" />

                      <h3 style={{
                        color: '#172554',
                        marginBottom: '8px'
                      }}>
                        No PDFs available
                      </h3>

                      <p style={{
                        color: '#64748b',
                        margin: 0
                      }}>
                        Textbook PDFs for this chapter will appear here once uploaded by the admin.
                      </p>
                    </div>
                  )}
                </>
              )}
            </div>
          )}
        </section>
      )}

      <footer>
        <a className="brand" href="/">
          <span className="brand-mark">
            <Sparkles size={16} />
          </span>

          <span>Edu<span>Glow</span></span>
        </a>

        <span>Learning, made brighter.</span>
      </footer>
    </main>
  )
}