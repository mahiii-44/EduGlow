
from app.ai.gemini_service import ask_gemini
from app.database.connection import db


NOTE_FORMATS = {
    "Simple Notes": """
Prepare easy-to-understand notes.
Include textbook definitions, explanations, formulas
and available textbook examples.
Use simple language suitable for students.
""",

    "Detailed Notes": """
Prepare comprehensive and exam-oriented notes.
Explain each available textbook concept clearly.
Include definitions, formulas, examples and important points.
""",

    "Important Definitions": """
Extract important definitions from the supplied textbook.
Keep the original meaning unchanged.
Do not create or assume missing definitions.
""",

    "2 Mark Answers": """
Prepare short, accurate and exam-oriented 2-mark answers.
Keep answers concise and include key points.
""",

    "5 Mark Answers": """
Prepare structured 5-mark answers.
Use headings, definitions, explanations and formulas
where supported by the textbook.
""",

    "10 Mark Answers": """
Prepare detailed 10-mark answers.
Include introduction, definitions, explanations,
formulas, examples and conclusion where supported.
""",

    "Revision Notes": """
Prepare concise revision notes.
Highlight important definitions, formulas,
concepts and textbook facts.
"""
}


SUPPORTED_LANGUAGES = ["Tamil", "English", "Tanglish"]
SUPPORTED_MEDIUMS = ["Tamil", "English"]


def generate_study_notes(
    class_id: int,
    subject: str,
    chapter: str,
    language: str = "Tamil",
    note_type: str = "Simple Notes",
    chapter_number: int = 1,
    medium: str = "Tamil"
):

    # 1. Validate input
    if note_type not in NOTE_FORMATS:
        raise ValueError("Invalid notes format.")

    if language not in SUPPORTED_LANGUAGES:
        raise ValueError("Unsupported output language.")

    if medium not in SUPPORTED_MEDIUMS:
        raise ValueError("Unsupported textbook medium.")

    if not 1 <= class_id <= 12:
        raise ValueError("Invalid class ID.")

    if not 1 <= chapter_number <= 50:
        raise ValueError("Invalid chapter number.")

    subject = subject.strip()
    chapter = chapter.strip()

    if not subject or not chapter:
        raise ValueError("Subject and chapter are required.")

    # 2. Retrieve textbook chunks
    query = {
        "class_id": class_id,
        "subject_name": subject,
        "medium": medium,
        "chapter_number": chapter_number,
        "status": "active"
    }

    chunks = list(
        db["textbook_chunks"].find(
            query,
            {
                "_id": 0,
                "text": 1,
                "page_number": 1,
                "printed_page_number": 1,
                "chunk_index": 1,
                "chapter_title": 1
            }
        ).sort(
            [
                ("page_number", 1),
                ("chunk_index", 1)
            ]
        ).limit(100)
    )

    if not chunks:
        print(
            f"No textbook chunks found: "
            f"Class={class_id}, Subject={subject}, "
            f"Chapter={chapter_number}, Medium={medium}"
        )
        return None

    # 3. Prepare textbook context
    context_parts = []

    for chunk in chunks:

        text = (chunk.get("text") or "").strip()

        if not text:
            continue

        page_number = chunk.get(
            "printed_page_number",
            chunk.get("page_number", "Unknown")
        )

        context_parts.append(
            f"""
[TEXTBOOK PAGE: {page_number}]
{text}
"""
        )

    if not context_parts:
        return None

    context = "\n\n".join(context_parts)

    # 4. Language instructions
    language_instructions = {
        "Tamil": "Write the complete notes in natural Tamil.",
        "English": "Write the complete notes in clear English.",
        "Tanglish": (
            "Write Tamil using English letters. "
            "Keep important mathematical terms and formulas clear."
        )
    }

    # 5. Build AI prompt
    prompt = f"""
You are EduGlow, an educational assistant
for Tamil Nadu State Board students.

STUDENT DETAILS:
Class: {class_id}
Subject: {subject}
Chapter Number: {chapter_number}
Chapter: {chapter}
Textbook Medium: {medium}
Output Language: {language}
Notes Format: {note_type}

TASK:
{NOTE_FORMATS[note_type]}

STRICT ACCURACY RULES:

1. Use the supplied textbook content as the
   primary and only factual source.

2. Never invent textbook definitions,
   mathematical formulas or examples.

3. Preserve all mathematical symbols,
   equations, variables and expressions accurately.

4. Never modify the left-hand side or
   right-hand side of a mathematical identity.

5. If any textbook content is unclear or incomplete,
   mention that it is unclear instead of guessing.

6. Do not add unrelated concepts from other chapters.

7. Avoid repeating the same explanation.

8. Include page references only when they are
   explicitly available in the supplied context.

9. Explain concepts according to Class {class_id}
   student understanding.

10. Do not claim that an example or definition
    is from the textbook unless it appears in the context.

LANGUAGE:
{language_instructions[language]}

OUTPUT FORMAT:
# Class {class_id} - {subject}

## Chapter {chapter_number}: {chapter}

Organize the notes using:
- Topic headings
- Definitions
- Explanations
- Mathematical formulas
- Textbook examples
- Important points
- Page references where available

Use Markdown formatting.
Do not add unnecessary introductory messages.

TEXTBOOK CONTENT:
{context}

Now generate the requested {note_type}.
"""

    # 6. Generate notes using Gemini
    try:

        answer = ask_gemini(
            question=prompt,
            class_id=class_id,
            subject=subject,
            language=language
        )

        if not answer:
            print("Gemini returned an empty response.")
            return None

        answer = answer.strip()

        if not answer or answer.startswith("Sorry"):
            print("Gemini could not generate notes.")
            return None

        return answer

    except Exception as error:

        print("Notes generation error:", repr(error))

        return None
