import os
import json
from datetime import datetime
from typing import Dict, List, Any
from sqlalchemy.orm import Session
import numpy as np

def numpy_to_native(obj):
    if isinstance(obj, dict):
        return {k: numpy_to_native(v) for k,v in obj.items()}
    elif isinstance(obj, list):
        return [numpy_to_native(i) for i in obj]
    elif isinstance(obj, np.generic):
        return obj.item()
    else:
        return obj

# Import our modules
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.models import Document, ProcessingQueue, get_database_session
from utils.file_detector import FileTypeDetector
from extractors.extractors import ExtractorFactory
from classifiers.department_classifier import DepartmentClassifier

# Import ML services
try:
    from ml_services.ml_processor import MLDocumentProcessor
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False
    print("⚠️ ML services not available - install dependencies: pip install transformers sentence-transformers torch")

class EnhancedDocumentDispatcher:
    """Enhanced dispatcher with ML capabilities for summarization, compliance, and semantic search"""

    def __init__(self):
        self.file_detector = FileTypeDetector()
        self.department_classifier = DepartmentClassifier()
        
        # Initialize ML processor if available
        if ML_AVAILABLE:
            try:
                self.ml_processor = MLDocumentProcessor()
                self.ml_enabled = True
                print("🧠 ML capabilities enabled")
            except Exception as e:
                print(f"⚠️ ML processor initialization failed: {e}")
                self.ml_processor = None
                self.ml_enabled = False
        else:
            self.ml_processor = None
            self.ml_enabled = False
            
        self.processing_stats = {
            'total_processed': 0,
            'successful': 0,
            'failed': 0,
            'by_channel': {},
            'by_type': {},
            'by_department': {},
            'ml_summaries': 0,
            'compliance_reports': 0,
            'alerts_generated': 0
        }

    def process_file_enhanced(self, filepath: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Enhanced file processing with ML capabilities"""
        result = {
            'filepath': filepath,
            'status': 'PROCESSING',
            'document_id': None,
            'error': None,
            'processing_steps': [],
            'ml_results': {}
        }
        
        try:
            # Step 1: File type detection
            file_type, mime_type = self.file_detector.detect_file_type(filepath)
            result['processing_steps'].append(f"Detected file type: {file_type} ({mime_type})")
            
            if not self.file_detector.is_supported_type(file_type):
                result['status'] = 'UNSUPPORTED'
                result['error'] = f"File type {file_type} is not supported"
                return result
            
            # Step 2: Create database record
            db_session = get_database_session()
            try:
                document = Document(
                    filename=os.path.basename(filepath),
                    original_path=filepath,
                    file_type=file_type,
                    mime_type=mime_type,
                    channel=metadata.get('channel', 'UNKNOWN'),
                    meta_data=json.dumps(metadata),
                    status='PROCESSING'
                )
                
                db_session.add(document)
                db_session.commit()
                result['document_id'] = document.id
                result['processing_steps'].append(f"Created database record: ID {document.id}")
                
            except Exception as e:
                db_session.rollback()
                raise e
            
            # Step 3: Text extraction
            try:
                extractor = ExtractorFactory.get_extractor(file_type)
                extraction_result = extractor.extract(filepath)
                
                extracted_text = extraction_result.get('text', '')
                extraction_metadata = extraction_result.get('metadata', {})
                
                result['processing_steps'].append(f"Extracted {len(extracted_text)} characters")
                
                if 'error' in extraction_metadata:
                    result['processing_steps'].append(f"Extraction warning: {extraction_metadata['error']}")
                
            except Exception as e:
                result['status'] = 'EXTRACTION_FAILED'
                result['error'] = f"Text extraction failed: {str(e)}"
                
                document.status = 'ERROR'
                document.error_message = result['error']
                db_session.commit()
                db_session.close()
                return result
            
            # Step 4: Department classification
            classification_result = self.department_classifier.classify(
                text=extracted_text,
                filename=os.path.basename(filepath),
                metadata={'file_type': file_type, **metadata}
            )
            
            department = classification_result.get('department', 'UNKNOWN')
            confidence = classification_result.get('confidence', 0.0)
            
            result['processing_steps'].append(
                f"Classified as {department} (confidence: {confidence:.2f})"
            )
            
            # Step 5: ML Processing (if enabled)
            if self.ml_enabled and extracted_text:
                result['processing_steps'].append("Starting ML processing...")
                
                # Document summarization
                try:
                    summary_result = self.ml_processor.summarize_document(extracted_text)
                    result['ml_results']['summary'] = summary_result
                    result['processing_steps'].append(f"Generated summary using {summary_result.get('method', 'unknown')} method")
                    self.processing_stats['ml_summaries'] += 1
                except Exception as e:
                    result['processing_steps'].append(f"Summary generation failed: {e}")
                
                # Compliance analysis
                try:
                    doc_data = {
                        'id': document.id,
                        'department': department,
                        'extracted_text': extracted_text,
                        'filename': os.path.basename(filepath)
                    }
                    compliance_result = self.ml_processor.generate_compliance_report(doc_data)
                    result['ml_results']['compliance'] = compliance_result
                    result['processing_steps'].append(f"Compliance analysis: {compliance_result.get('compliance_status', 'UNKNOWN')}")
                    self.processing_stats['compliance_reports'] += 1
                except Exception as e:
                    result['processing_steps'].append(f"Compliance analysis failed: {e}")
            
            # Step 6: Update database with final results
            document.extracted_text = extracted_text
            document.department = department
            document.status = 'PROCESSED'
            
            # Merge all metadata
            final_metadata = {
                **metadata,
                'extraction_metadata': extraction_metadata,
                'classification': classification_result,
                'ml_results': result.get('ml_results', {}),
                'processing_timestamp': datetime.utcnow().isoformat()
            }
            document.meta_data = json.dumps(final_metadata)
            
            db_session.commit()
            db_session.close()
            
            result['status'] = 'SUCCESS'
            result['department'] = department
            result['processing_steps'].append("Processing completed successfully")
            
            # Update stats
            self.processing_stats['total_processed'] += 1
            self.processing_stats['successful'] += 1
            self.update_stats(metadata.get('channel', 'UNKNOWN'), file_type, department, True)
            
            return result
            
        except Exception as e:
            result['status'] = 'ERROR'
            result['error'] = str(e)
            result['processing_steps'].append(f"Processing failed: {e}")
            
            # Update database if document was created
            if result.get('document_id'):
                db_session = get_database_session()
                try:
                    document = db_session.query(Document).filter_by(id=result['document_id']).first()
                    if document:
                        document.status = 'ERROR'
                        document.error_message = str(e)
                        db_session.commit()
                except:
                    pass
                finally:
                    db_session.close()
            
            self.processing_stats['failed'] += 1
            return result
    
    def intelligent_search(self, query: str, department: str = None, 
                          file_type: str = None, channel: str = None,
                          limit: int = 50, use_semantic: bool = True) -> Dict[str, Any]:
        """Enhanced search with semantic capabilities and alert generation"""
        
        # Get documents from database
        db_session = get_database_session()
        try:
            query_obj = db_session.query(Document)

            # Apply filters
            if department:
                query_obj = query_obj.filter(Document.department == department)
            if file_type:
                query_obj = query_obj.filter(Document.file_type == file_type)
            if channel:
                query_obj = query_obj.filter(Document.channel == channel)

            documents = query_obj.order_by(Document.processed_at.desc()).limit(limit * 2).all()  # Get more for semantic filtering

            # Convert to dict format for ML processing
            doc_list = []
            for doc in documents:
                doc_dict = {
                    'id': doc.id,
                    'filename': doc.filename,
                    'file_type': doc.file_type,
                    'channel': doc.channel,
                    'department': doc.department,
                    'extracted_text': doc.extracted_text,
                    'status': doc.status,
                    'processed_at': doc.processed_at,
                    'meta_data': json.loads(doc.meta_data) if doc.meta_data else {}
                }
                doc_list.append(doc_dict)
            
            # Use ML semantic search if available and requested
            if self.ml_enabled and use_semantic and query:
                search_results = self.ml_processor.semantic_search_and_alerts(query, doc_list, limit)
                
                # Update stats
                if search_results.get('individual_alerts'):
                    self.processing_stats['alerts_generated'] += len(search_results['individual_alerts'])

                    search_results = numpy_to_native(search_results)
                
                return search_results
            else:
                # Fallback to basic text search
                if query:
                    filtered_docs = [doc for doc in doc_list if query.lower() in doc.get('extracted_text', '').lower()]
                else:
                    filtered_docs = doc_list
                
                # Sort by relevance (simple keyword matching)
                if query:
                    for doc in filtered_docs:
                        doc['similarity_score'] = doc.get('extracted_text', '').lower().count(query.lower())
                    filtered_docs.sort(key=lambda x: x.get('similarity_score', 0), reverse=True)
                
                return {
                    'query': query,
                    'total_documents': len(doc_list),
                    'results': [{'document': doc, 'similarity_score': doc.get('similarity_score', 0), 'relevance': 'MEDIUM'} 
                               for doc in filtered_docs[:limit]],
                    'individual_alerts': [],
                    'summary_alerts': [],
                    'search_method': 'basic_text'
                }
                
        finally:
            db_session.close()
    
    def generate_document_summary(self, document_id: int) -> Dict[str, Any]:
        """Generate or retrieve summary for a specific document"""
        if not self.ml_enabled:
            return {'error': 'ML capabilities not available'}
        
        db_session = get_database_session()
        try:
            document = db_session.query(Document).filter_by(id=document_id).first()
            if not document:
                return {'error': 'Document not found'}
            
            # Check if summary already exists in metadata
            metadata = json.loads(document.meta_data) if document.meta_data else {}
            existing_summary = metadata.get('ml_results', {}).get('summary')
            
            if existing_summary:
                return {
                    'document_id': document_id,
                    'cached': True,
                    **existing_summary
                }
            
            # Generate new summary
            if document.extracted_text:
                summary_result = self.ml_processor.summarize_document(document.extracted_text)
                
                # Save to database
                metadata.setdefault('ml_results', {})['summary'] = summary_result
                document.meta_data = json.dumps(metadata)
                db_session.commit()
                
                return {
                    'document_id': document_id,
                    'cached': False,
                    **summary_result
                }
            else:
                return {'error': 'this is an image with no text'}
                
        finally:
            db_session.close()
    
    def generate_compliance_analysis(self, document_id: int) -> Dict[str, Any]:
        """Generate or retrieve compliance analysis for a specific document"""
        if not self.ml_enabled:
            return {'error': 'ML capabilities not available'}
        
        db_session = get_database_session()
        try:
            document = db_session.query(Document).filter_by(id=document_id).first()
            if not document:
                return {'error': 'Document not found'}
            
            # Check if compliance analysis already exists
            metadata = json.loads(document.meta_data) if document.meta_data else {}
            existing_compliance = metadata.get('ml_results', {}).get('compliance')
            
            if existing_compliance:
                return {
                    'document_id': document_id,
                    'cached': True,
                    **existing_compliance
                }
            
            # Generate new compliance analysis
            doc_data = {
                'id': document.id,
                'department': document.department,
                'extracted_text': document.extracted_text,
                'filename': document.filename
            }
            
            compliance_result = self.ml_processor.generate_compliance_report(doc_data)
            
            # Save to database
            metadata.setdefault('ml_results', {})['compliance'] = compliance_result
            document.meta_data = json.dumps(metadata)
            db_session.commit()
            
            return {
                'document_id': document_id,
                'cached': False,
                **compliance_result
            }
                
        finally:
            db_session.close()
    
    def get_alert_dashboard(self, days_back: int = 7) -> Dict[str, Any]:
        """Get comprehensive alert dashboard for management"""
        db_session = get_database_session()
        try:
            from datetime import timedelta
            cutoff_date = datetime.utcnow() - timedelta(days=days_back)
            
            # Get recent documents
            documents = db_session.query(Document).filter(
                Document.processed_at >= cutoff_date
            ).all()
            
            doc_list = []
            for doc in documents:
                doc_dict = {
                    'id': doc.id,
                    'filename': doc.filename,
                    'department': doc.department,
                    'extracted_text': doc.extracted_text,
                    'processed_at': doc.processed_at,
                    'meta_data': json.loads(doc.meta_data) if doc.meta_data else {}
                }
                doc_list.append(doc_dict)
            
            dashboard = {
                'period': f'Last {days_back} days',
                'total_documents': len(doc_list),
                'by_department': {},
                'high_risk_documents': [],
                'compliance_summary': {},
                'ml_insights': {
                    'summaries_generated': 0,
                    'compliance_reports': 0,
                    'alerts_found': 0
                }
            }
            
            # Analyze documents
            high_risk_count = 0
            compliance_stats = {'COMPLIANT': 0, 'PARTIALLY_COMPLIANT': 0, 'NON_COMPLIANT': 0, 'UNKNOWN': 0}
            
            for doc in doc_list:
                dept = doc['department']
                if dept not in dashboard['by_department']:
                    dashboard['by_department'][dept] = 0
                dashboard['by_department'][dept] += 1
                
                # Check ML results
                ml_results = doc.get('meta_data', {}).get('ml_results', {})
                
                if 'summary' in ml_results:
                    dashboard['ml_insights']['summaries_generated'] += 1
                
                if 'compliance' in ml_results:
                    dashboard['ml_insights']['compliance_reports'] += 1
                    compliance_status = ml_results['compliance'].get('compliance_status', 'UNKNOWN')
                    compliance_stats[compliance_status] = compliance_stats.get(compliance_status, 0) + 1
                    
                    risk_level = ml_results['compliance'].get('risk_level', 'LOW')
                    if risk_level in ['HIGH', 'CRITICAL']:
                        high_risk_count += 1
                        dashboard['high_risk_documents'].append({
                            'id': doc['id'],
                            'filename': doc['filename'],
                            'department': doc['department'],
                            'risk_level': risk_level,
                            'compliance_status': compliance_status,
                            'action_required': ml_results['compliance'].get('action_required', [])
                        })
            
            dashboard['compliance_summary'] = compliance_stats
            dashboard['ml_insights']['high_risk_documents'] = high_risk_count
            
            # Generate alerts using ML if available
            if self.ml_enabled and doc_list:
                # Run semantic search for common risk terms
                risk_queries = ['urgent', 'critical', 'failure', 'violation', 'emergency']
                
                for query in risk_queries:
                    search_result = self.ml_processor.semantic_search_and_alerts(query, doc_list, 5)
                    if search_result.get('summary_alerts'):
                        dashboard['ml_insights']['alerts_found'] += len(search_result['summary_alerts'])
            
            return dashboard
            
        finally:
            db_session.close()

    # ...existing methods...
    def update_stats(self, channel: str, file_type: str, department: str, success: bool):
        """Update processing statistics"""
        if success:
            self.processing_stats['successful'] += 1
        else:
            self.processing_stats['failed'] += 1

        # Update by channel
        if channel not in self.processing_stats['by_channel']:
            self.processing_stats['by_channel'][channel] = 0
        self.processing_stats['by_channel'][channel] += 1

        # Update by type
        if file_type not in self.processing_stats['by_type']:
            self.processing_stats['by_type'][file_type] = 0
        self.processing_stats['by_type'][file_type] += 1

        # Update by department
        if department not in self.processing_stats['by_department']:
            self.processing_stats['by_department'][department] = 0
        self.processing_stats['by_department'][department] += 1

    def get_stats(self) -> Dict[str, Any]:
        """Get processing statistics"""
        return self.processing_stats.copy()

    def reset_stats(self):
        """Reset processing statistics"""
        self.processing_stats = {
            'total_processed': 0,
            'successful': 0,
            'failed': 0,
            'by_channel': {},
            'by_type': {},
            'by_department': {},
            'ml_summaries': 0,
            'compliance_reports': 0,
            'alerts_generated': 0
        }

# Backward compatibility - keep the original class name
class DocumentDispatcher(EnhancedDocumentDispatcher):
    """Backward compatible dispatcher"""
    
    def process_file(self, filepath: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Original process_file method for backward compatibility"""
        return self.process_file_enhanced(filepath, metadata)
    
    def search_documents(self, query: str = None, department: str = None, 
                        file_type: str = None, channel: str = None,
                        limit: int = 50) -> List[Dict[str, Any]]:
        """Original search method for backward compatibility"""
        search_result = self.intelligent_search(query, department, file_type, channel, limit, use_semantic=False)
        # Return only the results in the old format
        return [result['document'] for result in search_result.get('results', [])]
