from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class DocumentItem(BaseModel):
    id: str = Field(..., example="doc_101")
    text: str = Field(..., min_length=5, example="FastAPI uses Starlette for web routing and Pydantic for validation.")
    metadata: Optional[Dict[str, Any]] = Field(default={}, example={"category": "tech", "source": "docs"})

class IngestRequest(BaseModel):
    documents: List[DocumentItem]

class IngestResponse(BaseModel):
    status: str
    inserted_count: int

class QueryRequest(BaseModel):
    query: str = Field(..., min_length=3, example="What library does FastAPI use for validation?")
    top_k: int = Field(default=2, ge=1, le=10)

class RetrievedDocument(BaseModel):
    id: str
    text: str
    distance: float
    metadata: Optional[Dict[str, Any]] = None

class QueryResponse(BaseModel):
    query: str
    results: List[RetrievedDocument]