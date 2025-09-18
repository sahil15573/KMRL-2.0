#!/usr/bin/env python3
"""
KMRL Document Ingestion System - Main Orchestrator
Coordinates all channels, processing, and storage with ML capabilities
"""

import os
import sys
import time
import logging
import signal
from typing import Dict, Any, Optional
from datetime import datetime

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.settings import CHANNEL_CONFIG, PROCESSING_CONFIG, LOGGING_CONFIG
from channels.channel_workers import ChannelManager
from dispatcher import DocumentDispatcher, EnhancedDocumentDispatcher

# Constants
ML_NOT_AVAILABLE_MSG = "❌ ML capabilities not available"

class DocumentIngestionOrchestrator:
    """Main orchestrator for the document ingestion system with ML capabilities"""

    def __init__(self, use_ml: bool = True):
        self.logger = None  # Initialize before setup_logging
        self.setup_logging()
        self.setup_directories()

        self.channel_manager = ChannelManager(CHANNEL_CONFIG)
        
        # Use enhanced dispatcher with ML capabilities
        if use_ml:
            try:
                self.dispatcher = EnhancedDocumentDispatcher()
                self.ml_enabled = getattr(self.dispatcher, 'ml_enabled', False)
                if self.ml_enabled:
                    self.logger.info("✅ ML capabilities enabled")
                else:
                    self.logger.warning("⚠️ ML capabilities initialized but not fully enabled")
            except Exception as e:
                self.logger.warning(f"Failed to initialize ML dispatcher: {e}")
                self.logger.info("Falling back to basic dispatcher")
                self.dispatcher = DocumentDispatcher()
                self.ml_enabled = False
        else:
            self.dispatcher = DocumentDispatcher()
            self.ml_enabled = False

        self.running = True
        self.processing_interval = PROCESSING_CONFIG.get('processing_interval_seconds', 30)

        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)

        self.logger.info(f"Document Ingestion System initialized (ML: {'enabled' if self.ml_enabled else 'disabled'})")

    def setup_logging(self):
        """Setup logging configuration"""
        log_dir = os.path.dirname(LOGGING_CONFIG.get('file', './logs/document_ingestion.log'))
        os.makedirs(log_dir, exist_ok=True)

        # Clear existing handlers to avoid duplicates
        logging.getLogger().handlers.clear()
        
        logging.basicConfig(
            level=getattr(logging, LOGGING_CONFIG.get('level', 'INFO')),
            format=LOGGING_CONFIG.get('format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s'),
            handlers=[
                logging.FileHandler(LOGGING_CONFIG.get('file', './logs/document_ingestion.log')),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        self.logger = logging.getLogger(__name__)

    def setup_directories(self):
        """Create necessary directories"""
        directories = [
            './staging',
            './logs',
            './uploads',
            './watch_scans',
            './watch_uploads', 
            './watch_cad'
        ]

        for directory in directories:
            os.makedirs(directory, exist_ok=True)

    def signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        self.logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.running = False

    def run_once(self):
        """Run one processing cycle"""
        self.logger.info("Starting processing cycle...")

        try:
            # Get new files from all channels
            new_files = self.channel_manager.process_all_channels()

            if new_files:
                self.logger.info(f"Found {len(new_files)} new files to process")
                return self._process_file_batches(new_files)
            else:
                self.logger.debug("No new files found in current cycle")
                return {'processed': 0, 'successful': 0, 'failed': 0}

        except Exception as e:
            self.logger.error(f"Error in processing cycle: {e}", exc_info=True)
            return {'processed': 0, 'successful': 0, 'failed': 0}

    def _process_file_batches(self, new_files):
        """Process files in batches for optimal results"""
        batch_size = PROCESSING_CONFIG.get('batch_size', 10)
        total_successful = 0
        total_failed = 0

        for i in range(0, len(new_files), batch_size):
            batch = new_files[i:i + batch_size]
            batch_num = i//batch_size + 1
            self.logger.info(f"Processing batch {batch_num} ({len(batch)} files)")

            # Process batch with enhanced error handling
            if self.ml_enabled:
                results = self._process_batch_with_ml(batch)
            else:
                results = self.dispatcher.process_batch(batch)

            # Analyze batch results
            successful = sum(1 for r in results if r.get('status') == 'SUCCESS')
            failed = len(results) - successful
            
            total_successful += successful
            total_failed += failed

            self.logger.info(f"Batch {batch_num} complete: {successful} successful, {failed} failed")

            # Log detailed errors for failed files
            self._log_processing_errors(results)

        return {
            'processed': len(new_files),
            'successful': total_successful, 
            'failed': total_failed
        }

    def _process_batch_with_ml(self, batch):
        """Process batch with ML capabilities and enhanced error handling"""
        results = []
        for file_info in batch:
            try:
                result = self.dispatcher.process_file_enhanced(
                    file_info['filepath'], 
                    file_info['metadata']
                )
                results.append(result)
                
                # Log ML processing details
                if result.get('status') == 'SUCCESS' and result.get('ml_results'):
                    ml_results = result['ml_results']
                    if 'summary' in ml_results:
                        self.logger.debug(f"Generated summary for {file_info['filepath']}")
                    if 'compliance' in ml_results:
                        self.logger.debug(f"Compliance status: {ml_results['compliance'].get('compliance_status', 'UNKNOWN')}")
                        
            except Exception as e:
                self.logger.error(f"Error processing {file_info['filepath']}: {e}")
                results.append({
                    'status': 'FAILED',
                    'filepath': file_info['filepath'],
                    'error': str(e)
                })
        return results

    def _log_processing_errors(self, results):
        """Log detailed error information for failed processing"""
        failed_results = [r for r in results if r.get('status') != 'SUCCESS']
        for result in failed_results:
            filepath = result.get('filepath', 'Unknown file')
            error = result.get('error', 'Unknown error')
            self.logger.error(f"Failed to process {filepath}: {error}")

    def run_continuous(self):
        """Run the system continuously"""
        self.logger.info(f"Starting continuous processing (interval: {self.processing_interval}s)")

        while self.running:
            cycle_start = time.time()

            try:
                self.run_once()
            except KeyboardInterrupt:
                self.logger.info("Received keyboard interrupt, shutting down...")
                break
            except Exception as e:
                self.logger.error(f"Unexpected error: {e}", exc_info=True)

            # Wait for next cycle
            cycle_duration = time.time() - cycle_start
            sleep_time = max(0, self.processing_interval - cycle_duration)

            if sleep_time > 0:
                time.sleep(sleep_time)

        self.shutdown()

    def shutdown(self):
        """Shutdown the system gracefully"""
        self.logger.info("Shutting down...")

        try:
            self.channel_manager.stop_all()
            stats = self.dispatcher.get_stats()
            self.logger.info(f"Final processing stats: {stats}")
        except Exception as e:
            self.logger.error(f"Error during shutdown: {e}")

        self.logger.info("Shutdown complete")

    def print_status(self):
        """Print system status and statistics"""
        stats = self.dispatcher.get_stats()

        print("\n" + "="*50)
        print("KMRL DOCUMENT INGESTION SYSTEM STATUS")
        print("="*50)
        print(f"ML Capabilities: {'✅ Enabled' if self.ml_enabled else '❌ Disabled'}")
        print(f"Total processed: {stats['total_processed']}")
        print(f"Successful: {stats['successful']}")
        print(f"Failed: {stats['failed']}")

        if self.ml_enabled:
            print("\n🤖 ML Processing:")
            print(f"  Summaries generated: {stats.get('ml_summaries', 0)}")
            print(f"  Compliance reports: {stats.get('compliance_reports', 0)}")
            print(f"  Alerts generated: {stats.get('alerts_generated', 0)}")

        if stats['by_channel']:
            print("\nBy Channel:")
            for channel, count in stats['by_channel'].items():
                print(f"  {channel}: {count}")

        if stats['by_type']:
            print("\nBy File Type:")
            for file_type, count in stats['by_type'].items():
                print(f"  {file_type}: {count}")

        if stats['by_department']:
            print("\nBy Department:")
            for dept, count in stats['by_department'].items():
                print(f"  {dept}: {count}")

        print("="*50 + "\n")

    def semantic_search(self, query: str, department: str = None, limit: int = 10):
        """Perform semantic search"""
        if not self.ml_enabled:
            print(ML_NOT_AVAILABLE_MSG)
            return

        print(f"\n🔍 Semantic Search: '{query}'")
        print("-" * 50)

        try:
            results = self.dispatcher.intelligent_search(
                query=query,
                department=department,
                limit=limit,
                use_semantic=True
            )

            print(f"📊 Found {len(results['results'])} relevant documents")
            print(f"🔧 Search method: {results.get('search_method', 'unknown')}")

            for i, result in enumerate(results['results'][:5], 1):
                doc = result['document']
                similarity = result['similarity_score']
                relevance = result['relevance']
                
                print(f"  {i}. {doc['filename']} ({doc['department']})")
                print(f"     Similarity: {similarity:.3f} | Relevance: {relevance}")

            if results.get('summary_alerts'):
                print(f"\n🚨 ALERTS GENERATED ({len(results['summary_alerts'])}):")
                for alert in results['summary_alerts']:
                    print(f"  ⚠️ {alert['severity']} - {alert['alert_type']}")
                    print(f"     {alert['description']}")

        except Exception as e:
            print(f"❌ Search failed: {e}")

    def show_dashboard(self, days: int = 7):
        """Show management dashboard"""
        if not self.ml_enabled:
            print(ML_NOT_AVAILABLE_MSG)
            return

        print(f"\n📈 MANAGEMENT DASHBOARD (Last {days} days)")
        print("=" * 60)

        try:
            dashboard = self.dispatcher.get_alert_dashboard(days_back=days)
            
            print(f"📅 Period: {dashboard['period']}")
            print(f"📄 Total Documents: {dashboard['total_documents']}")
            
            print("\n🏢 By Department:")
            for dept, count in dashboard['by_department'].items():
                print(f"   • {dept}: {count} documents")
            
            print("\n📋 Compliance Summary:")
            for status, count in dashboard['compliance_summary'].items():
                print(f"   • {status}: {count} documents")
            
            print("\n🤖 ML Insights:")
            ml_insights = dashboard['ml_insights']
            print(f"   • Summaries generated: {ml_insights['summaries_generated']}")
            print(f"   • Compliance reports: {ml_insights['compliance_reports']}")
            print(f"   • Alerts found: {ml_insights['alerts_found']}")
            print(f"   • High-risk documents: {ml_insights['high_risk_documents']}")
            
            if dashboard['high_risk_documents']:
                print("\n🚨 HIGH-RISK DOCUMENTS:")
                for doc in dashboard['high_risk_documents'][:5]:
                    print(f"   ⚠️ {doc['filename']} ({doc['department']})")
                    print(f"      Risk: {doc['risk_level']} | Status: {doc['compliance_status']}")

        except Exception as e:
            print(f"❌ Dashboard generation failed: {e}")

def main():
    """Main entry point"""
    if len(sys.argv) > 1:
        command = sys.argv[1]

        orchestrator = DocumentIngestionOrchestrator()

        if command == "run":
            # Run continuously
            orchestrator.run_continuous()

        elif command == "once":
            # Run once and exit
            orchestrator.run_once()
            orchestrator.print_status()

        elif command == "status":
            # Show status only
            orchestrator.print_status()

        elif command == "search":
            # Semantic search
            if len(sys.argv) < 3:
                print("Usage: python main.py search <query> [department]")
                return
            
            query = sys.argv[2]
            department = sys.argv[3] if len(sys.argv) > 3 else None
            orchestrator.semantic_search(query, department)

        elif command == "dashboard":
            # Show dashboard
            days = int(sys.argv[2]) if len(sys.argv) > 2 else 7
            orchestrator.show_dashboard(days)

        elif command == "summary":
            # Generate summary for document
            if len(sys.argv) < 3:
                print("Usage: python main.py summary <document_id>")
                return
            
            doc_id = int(sys.argv[2])
            if not orchestrator.ml_enabled:
                print(ML_NOT_AVAILABLE_MSG)
                return

            try:
                summary = orchestrator.dispatcher.generate_document_summary(doc_id)
                if 'error' in summary:
                    print(f"❌ Error: {summary['error']}")
                else:
                    print(f"\n📝 SUMMARY (Document ID: {doc_id})")
                    print("-" * 40)
                    print(summary.get('summary', 'No summary available'))
                    
                    if summary.get('key_points'):
                        print(f"\n🔍 Key Points:")
                        for point in summary['key_points']:
                            print(f"  • {point}")
            except Exception as e:
                print(f"❌ Summary generation failed: {e}")

        elif command == "compliance":
            # Generate compliance report for document
            if len(sys.argv) < 3:
                print("Usage: python main.py compliance <document_id>")
                return
            
            doc_id = int(sys.argv[2])
            if not orchestrator.ml_enabled:
                print(ML_NOT_AVAILABLE_MSG)
                return

            try:
                compliance = orchestrator.dispatcher.generate_compliance_analysis(doc_id)
                if 'error' in compliance:
                    print(f"❌ Error: {compliance['error']}")
                else:
                    print(f"\n📋 COMPLIANCE ANALYSIS (Document ID: {doc_id})")
                    print("-" * 50)
                    print(f"Status: {compliance.get('compliance_status', 'UNKNOWN')}")
                    print(f"Risk Level: {compliance.get('risk_level', 'LOW')}")
                    print(f"Timeline: {compliance.get('timeline', 'N/A')} days")
                    
                    if compliance.get('recommendations'):
                        print(f"\nRecommendations:")
                        for rec in compliance['recommendations']:
                            print(f"  • {rec}")
            except Exception as e:
                print(f"❌ Compliance analysis failed: {e}")

        elif command == "test":
            # Test mode - check configuration and connections
            print("Testing system configuration...")

            # Test database connection
            try:
                from database.models import get_database_session
                session = get_database_session()
                session.close()
                print("✅ Database connection: OK")
            except Exception as e:
                print(f"❌ Database connection: FAILED - {e}")

            # Test file detection
            try:
                from utils.file_detector import FileTypeDetector
                detector = FileTypeDetector()
                print("✅ File type detector: OK")
            except Exception as e:
                print(f"❌ File type detector: FAILED - {e}")

            # Test extractors
            try:
                from extractors.extractors import ExtractorFactory
                extractor = ExtractorFactory.get_extractor('PDF')
                print("✅ Extractors: OK")
            except Exception as e:
                print(f"❌ Extractors: FAILED - {e}")

            # Test classifier
            try:
                from classifiers.department_classifier import DepartmentClassifier
                classifier = DepartmentClassifier()
                print("✅ Department classifier: OK")
            except Exception as e:
                print(f"❌ Department classifier: FAILED - {e}")

            # Test ML capabilities
            try:
                from ml_services.ml_processor import MLDocumentProcessor
                ml_processor = MLDocumentProcessor()
                print("✅ ML processor: OK")
            except Exception as e:
                print(f"⚠️ ML processor: NOT AVAILABLE - {e}")

            orchestrator.print_status()

        elif command == "demo":
            # Run ML demo
            print("🧠 Running ML Demo...")
            try:
                import subprocess
                subprocess.run([sys.executable, "ml_demo.py"])
            except Exception as e:
                print(f"❌ Demo failed: {e}")

        else:
            print(f"Unknown command: {command}")
            print("Available commands: run, once, status, search, dashboard, summary, compliance, test, demo")

    else:
        print("🧠 KMRL ML-Enhanced Document Ingestion System")
        print("Usage: python main.py <command>")
        print("\nBasic Commands:")
        print("  run         - Run continuously")
        print("  once        - Run once and exit")
        print("  status      - Show current status")
        print("  test        - Test system configuration")
        print("\nML Commands:")
        print("  search <query> [dept]     - Semantic search")
        print("  dashboard [days]          - Management dashboard")
        print("  summary <doc_id>          - Generate document summary")
        print("  compliance <doc_id>       - Generate compliance report") 
        print("  demo                      - Run ML capabilities demo")
        print("\nExamples:")
        print("  python main.py search 'safety incident' SAFETY")
        print("  python main.py dashboard 30")
        print("  python main.py summary 123")

if __name__ == "__main__":
    main()
