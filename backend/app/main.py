"""FastAPI entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import ingest, chat
from app.models import HealthResponse
from app.config import settings
from datetime import datetime

app = FastAPI(
    title="Techsolv RAG Chatbot",
    description="100% Free Stack: BGE + ChromaDB + Groq Llama + LangGraph",
    version="1.0.0",
)

# CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(ingest.router)
app.include_router(chat.router)


@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="ok",
        groq=bool(settings.groq_api_key),
        model=settings.groq_model,
        timestamp=datetime.utcnow().isoformat(),
    )


@app.get("/")
async def root():
    return {"message": "Techsolv RAG Chatbot API", "docs": "/docs"}