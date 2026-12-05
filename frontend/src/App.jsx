import { BookOpen, BrainCircuit, GraduationCap, Sparkles } from 'lucide-react'

const features = [
  { icon: BookOpen, title: 'Chapter-wise learning', text: 'Organised study resources for Classes 1–12.' },
  { icon: BrainCircuit, title: 'Multilingual AI tutor', text: 'Ask doubts in Tamil, English or Tanglish.' },
  { icon: GraduationCap, title: 'Practice & progress', text: 'Quizzes and learning progress in one place.' }
]

export default function App() {
  return (
    <main className="page-shell">
      <nav className="navbar">
        <a className="brand" href="/" aria-label="EduGlow home">
          <span className="brand-mark"><Sparkles size={19} /></span>
          <span>Edu<span>Glow</span></span>
        </a>
        <div className="nav-links">
          <a href="#classes">Classes</a>
          <a href="#features">Features</a>
        </div>
        <a className="nav-cta" href="#classes">Get started</a>
      </nav>

      <section className="hero">
        <div className="hero-copy">
          <div className="eyebrow"><span className="eyebrow-dot" /> A brighter way to learn</div>
          <h1>Your learning journey <span>starts here.</span></h1>
          <p>One welcoming place for Tamil Nadu State Board learning, chapter notes, practice and multilingual doubt support.</p>
          <div className="hero-actions">
            <a className="button button-primary" href="#classes">Explore classes <span>→</span></a>
            <a className="button button-secondary" href="#features">Discover EduGlow</a>
          </div>
          <div className="hero-note"><span className="note-check">✓</span> Designed for Classes 1–12</div>
        </div>
        <div className="hero-art" aria-label="Learning illustration">
          <div className="orb orb-one" />
          <div className="orb orb-two" />
          <div className="study-card">
            <div className="study-card-top"><span className="mini-icon"><BookOpen size={18}/></span><span className="card-label">YOUR STUDY SPACE</span><span className="sparkle">✦</span></div>
            <div className="study-title">Learn at your pace.</div>
            <div className="study-subtitle">Small steps. Big progress.</div>
            <div className="progress-label"><span>Learning journey</span><strong>Getting started</strong></div>
            <div className="progress-track"><span /></div>
            <div className="study-bottom"><span className="avatar-stack"><i>அ</i><i>✦</i><i>∑</i></span><span>Curiosity looks good on you.</span></div>
          </div>
          <div className="floating-chip chip-top">✦ Learn something new</div>
          <div className="floating-chip chip-bottom">தமிழ் · English · Tanglish</div>
        </div>
      </section>

      <section className="classes-section" id="classes">
        <div className="section-heading">
          <div><div className="eyebrow">PICK YOUR LEVEL</div><h2>Every class has a place here.</h2></div>
          <p>Choose your class to begin exploring your learning space.</p>
        </div>
        <div className="class-grid">
          {Array.from({ length: 12 }, (_, i) => (
            <button className={`class-tile tone-${(i % 4) + 1}`} key={i} type="button" title={`Class ${i + 1}`}>
              <span className="class-number">{String(i + 1).padStart(2, '0')}</span>
              <span>Class {i + 1}</span><span className="tile-arrow">↗</span>
            </button>
          ))}
        </div>
        <p className="scaffold-note">Class selection is currently a visual scaffold. Syllabus-linked class dashboards will be added in later phases.</p>
      </section>

      <section className="features-section" id="features">
        <div className="eyebrow">MADE FOR YOUR GROWTH</div>
        <h2>Learning that moves with you.</h2>
        <div className="feature-grid">
          {features.map(({ icon: Icon, title, text }) => (
            <article className="feature-card" key={title}>
              <div className="feature-icon"><Icon size={22}/></div>
              <h3>{title}</h3><p>{text}</p>
            </article>
          ))}
        </div>
      </section>
      <footer><a className="brand" href="/"><span className="brand-mark"><Sparkles size={16}/></span><span>Edu<span>Glow</span></span></a><span>Learning, made brighter.</span></footer>
    </main>
  )
}
