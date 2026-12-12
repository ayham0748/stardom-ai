
from embeddings import generate_embeddings, save_embeddings

# Generate embeddings
embeddings = generate_embeddings()

# Save embeddings
save_embeddings(embeddings)

# Display results
print("\nTotal embeddings:", len(embeddings))

if embeddings:
    print("First chunk ID:", embeddings[0]["chunk_id"])
    print("Vector dimensions:", len(embeddings[0]["embedding"]))

    print("\nSUCCESS! Embeddings generated and saved.")
else:
    print("\nERROR! No embeddings were generated.")
