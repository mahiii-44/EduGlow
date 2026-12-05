import os
from pathlib import Path

from pymongo import MongoClient
from dotenv import load_dotenv

# Load .env from backend folder
env_path = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(dotenv_path=env_path)

# Get MongoDB settings
MONGODB_URL = os.getenv("MONGODB_URL")
DATABASE_NAME = os.getenv("DATABASE_NAME", "eduglow")

# Check MongoDB URL
if not MONGODB_URL:
    raise RuntimeError(
        "MONGODB_URL is missing. Please check backend/.env file"
    )

# Create MongoDB connection
client = MongoClient(
    MONGODB_URL,
    serverSelectionTimeoutMS=5000
)

# Select database
db = client[DATABASE_NAME]


# Test database connection
def check_database_connection():
    client.admin.command("ping")
    return True