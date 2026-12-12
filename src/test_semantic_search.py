
from semantic_search import search_documents


# Test questions
questions = [
    "What are the admission requirements?",
    "ما هي شروط القبول في الجامعة؟",
    "How much are the tuition fees?"
]


for question in questions:

    print("\n" + "=" * 60)
    print("Question:", question)
    print("=" * 60)

    results = search_documents(question, top_k=3)

    for index, result in enumerate(results, start=1):

        print(f"\nResult {index}")
        print("Section:", result["section"])
        print("Similarity:", round(result["score"], 4))
        print("Content:", result["content"][:250])
        print("Source:", result["source"])
