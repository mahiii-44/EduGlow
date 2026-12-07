
import os

from fastapi import FastAPI
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.rate_limiter import limiter

from app.database.connection import check_database_connection
from app.database.collections import initialize_collections

from app.routes.auth_routes import router as auth_router
from app.routes.student_routes import router as student_router
from app.routes.academic_routes import router as academic_router
from app.routes.study_routes import router as study_router
from app.routes.doubt_routes import router as doubt_router
from app.routes.chat_routes import router as chat_router
from app.routes.saved_notes_routes import router as saved_notes_router
from app.routes.notes_routes import router as notes_router
from app.routes.quiz_routes import router as quiz_router
from app.routes.admin_routes import router as admin_router
from app.routes.question_routes import router as question_router
from app.routes.quiz_attempt_routes import router as quiz_attempt_router
from app.routes.performance_routes import router as performance_router
from app.routes.pdf_routes import router as pdf_router
from app.routes.feedback_routes import router as feedback_router


# --------------------------------------------------
# LOAD ENVIRONMENT VARIABLES
# --------------------------------------------------

load_dotenv()


# --------------------------------------------------
# APPLICATION LIFESPAN
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):

    check_database_connection()
    initialize_collections()

    print("EduGlow backend started successfully!")

    yield

    print("EduGlow backend stopped.")


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="EduGlow API",
    description="AI Powered Tamil Nadu State Board Smart Learning Platform",
    version="1.0.0",
    lifespan=lifespan
)


# --------------------------------------------------
# CORS CONFIGURATION
# --------------------------------------------------

default_origins = [
    # Vite development frontend
    "http://localhost:5173",
    "http://127.0.0.1:5173",

    # Current frontend port
    "http://localhost:5174",
    "http://127.0.0.1:5174",

    # Production frontend
    "https://edu-glow-five.vercel.app"
]

frontend_url = os.getenv("FRONTEND_URL", "")

environment_origins = [
    origin.strip().rstrip("/")
    for origin in frontend_url.split(",")
    if origin.strip()
]

allowed_origins = list(
    set(default_origins + environment_origins)
)

print("===================================")
print("EduGlow CORS Configuration")
print("===================================")

for origin in allowed_origins:
    print("Allowed:", origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# --------------------------------------------------
# RATE LIMITING CONFIGURATION
# --------------------------------------------------

app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)


# --------------------------------------------------
# REGISTER API ROUTERS
# --------------------------------------------------

app.include_router(auth_router)
app.include_router(student_router)
app.include_router(academic_router)
app.include_router(study_router)
app.include_router(doubt_router)
app.include_router(chat_router)
app.include_router(saved_notes_router)
app.include_router(notes_router)
app.include_router(quiz_router)
app.include_router(admin_router)
app.include_router(question_router)
app.include_router(quiz_attempt_router)
app.include_router(performance_router)
app.include_router(pdf_router)
app.include_router(feedback_router)


# --------------------------------------------------
# HOME ROUTE
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "message": "Welcome to EduGlow API",
        "status": "running"
    }


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "application": "EduGlow"
    }


# --------------------------------------------------
# DATABASE HEALTH CHECK
# --------------------------------------------------

@app.get("/db-health")
def database_health():

    try:

        check_database_connection()

        return {
            "database": "connected",
            "status": "success"
        }

    except Exception as error:

        return {
            "database": "disconnected",
            "status": "error",
            "detail": str(error)
        }
