#!/usr/bin/env python3
"""
Direct Document Processing Script
Processes specific documents to generate summaries and analysis
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from dispatcher import EnhancedDocumentDispatcher

def process_documents_for_summaries():
    """Process all documents in watch directories and generate summaries"""
    
    # Initialize the enhanced dispatcher
    dispatcher = EnhancedDocumentDispatcher()
    
    # Files to process
    files_to_process = [
        './watch_scans/Gulshan.pdf',
        './watch_scans/New_Document.pdf', 
        './watch_uploads/Gulshan.pdf',
        './watch_cad/Gulshan.pdf'
    ]
    
    processed_documents = []
    
    print("🚀 Starting Document Processing for Summaries")
    print("=" * 60)
    
    for filepath in files_to_process:
        if not os.path.exists(filepath):
            print(f"⚠️ File not found: {filepath}")
            continue
            
        print(f"\n📄 Processing: {os.path.basename(filepath)}")
        print("-" * 40)
        
        # Prepare metadata
        metadata = {
            'channel': 'DIRECT_PROCESSING',
            'uploaded_by': 'admin',
            'source_directory': os.path.dirname(filepath)
        }
        
        # Process the file
        result = dispatcher.process_file_enhanced(filepath, metadata)
        
        if result['status'] == 'SUCCESS':
            doc_id = result['document_id']
            print(f"✅ Successfully processed - Document ID: {doc_id}")
            print(f"📂 Department: {result.get('department', 'UNKNOWN')}")
            
            # Display processing steps
            if result.get('processing_steps'):
                print("🔄 Processing Steps:")
                for step in result['processing_steps'][-3:]:  # Show last 3 steps
                    print(f"   • {step}")
            
            # Display ML results if available
            if result.get('ml_results'):
                ml_results = result['ml_results']
                
                if 'summary' in ml_results:
                    summary_data = ml_results['summary']
                    print(f"\n📝 SUMMARY ({summary_data.get('method', 'unknown')} method):")
                    print(f"   {summary_data.get('summary', 'No summary generated')}")
                    
                    if summary_data.get('key_points'):
                        print(f"\n🔑 Key Points:")
                        for point in summary_data['key_points']:
                            print(f"   • {point}")
                
                if 'compliance' in ml_results:
                    compliance_data = ml_results['compliance']
                    print(f"\n📋 Compliance Analysis:")
                    print(f"   Status: {compliance_data.get('compliance_status', 'UNKNOWN')}")
                    print(f"   Risk Level: {compliance_data.get('risk_level', 'LOW')}")
                    
                    if compliance_data.get('recommendations'):
                        print(f"   Recommendations:")
                        for rec in compliance_data['recommendations'][:2]:
                            print(f"   • {rec}")
            
            processed_documents.append({
                'id': doc_id,
                'filename': os.path.basename(filepath),
                'department': result.get('department'),
                'status': result['status']
            })
            
        else:
            print(f"❌ Processing failed: {result.get('error', 'Unknown error')}")
    
    # Summary of all processed documents
    print(f"\n" + "=" * 60)
    print(f"📊 PROCESSING SUMMARY")
    print(f"=" * 60)
    print(f"Total documents processed: {len(processed_documents)}")
    
    if processed_documents:
        print(f"\n✅ Successfully Processed Documents:")
        for doc in processed_documents:
            print(f"   • ID {doc['id']}: {doc['filename']} ({doc['department']})")
        
        # Show system statistics
        stats = dispatcher.get_stats()
        print(f"\n🤖 ML Processing Statistics:")
        print(f"   • Summaries generated: {stats.get('ml_summaries', 0)}")
        print(f"   • Compliance reports: {stats.get('compliance_reports', 0)}")
        print(f"   • Total successful: {stats.get('successful', 0)}")
        
        print(f"\n💡 Next Steps:")
        print(f"   • Use 'python main.py summary <doc_id>' to get detailed summaries")
        print(f"   • Use 'python main.py compliance <doc_id>' for compliance analysis")
        print(f"   • Use 'python main.py search \"<query>\"' for semantic search")
        print(f"   • Use 'python main.py dashboard' for management overview")
    
    return processed_documents

if __name__ == "__main__":
    process_documents_for_summaries()