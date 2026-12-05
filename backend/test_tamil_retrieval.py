
from app.ai.textbook_retriever import retrieve_textbook_chunks

question = "வரிசைச் சோடி கார்டீசியன் பெருக்கல் உறவுகள் சார்புகள்"

results = retrieve_textbook_chunks(
    question,
    class_id=10,
    subject_name="Mathematics",
    medium="Tamil",
    chapter_number=1,
    top_k=10
)

print("Retrieved chunks:", len(results))

for item in results:
    print("\nPAGE:", item["page_number"])
    print("SCORE:", item["score"])
    print("TEXT:")
    print(item["text"][:700])
    print("-" * 60)