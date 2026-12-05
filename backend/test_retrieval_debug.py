
from app.database.connection import db
from app.ai.textbook_retriever import tokenize

question = "வரிசைச் சோடி கார்டீசியன் பெருக்கல் உறவுகள் சார்புகள்"

question_words = tokenize(question)

collection = db["textbook_chunks"]

chunks = collection.find({
    "class_id": 10,
    "subject_name": "Mathematics",
    "medium": "Tamil",
    "chapter_number": 1,
    "status": "active"
})

print("Question words:", question_words)

results = []

for chunk in chunks:

    chunk_words = tokenize(chunk["text"])

    matched_words = question_words.intersection(chunk_words)

    if matched_words:
        results.append({
            "page": chunk["page_number"],
            "score": len(matched_words),
            "matched": matched_words,
            "text": chunk["text"][:250]
        })

results.sort(
    key=lambda x: x["score"],
    reverse=True
)

for item in results[:15]:

    print("\nPAGE:", item["page"])
    print("SCORE:", item["score"])
    print("MATCHED WORDS:", item["matched"])
    print("TEXT:", item["text"])
    print("-" * 50)
