
from app.ai.textbook_retriever import retrieve_textbook_chunks

question = "சார்பு"

results = retrieve_textbook_chunks(
    question,
    class_id=10,
    subject_name="Mathematics",
    medium="Tamil",
    chapter_number=1,
    top_k=15
)

for item in results:
    print(
        "PAGE:", item["page_number"],
        "| SCORE:", item["score"]
    )
    print(item["text"][:300])
    print("-" * 50)
