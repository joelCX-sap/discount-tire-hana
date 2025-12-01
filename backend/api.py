#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from fastapi import FastAPI, File, UploadFile, HTTPException, Query
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import logging
import os
from pathlib import Path

from rag_dm import RAGService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(
    title="Tire Discounts RAG API",
    description="API for document processing and intelligent Q&A using RAG (Retrieval-Augmented Generation)",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize RAG service
rag_service = RAGService()

# Pydantic models
class MessageHistory(BaseModel):
    role: str
    content: str

class QuestionRequest(BaseModel):
    question: str
    history: Optional[List[MessageHistory]] = []

class QuestionResponse(BaseModel):
    answer: str
    sources: List[dict]

class DocumentResponse(BaseModel):
    success: bool
    message: str
    filename: str

class StatsResponse(BaseModel):
    total_chunks: int
    unique_files: int
    files_info: List[dict]

class HealthResponse(BaseModel):
    status: str
    message: str

# ==========================================
# HEALTH CHECK
# ==========================================
@app.get("/", response_model=HealthResponse)
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "message": "Tire Discounts RAG API is running"
    }

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "message": "All systems operational"
    }

# ==========================================
# DOCUMENT UPLOAD & PROCESSING
# ==========================================
@app.post("/api/documents/upload", response_model=DocumentResponse)
async def upload_document(file: UploadFile = File(...)):
    """
    Upload and process a document
    
    - Accepts: PDF, DOCX, XLSX, CSV, PPTX
    - Extracts text and stores in vector database
    - Saves file to storage (DMS or local)
    """
    try:
        # Validate file type
        allowed_extensions = ['.pdf', '.docx', '.xlsx', '.xls', '.csv', '.pptx', '.ppt']
        file_extension = os.path.splitext(file.filename)[1].lower()
        
        if file_extension not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"File type not supported. Allowed: {', '.join(allowed_extensions)}"
            )
        
        # Read file content
        file_content = await file.read()
        
        if not file_content:
            raise HTTPException(status_code=400, detail="Empty file")
        
        # Process document
        logger.info(f"Processing document: {file.filename}")
        success, message = rag_service.process_document(file.filename, file_content)
        
        if success:
            return {
                "success": True,
                "message": message,
                "filename": file.filename
            }
        else:
            raise HTTPException(status_code=500, detail=message)
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading document: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing document: {str(e)}")

# ==========================================
# CHAT / Q&A
# ==========================================
@app.post("/api/chat/ask", response_model=QuestionResponse)
async def ask_question(request: QuestionRequest):
    """
    Ask a question using RAG
    
    - Searches similar chunks in vector database
    - Generates answer using LLM with context and conversation history
    - Returns answer and source documents
    """
    try:
        if not request.question or not request.question.strip():
            raise HTTPException(status_code=400, detail="Question cannot be empty")
        
        # Convert history to list of dicts
        history = [{"role": msg.role, "content": msg.content} for msg in request.history] if request.history else []
        
        logger.info(f"Processing question: {request.question} with {len(history)} history messages")
        answer, sources = rag_service.answer_question(request.question, history)
        
        return {
            "answer": answer,
            "sources": sources
        }
        
    except Exception as e:
        logger.error(f"Error processing question: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing question: {str(e)}")

# ==========================================
# DATABASE STATISTICS
# ==========================================
@app.get("/api/stats", response_model=StatsResponse)
async def get_statistics():
    """
    Get database statistics
    
    - Total chunks stored
    - Number of unique files
    - List of processed files with details
    """
    try:
        stats = rag_service.get_stats()
        
        if stats is None:
            raise HTTPException(status_code=500, detail="Could not retrieve statistics")
        
        return stats
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        raise HTTPException(status_code=500, detail=f"Error getting statistics: {str(e)}")

# ==========================================
# DOCUMENT MANAGEMENT
# ==========================================
@app.get("/api/documents/list")
async def list_documents():
    """
    List all available documents for download
    """
    try:
        documents_dir = "documents"
        
        if not os.path.exists(documents_dir):
            return {"documents": []}
        
        doc_files = []
        for filename in os.listdir(documents_dir):
            if filename.endswith(('.pdf', '.docx', '.xlsx', '.csv', '.pptx')):
                file_path = os.path.join(documents_dir, filename)
                file_size = os.path.getsize(file_path)
                
                doc_files.append({
                    "filename": filename,
                    "size": file_size,
                    "size_kb": round(file_size / 1024, 2),
                    "download_url": f"/api/documents/download/{filename}"
                })
        
        return {"documents": doc_files}
        
    except Exception as e:
        logger.error(f"Error listing documents: {e}")
        raise HTTPException(status_code=500, detail=f"Error listing documents: {str(e)}")

@app.get("/api/documents/download/{filename}")
async def download_document(filename: str):
    """
    Download a document by filename
    """
    try:
        file_path = Path("documents") / filename
        
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="Document not found")
        
        return FileResponse(
            path=file_path,
            filename=filename,
            media_type='application/octet-stream'
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading document: {e}")
        raise HTTPException(status_code=500, detail=f"Error downloading document: {str(e)}")

# ==========================================
# DATABASE OPERATIONS
# ==========================================
@app.delete("/api/database/clear")
async def clear_database():
    """
    Clear all documents from the vector database
    
    WARNING: This operation is irreversible
    """
    try:
        success, message = rag_service.clear_all_documents()
        
        if success:
            return {
                "success": True,
                "message": message
            }
        else:
            raise HTTPException(status_code=500, detail=message)
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error clearing database: {e}")
        raise HTTPException(status_code=500, detail=f"Error clearing database: {str(e)}")

# ==========================================
# RUN SERVER
# ==========================================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
