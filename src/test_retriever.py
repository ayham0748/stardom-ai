
from retriever import search_knowledge_base

question = "What are the tuition fees?"

results = search_knowledge_base(question)

if results:
    print("Search successful!")

    for result in results:
        print("\nSection:", result["section"])
        print("Score:", result["score"])
        print("Content:", str(result["content"])[:300])

else:
    print("No relevant information found.")
