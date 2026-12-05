
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai

env_path = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(dotenv_path=env_path)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing. Check backend/.env")

client = genai.Client(api_key=GEMINI_API_KEY)

MODEL_NAME = "gemini-3.5-flash-lite"


def ask_gemini(
    question: str,
    class_id: int,
    subject: str,
    language: str = "Tamil"
):
    prompt = f"""
You are EduGlow, an educational AI assistant
for Tamil Nadu State Board students from Classes 1 to 12.

Student Class: {class_id}
Subject: {subject}
Preferred Language: {language}

Student Question:
{question}

Instructions:
1. Answer in the preferred language.
2. Support Tamil, English and Tanglish.
3. Explain concepts simply.
4. Give step-by-step explanations when needed.
5. Use examples wherever useful.
6. Match the student's class level.
7. Do not invent textbook facts.
8. Clearly mention when you are unsure.
"""

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt
            )

            answer = response.text

            if answer:
                return answer.strip()

            return "Sorry, I couldn't generate an answer."

        except Exception as error:
            error_message = str(error)

            if (
                ("503" in error_message or "UNAVAILABLE" in error_message)
                and attempt < 2
            ):
                wait_time = 2 ** (attempt + 1)
                print(f"Gemini busy. Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
                continue

            print("Gemini API Error:", error_message)
            return "Sorry, AI service is temporarily unavailable. Please try again."

    return "Sorry, AI service is temporarily unavailable."
