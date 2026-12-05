
from app.database.connection import db


def inspect_chapter_sections():

    collection = db["textbook_chunks"]

    chunks = collection.find(
        {
            "class_id": 10,
            "subject_name": "Mathematics",
            "medium": "Tamil",
            "chapter_number": 1,
            "status": "active"
        }
    ).sort("page_number", 1)

    print("\nCHAPTER 1 - PAGE-WISE CONTENT")
    print("=" * 65)

    for page in range(13, 39):

        page_chunks = collection.find(
            {
                "class_id": 10,
                "subject_name": "Mathematics",
                "medium": "Tamil",
                "chapter_number": 1,
                "page_number": page,
                "status": "active"
            }
        ).sort("chunk_index", 1)

        page_text = "\n".join(
            chunk["text"] for chunk in page_chunks
        )

        print(f"\n{'=' * 65}")
        print(f"PDF PAGE: {page}")
        print("=" * 65)

        print(page_text[:1200])


if __name__ == "__main__":
    inspect_chapter_sections()
