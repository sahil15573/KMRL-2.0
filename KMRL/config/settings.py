# Configuration for KMRL Document Ingestion System
import os
from typing import Dict, List, Any

# Database Configuration
DATABASE_CONFIG = {
    'url': os.getenv('DATABASE_URL', 'sqlite:///kmrl_documents.db'),
    'pool_size': int(os.getenv('DB_POOL_SIZE', '10')),
    'pool_timeout': int(os.getenv('DB_POOL_TIMEOUT', '30')),
    'pool_recycle': int(os.getenv('DB_POOL_RECYCLE', '3600')),
    'echo': os.getenv('DB_ECHO', 'False').lower() == 'true'
}

# Channel Configurations
CHANNEL_CONFIG = {
    'email': {
        'enabled': os.getenv('EMAIL_ENABLED', 'true').lower() == 'true',
        'imap_host': os.getenv('IMAP_HOST', 'imap.gmail.com'),
        'imap_port': int(os.getenv('IMAP_PORT', '993')),
        'email': os.getenv('EMAIL_USERNAME', 'your_email@example.com'),
        'password': os.getenv('EMAIL_PASSWORD', 'your_password'),
        'staging_dir': './staging/email',
        'processed_emails_file': './processed_emails.txt',
        'max_attachment_size_mb': int(os.getenv('MAX_ATTACHMENT_SIZE', '50')),
        'filters': {
            # 'from': 'sender@example.com',
            # 'subject': 'Important',
            # 'since': '01-Sep-2025'
        }
    },
    
    'file_watcher': {
        'enabled': os.getenv('FILE_WATCHER_ENABLED', 'true').lower() == 'true',
        'watch_directories': [
            './watch_scans',      # Scanned documents
            './watch_uploads',    # Manual uploads
            './watch_cad'        # CAD files
        ],
        'staging_dir': './staging/file_watcher',
        'recursive': True,
        'ignore_patterns': ['*.tmp', '*.lock', '.DS_Store', 'Thumbs.db'],
        'min_file_age_seconds': 5  # Wait before processing to avoid partial files
    },
    
    'manual_upload': {
        'enabled': os.getenv('MANUAL_UPLOAD_ENABLED', 'true').lower() == 'true',
        'upload_directory': './uploads',
        'staging_dir': './staging/manual'
    },
    
    'sharepoint': {
        'enabled': os.getenv('SHAREPOINT_ENABLED', 'false').lower() == 'true',
        'site_url': os.getenv('SHAREPOINT_SITE_URL', ''),
        'library_name': os.getenv('SHAREPOINT_LIBRARY', 'Documents'),
        'staging_dir': './staging/sharepoint',
        'client_id': os.getenv('SHAREPOINT_CLIENT_ID', ''),
        'client_secret': os.getenv('SHAREPOINT_CLIENT_SECRET', ''),
        'tenant_id': os.getenv('SHAREPOINT_TENANT_ID', '')
    }
}

# Processing Configuration
PROCESSING_CONFIG = {
    'batch_size': int(os.getenv('BATCH_SIZE', '10')),
    'max_file_size_mb': int(os.getenv('MAX_FILE_SIZE', '50')),
    'supported_extensions': ['.pdf', '.docx', '.doc', '.jpg', '.jpeg', '.png', '.tiff', '.dwg', '.dxf', '.txt', '.csv', '.xlsx'],
    'ocr_languages': os.getenv('OCR_LANGUAGES', 'eng+mal'),  # English + Malayalam
    'cleanup_staging': os.getenv('CLEANUP_STAGING', 'true').lower() == 'true',
    'processing_interval_seconds': int(os.getenv('PROCESSING_INTERVAL', '30')),
    'retry_attempts': int(os.getenv('RETRY_ATTEMPTS', '3')),
    'retry_delay_seconds': int(os.getenv('RETRY_DELAY', '5')),
    'parallel_processing': os.getenv('PARALLEL_PROCESSING', 'true').lower() == 'true',
    'max_workers': int(os.getenv('MAX_WORKERS', '4'))
}

# Logging Configuration
LOGGING_CONFIG = {
    'level': 'INFO',
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    'file': './logs/document_ingestion.log'
}
