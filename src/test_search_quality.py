
from semantic_search import search_documents

questions = [
    "What documents are required for admission?",
    "ما هي الوثائق المطلوبة للتسجيل؟",
    "What are the tuition fees?",
    "كم تبلغ الرسوم الدراسية؟",
    "Are scholarships available?",
    "هل توجد منح دراسية؟",
    "What programs does the university offer?",
    "ما هي التخصصات المتاحة؟"
]

for question in questions:
    print("\n" + "=" * 60)
    print("QUESTION:", question)
    print("=" * 60)

    results = search_documents(question, top_k=3)

    for index, result in enumerate(results, start=1):
        print(
            f"\n{index}. Section: {result['section']}"
            f"\n   Score: {result['score']:.3f}"
            f"\n   Similarity: {result['similarity']:.3f}"
        )
