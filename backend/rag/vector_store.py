import faiss
import numpy as np
import pickle

class VectorStore:
    def __init__(self, dim):
        self.index = faiss.IndexFlatL2(dim)
        self.data = []

    def add(self, embeddings, metadata):
        self.index.add(np.array(embeddings).astype('float32'))
        self.data.extend(metadata)

    def search(self, query_embedding, k=5):
        distances, indices = self.index.search(
            np.array([query_embedding]).astype('float32'), k
        )
        results = [self.data[i] for i in indices[0] if i!= -1]
        return results
    
    def save(self, index_path, meta_path):
        """Saves the FAISS index and the associated metadata."""
        faiss.write_index(self.index, index_path)
        with open(meta_path, 'wb') as f:
            pickle.dump(self.data, f)

    def load(self, index_path, meta_path):
        """Loads a previously saved index and metadata."""
        self.index = faiss.read_index(index_path)
        with open(meta_path, 'rb') as f:
            self.data = pickle.load(f)