import chromadb
from chromadb.utils import embedding_functions
from typing import List, Dict, Any

class VectorStoreService:
    def __init__(self, persist_dir: str = "./data/chroma_db"):
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
        self.collection = self.client.get_or_create_collection(
            name="rag_knowledge_base",
            embedding_function=self.embed_fn,
            metadata={"hnsw:space": "cosine"}
        )

    def add_documents(self, docs: List[Dict[str, Any]]) -> int:
        ids = [doc["id"] for doc in docs]
        documents = [doc["text"] for doc in docs]
        metadatas = [doc.get("metadata", {}) for doc in docs]
        
        self.collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas
        )
        return len(ids)

    def search(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        results = self.collection.query(
            query_texts=[query],
            n_results=top_k
        )
        parsed_results = []
        if results["documents"] and len(results["documents"][0]) > 0:
            for i in range(len(results["documents"][0])):
                parsed_results.append({
                    "id": results["ids"][0][i],
                    "text": results["documents"][0][i],
                    "distance": round(results["distances"][0][i], 4),
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {}
                })
        return parsed_results