
from app.ai.textbook_retriever import retrieve_textbook_chunks

results = retrieve_textbook_chunks(
    question="சார்பு என்றால் என்ன?",
    class_id=10,
    subject_name="Mathematics",
    medium="Tamil",
    chapter_number=1,
    top_k=10
)

print("Retrieved chunks:", len(results))

for i, chunk in enumerate(results, start=1):
    print("\nRANK:", i)
    print("PAGE:", chunk["page_number"])
    print("SCORE:", chunk["score"])
    print("TEXT:", chunk["text"][:500])
