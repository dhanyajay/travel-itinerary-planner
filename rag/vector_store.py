import faiss
import numpy as np

class VectorStore:
    def __init__(self, dim):
        self.index = faiss.IndexFlatL2(dim)
        self.data = []

    def add(self, embeddings, metadata):
        self.index.add(np.array(embeddings))
        self.data.extend(metadata)

    def search(self, query_embedding, k=5):
        distances, indices = self.index.search(
            np.array([query_embedding]), k
        )
        results = [self.data[i] for i in indices[0]]
        return results