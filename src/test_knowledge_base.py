
from knowledge_base import load_knowledge_base

# Load university information
data = load_knowledge_base()

# Check if data was loaded
if data:
    print("SUCCESS! University information loaded.")

    print("\nAvailable sections:")
    for key in data.keys():
        print("-", key)

else:
    print("ERROR: No university information was loaded.")
