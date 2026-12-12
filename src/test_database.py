
from document_processor import process_documents
from database import (
    create_tables,
    save_documents,
    get_all_documents
)

# 1. Create database table
create_tables()

# 2. Process university documents
documents = process_documents()

# 3. Save documents into SQLite
save_documents(documents)

# 4. Retrieve saved documents
saved_documents = get_all_documents()

# 5. Display results
print("Original documents:", len(documents))
print("Saved documents:", len(saved_documents))

print("\nFirst saved document:")
print(saved_documents[0] if saved_documents else "No documents found")

if len(documents) == len(saved_documents):
    print("\nSUCCESS! Documents saved in SQLite.")
else:
    print("\nERROR! Documents were not saved correctly.")
