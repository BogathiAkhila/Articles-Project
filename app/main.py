import httpx
from fastapi import FastAPI, HTTPException, status
from app.schemas import (
    IngestRequest,
    IngestResponse,
    QueryRequest,
    QueryResponse,
    GenerateRequest,
    GenerateResponse,
)
from app.vector_db import VectorStoreService

app = FastAPI(
    title="Production Local RAG API",
    description="Containerized Local RAG API using FastAPI, ChromaDB, Sentence Transformers, and Ollama",
    version="1.0.0",
)

vector_service = VectorStoreService()


@app.get("/health", status_code=status.HTTP_200_OK)
def health_check():
    return {"status": "healthy", "service": "local-rag-api"}


@app.post("/api/v1/documents/ingest", response_model=IngestResponse, status_code=status.HTTP_201_CREATED)
def ingest_documents(payload: IngestRequest):
    try:
        inserted = vector_service.ingest(payload.documents)
        return IngestResponse(status="success", inserted_count=inserted)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to ingest documents: {str(exc)}",
        )


@app.post("/api/v1/query", response_model=QueryResponse, status_code=status.HTTP_200_OK)
def semantic_query(payload: QueryRequest):
    try:
        matches = vector_service.search(query=payload.query, top_k=payload.top_k)
        return QueryResponse(query=payload.query, results=matches)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Query search failed: {str(exc)}",
        )


@app.post("/api/v1/rag/generate", response_model=GenerateResponse, status_code=status.HTTP_200_OK)
async def generate_rag_response(payload: GenerateRequest):
    # 1. Retrieve relevant context from ChromaDB
    try:
        retrieved = vector_service.search(query=payload.query, top_k=payload.top_k)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Context retrieval failed: {str(exc)}",
        )

    if not retrieved:
        context_text = "No relevant context found."
    else:
        context_text = "\n\n".join([f"Source {i+1}:\n{doc['text']}" for i, doc in enumerate(retrieved)])

    # 2. Build grounded prompt
    system_prompt = (
        "You are a helpful AI assistant. Answer the user's question using ONLY the provided context. "
        "If the context doesn't contain the answer, say 'I cannot find the answer in the provided documents.'"
    )
    user_prompt = f"Context:\n{context_text}\n\nQuestion: {payload.query}\nAnswer:"

    # 3. Call local Ollama API running on host machine
    ollama_url = "http://host.docker.internal:11434/api/generate"

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                ollama_url,
                json={
                    "model": payload.model,
                    "prompt": f"{system_prompt}\n\n{user_prompt}",
                    "stream": False,
                },
            )

            if response.status_code != 200:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Ollama generation error: {response.text}",
                )

            result_data = response.json()
            generated_text = result_data.get("response", "").strip()

        return GenerateResponse(
            query=payload.query,
            response=generated_text,
            retrieved_sources=retrieved,
        )
    except httpx.ConnectError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not connect to Ollama. Ensure Ollama is running on port 11434.",
        )