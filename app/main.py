from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, status
from app.schemas import IngestRequest, IngestResponse, QueryRequest, QueryResponse
from app.vector_db import VectorStoreService

# Shared vector store instance
vector_service = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global vector_service
    vector_service = VectorStoreService()
    # Pre-warm embedding inference
    vector_service.embed_fn(["warmup"])
    yield

app = FastAPI(
    title="Production Local RAG API",
    version="1.0.0",
    lifespan=lifespan
)

@app.post("/api/v1/documents/ingest", response_model=IngestResponse, status_code=status.HTTP_201_CREATED)
async def ingest_documents(payload: IngestRequest):
    try:
        docs_dict = [doc.model_dump() for doc in payload.documents]
        count = vector_service.add_documents(docs_dict)
        return IngestResponse(status="success", inserted_count=count)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")

@app.post("/api/v1/query", response_model=QueryResponse, status_code=status.HTTP_200_OK)
async def semantic_query(payload: QueryRequest):
    try:
        results = vector_service.search(query=payload.query, top_k=payload.top_k)
        return QueryResponse(query=payload.query, results=results)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")