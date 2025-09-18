from sqlalchemy import create_engine, Column, String, DateTime, Text, Integer, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool
from datetime import datetime
import os
import logging
from sqlalchemy import text


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

Base = declarative_base()

class Document(Base):
    __tablename__ = 'documents'

    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(500), nullable=False)
    original_path = Column(String(1000), nullable=False)
    file_type = Column(String(50), nullable=False)  # PDF, DOCX, IMAGE, etc.
    mime_type = Column(String(100), nullable=False)
    channel = Column(String(50), nullable=False)  # EMAIL, SCAN, MANUAL, etc.
    department = Column(String(100))  # Classified department
    extracted_text = Column(Text)
    meta_data = Column(Text)  # JSON string with additional info
    processed_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String(50), default='PENDING')  # PENDING, PROCESSED, ERROR
    error_message = Column(Text)

class ProcessingQueue(Base):
    __tablename__ = 'processing_queue'

    id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(Integer, nullable=False)
    task_type = Column(String(50), nullable=False)  # EXTRACT, CLASSIFY, SUMMARIZE
    priority = Column(Integer, default=1)
    status = Column(String(50), default='QUEUED')
    created_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime)

# Global engine and session factory
_engine = None
_session_factory = None

def get_engine():
    """Get or create database engine with proper PostgreSQL configuration"""
    global _engine
    
    if _engine is None:
        database_url = os.getenv('DATABASE_URL', '')
        
        # PostgreSQL-specific configuration
        if database_url.startswith('postgresql://') or database_url.startswith('postgres://'):
            logger.info("Configuring PostgreSQL connection...")
            
            # Convert postgres:// to postgresql:// if needed (for compatibility)
            if database_url.startswith('postgres://'):
                database_url = database_url.replace('postgres://', 'postgresql://', 1)
            
            engine_kwargs = {
                'poolclass': QueuePool,
                'pool_size': int(os.getenv('DB_POOL_SIZE', 10)),
                'pool_timeout': int(os.getenv('DB_POOL_TIMEOUT', 30)),
                'pool_recycle': int(os.getenv('DB_POOL_RECYCLE', 3600)),
                'pool_pre_ping': True,  # Verify connections before use
                'echo': os.getenv('DB_ECHO', 'False').lower() == 'true',
                'connect_args': {
                    'sslmode': 'require',
                    'connect_timeout': 10,
                    'application_name': 'KMRL_Document_System'
                }
            }
            
            _engine = create_engine(database_url, **engine_kwargs)
            logger.info("PostgreSQL engine created successfully")
            
        else:
            # SQLite configuration (fallback)
            logger.info("Using SQLite database (fallback)")
            _engine = create_engine(
                database_url, 
                echo=os.getenv('DB_ECHO', 'False').lower() == 'true',
                pool_pre_ping=True
            )
        
        logger.info(f"Active DATABASE_URL: {database_url}")
        
        # Create tables
        try:
            Base.metadata.create_all(_engine)
            logger.info("Database tables created/verified successfully")
        except Exception as e:
            logger.error(f"Failed to create database tables: {e}")
            raise
    
    return _engine

def get_session_factory():
    """Get or create session factory"""
    global _session_factory
    
    if _session_factory is None:
        engine = get_engine()
        _session_factory = sessionmaker(bind=engine)
    
    return _session_factory

# Database connection
def get_database_session():
    """Get a database session with proper error handling"""
    try:
        session_factory = get_session_factory()
        return session_factory()
    except Exception as e:
        logger.error(f"Failed to create database session: {e}")
        raise

def test_database_connection():
    """Test database connection"""
    try:
        db_session = get_database_session()
        # Simple test query
        result = db_session.execute(text('SELECT 1')).scalar()
        db_session.close()
        logger.info("Database connection test successful")
        return True
    except Exception as e:
        logger.error(f"Database connection test failed: {e}")
        return False

if not test_database_connection():
    logger.error("Database connection failed. Check DATABASE_URL.")
