#!/usr/bin/env python3
"""
KMRL Document Ingestion System - Web Application
FastAPI-based web interface with REST APIs and dashboard
"""

import os
import sys
import json
import asyncio
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from pathlib import Path

# FastAPI and web dependencies
from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, Form, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn
from dotenv import load_dotenv

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import KMRL system components
from dispatcher import EnhancedDocumentDispatcher
from database.models import Document, get_database_session, test_database_connection
from health_monitor import HealthMonitor

# Load environment variables from .env file
load_dotenv()

# Pydantic models for API
class DocumentResponse(BaseModel):
    id: int
    filename: str
    file_type: str
    channel: str
    department: str
    status: str
    processed_at: datetime
    text_preview: Optional[str] = None

class ProcessingResult(BaseModel):
    status: str
    document_id: Optional[int] = None
    department: Optional[str] = None
    error: Optional[str] = None
    processing_steps: List[str] = []
    ml_results: Dict[str, Any] = {}

class SearchRequest(BaseModel):
    query: Optional[str] = None
    department: Optional[str] = None
    file_type: Optional[str] = None
    channel: Optional[str] = None
    limit: int = Field(default=50, le=100)
    use_semantic: bool = True

class SearchResponse(BaseModel):
    query: Optional[str]
    total_documents: int
    results: List[Dict[str, Any]]
    search_method: str
    individual_alerts: List[Dict[str, Any]] = []
    summary_alerts: List[Dict[str, Any]] = []

class SummaryRequest(BaseModel):
    document_id: int

class ComplianceRequest(BaseModel):
    document_id: int

class DashboardResponse(BaseModel):
    period: str
    total_documents: int
    by_department: Dict[str, int]
    compliance_summary: Dict[str, int]
    ml_insights: Dict[str, Any]
    high_risk_documents: List[Dict[str, Any]]

# WebSocket manager for real-time updates
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except:
                # Remove disconnected clients
                self.active_connections.remove(connection)

# Initialize FastAPI app
app = FastAPI(
    title="KMRL Document Ingestion System",
    description="AI-powered document processing and management system for Kochi Metro Rail Limited",
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
dispatcher = EnhancedDocumentDispatcher()
health_monitor = HealthMonitor()
connection_manager = ConnectionManager()

# Setup templates and static files
templates_dir = Path(__file__).parent / "web" / "templates"
static_dir = Path(__file__).parent / "web" / "static"

# Create directories if they don't exist
templates_dir.mkdir(parents=True, exist_ok=True)
static_dir.mkdir(parents=True, exist_ok=True)

templates = Jinja2Templates(directory=str(templates_dir))

# Mount static files
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# === API ROUTES ===

@app.get("/", response_class=HTMLResponse)
async def dashboard_home(request: Request):
    """Main dashboard page"""
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "title": "KMRL Document Processing Dashboard"
    })

@app.get("/api/health")
async def health_check():
    """System health check endpoint"""
    try:
        metrics = health_monitor.get_system_metrics()
        is_healthy = health_monitor.is_healthy(metrics)
        alerts = health_monitor.get_alerts(metrics)
        
        # Test database connection
        db_healthy = test_database_connection()
        
        return {
            "status": "healthy" if (is_healthy and db_healthy) else "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "metrics": {
                "cpu_percent": metrics.cpu_percent,
                "memory_percent": metrics.memory_percent,
                "disk_usage_percent": metrics.disk_usage_percent,
                "database_connections": metrics.database_connections,
                "processing_queue_size": metrics.processing_queue_size,
                "ml_model_status": metrics.ml_model_status,
                "error_rate_24h": metrics.error_rate_24h
            },
            "alerts": alerts,
            "ml_enabled": dispatcher.ml_enabled,
            "database_healthy": db_healthy
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")

@app.get("/api/test-db")
async def test_database():
    """Test database connection endpoint"""
    try:
        db_healthy = test_database_connection()
        if db_healthy:
            # Get basic stats from database
            db_session = get_database_session()
            try:
                doc_count = db_session.query(Document).count()
                recent_docs = db_session.query(Document).order_by(Document.processed_at.desc()).limit(5).all()
                
                return {
                    "status": "success",
                    "database_healthy": True,
                    "total_documents": doc_count,
                    "recent_documents": [
                        {
                            "id": doc.id,
                            "filename": doc.filename,
                            "processed_at": doc.processed_at.isoformat(),
                            "status": doc.status
                        } for doc in recent_docs
                    ],
                    "database_url_type": "PostgreSQL" if os.getenv('DATABASE_URL', '').startswith(('postgresql://', 'postgres://')) else "SQLite"
                }
            finally:
                db_session.close()
        else:
            return {
                "status": "error",
                "database_healthy": False,
                "error": "Database connection failed"
            }
    except Exception as e:
        return {
            "status": "error",
            "database_healthy": False,
            "error": str(e)
        }

@app.post("/api/upload", response_model=ProcessingResult)
async def upload_document(
    file: UploadFile = File(...),
    channel: str = Form(default="WEB_UPLOAD"),
    uploader: str = Form(default="web_user")
):
    """Upload and process a document"""
    try:
        # Save uploaded file
        upload_dir = Path("./uploads/web")
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        file_path = upload_dir / file.filename
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Process document
        metadata = {
            "channel": channel,
            "uploaded_by": uploader,
            "upload_timestamp": datetime.now().isoformat(),
            "file_size": len(content),
            "original_filename": file.filename
        }
        
        result = dispatcher.process_file_enhanced(str(file_path), metadata)
        
        # Broadcast update via WebSocket
        await connection_manager.broadcast(json.dumps({
            "type": "document_processed",
            "data": {
                "filename": file.filename,
                "status": result["status"],
                "document_id": result.get("document_id"),
                "department": result.get("department")
            }
        }))
        
        return ProcessingResult(**result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@app.post("/api/search", response_model=SearchResponse)
async def search_documents(search_req: SearchRequest):
    """Search documents with semantic capabilities"""
    try:
        result = dispatcher.intelligent_search(
            query=search_req.query,
            department=search_req.department,
            file_type=search_req.file_type,
            channel=search_req.channel,
            limit=search_req.limit,
            use_semantic=search_req.use_semantic
        )
        
        return SearchResponse(**result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

@app.get("/api/documents", response_model=List[DocumentResponse])
async def list_documents(
    skip: int = 0,
    limit: int = 50,
    department: Optional[str] = None,
    status: Optional[str] = None
):
    """List documents with pagination and filters"""
    try:
        db_session = get_database_session()
        
        query = db_session.query(Document)
        
        if department:
            query = query.filter(Document.department == department)
        if status:
            query = query.filter(Document.status == status)
        
        documents = query.order_by(Document.processed_at.desc()).offset(skip).limit(limit).all()
        
        result = []
        for doc in documents:
            result.append(DocumentResponse(
                id=doc.id,
                filename=doc.filename,
                file_type=doc.file_type,
                channel=doc.channel,
                department=doc.department or "UNKNOWN",
                status=doc.status,
                processed_at=doc.processed_at,
                text_preview=doc.extracted_text[:200] + "..." if doc.extracted_text else None
            ))
        
        db_session.close()
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list documents: {str(e)}")

@app.get("/api/documents/{document_id}")
async def get_document(document_id: int):
    """Get detailed document information"""
    try:
        db_session = get_database_session()
        document = db_session.query(Document).filter_by(id=document_id).first()
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        metadata = json.loads(document.meta_data) if document.meta_data else {}
        
        result = {
            "id": document.id,
            "filename": document.filename,
            "file_type": document.file_type,
            "channel": document.channel,
            "department": document.department,
            "status": document.status,
            "processed_at": document.processed_at.isoformat(),
            "extracted_text": document.extracted_text,
            "metadata": metadata,
            "error_message": document.error_message
        }
        
        db_session.close()
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get document: {str(e)}")

@app.post("/api/summary")
async def generate_summary(summary_req: SummaryRequest):
    """Generate document summary"""
    try:
        if not dispatcher.ml_enabled:
            raise HTTPException(status_code=503, detail="ML capabilities not available")
        
        result = dispatcher.generate_document_summary(summary_req.document_id)
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Summary generation failed: {str(e)}")

@app.post("/api/compliance")
async def generate_compliance(compliance_req: ComplianceRequest):
    """Generate compliance analysis"""
    try:
        if not dispatcher.ml_enabled:
            raise HTTPException(status_code=503, detail="ML capabilities not available")
        
        result = dispatcher.generate_compliance_analysis(compliance_req.document_id)
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Compliance analysis failed: {str(e)}")

@app.get("/api/dashboard", response_model=DashboardResponse)
async def get_dashboard(days: int = 7):
    """Get management dashboard data"""
    try:
        if not dispatcher.ml_enabled:
            raise HTTPException(status_code=503, detail="ML capabilities not available")
        
        result = dispatcher.get_alert_dashboard(days_back=days)
        return DashboardResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Dashboard generation failed: {str(e)}")

@app.get("/api/stats")
async def get_statistics():
    """Get processing statistics"""
    try:
        stats = dispatcher.get_stats()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get statistics: {str(e)}")

@app.get("/api/departments")
async def get_departments():
    """Get list of departments"""
    return [
        "ENGINEERING", "PROCUREMENT", "HR", "FINANCE", 
        "SAFETY", "OPERATIONS", "LEGAL", "REGULATORY"
    ]

@app.get("/api/download/{document_id}")
async def download_document(document_id: int):
    """Download original document file"""
    try:
        db_session = get_database_session()
        document = db_session.query(Document).filter_by(id=document_id).first()
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        if not os.path.exists(document.original_path):
            raise HTTPException(status_code=404, detail="File not found on disk")
        
        db_session.close()
        return FileResponse(
            path=document.original_path,
            filename=document.filename,
            media_type='application/octet-stream'
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Download failed: {str(e)}")

# === WEBSOCKET ENDPOINTS ===

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket for real-time updates"""
    await connection_manager.connect(websocket)
    try:
        while True:
            # Send periodic updates
            await asyncio.sleep(5)
            stats = dispatcher.get_stats()
            await connection_manager.send_personal_message(
                json.dumps({
                    "type": "stats_update",
                    "data": stats
                }),
                websocket
            )
    except WebSocketDisconnect:
        connection_manager.disconnect(websocket)

# === UTILITY FUNCTIONS ===

async def startup_tasks():
    """Tasks to run on startup"""
    print("🚀 Starting KMRL Document Ingestion Web Application")
    print(f"🧠 ML Capabilities: {'✅ Enabled' if dispatcher.ml_enabled else '❌ Disabled'}")
    
    # Create necessary directories
    directories = [
        "./uploads/web",
        "./web/templates", 
        "./web/static",
        "./web/static/css",
        "./web/static/js"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)

@app.on_event("startup")
async def startup_event():
    await startup_tasks()

if __name__ == "__main__":
    uvicorn.run(
        "web_app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )