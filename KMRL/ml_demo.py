#!/usr/bin/env python3
"""
ML-Enhanced KMRL Document Processing Demo
Demonstrates ML capabilities including summarization, compliance analysis, and semantic search
"""

import os
import sys
import json
from datetime import datetime
from pathlib import Path

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from dispatcher import DocumentDispatcher, EnhancedDocumentDispatcher
from ml_services.ml_processor import MLDocumentProcessor

def create_diverse_demo_files():
    """Create diverse demo files to showcase ML capabilities"""
    demo_files = []
    
    # Safety incident report
    safety_content = """
    INCIDENT REPORT - CRITICAL SAFETY VIOLATION
    Date: 15-09-2025
    Location: Aluva Metro Station - Platform 2
    Severity: CRITICAL
    
    A major safety incident occurred when a passenger fell into the track gap due to 
    platform edge door malfunction. Immediate action taken by station staff prevented 
    serious injury. Emergency services were called immediately.
    
    Root Cause Analysis:
    - Platform edge door sensor failure
    - Inadequate maintenance schedule
    - Staff training gap in emergency procedures
    
    Preventive Measures Required:
    1. Immediate inspection of all platform doors
    2. Enhanced maintenance protocol implementation  
    3. Emergency response training for all staff
    4. Installation of additional safety sensors
    
    Personnel Involved: Station Manager, Safety Officer, Maintenance Team
    Approved by: Safety Committee Head
    """
    
    safety_file = './demo_safety_incident.txt'
    with open(safety_file, 'w') as f:
        f.write(safety_content)
    demo_files.append(safety_file)
    
    # Financial compliance document
    finance_content = """
    PROCUREMENT INVOICE - URGENT PAYMENT
    Invoice No: KMRL/2025/0892
    Vendor: Metro Rail Equipment Pvt Ltd
    Amount: ₹15,50,000.00
    
    Budget Code: INFR-MAINT-2025
    GST Details: 18% - ₹2,79,000
    Total Amount: ₹18,29,000
    
    Description: Emergency replacement of signaling equipment at Edappally station
    following critical system failure. Urgent procurement required to restore
    normal operations.
    
    Payment Terms: 15 days from invoice date
    Approval Authority: GM approval required for amount exceeding ₹10 lakh
    
    URGENT: Payment deadline approaching - 20-09-2025
    Risk: Service disruption if not processed immediately
    
    Approved by: [PENDING GM APPROVAL]
    Finance Head: Reviewed and recommended for approval
    """
    
    finance_file = './demo_finance_urgent.txt' 
    with open(finance_file, 'w') as f:
        f.write(finance_content)
    demo_files.append(finance_file)
    
    # Regulatory compliance document
    regulatory_content = """
    REGULATORY COMPLIANCE NOTICE
    From: Commissioner of Railway Safety (CRS)
    To: KMRL Management
    Subject: Mandatory Safety Audit - Compliance Deadline
    
    Reference: CRS/KL/2025/AUDIT/447
    Date: 10-09-2025
    
    This is to inform that the mandatory quarterly safety audit is due for
    completion by 30-09-2025. Non-compliance may result in operational
    restrictions and penalty of ₹5,00,000.
    
    Required Documentation:
    - Safety management system review
    - Incident reporting compliance
    - Staff training records
    - Emergency response procedures
    - Asset maintenance schedules
    
    Inspection Team Visit: Scheduled for 25-09-2025
    Responsible Department: Safety & Operations
    
    CRITICAL: Only 15 days remaining for compliance submission
    Immediate action required to avoid penalties and service disruption.
    
    Contact: CRS Office - 0484-2345678
    """
    
    regulatory_file = './demo_regulatory_notice.txt'
    with open(regulatory_file, 'w') as f:
        f.write(regulatory_content)
    demo_files.append(regulatory_file)
    
    # Engineering maintenance report
    engineering_content = """
    MONTHLY MAINTENANCE REPORT - ROLLING STOCK
    Period: August 2025
    Department: Engineering - Rolling Stock
    
    Fleet Performance Summary:
    - Total trains in service: 24 units
    - Availability: 96.2% (target: 98%)
    - Unscheduled maintenance events: 8
    - Critical failures: 2 (air conditioning systems)
    
    Key Issues Identified:
    1. AC compressor failures in Train Sets 15 & 22
    2. Door mechanism problems in 3 train sets
    3. Brake system inspection due for 6 units
    
    Maintenance Actions Completed:
    - Preventive maintenance: 18 train sets
    - Component replacements: 45 items
    - Software updates: All units updated
    
    Budget Utilization: ₹8,75,000 (85% of monthly allocation)
    
    Recommendations:
    - Increase AC maintenance frequency during summer
    - Procure spare door actuators
    - Schedule brake system overhaul
    
    Next Review: 15-10-2025
    """
    
    engineering_file = './demo_engineering_report.txt'
    with open(engineering_file, 'w') as f:
        f.write(engineering_content)
    demo_files.append(engineering_file)
    
    print(f"Created {len(demo_files)} diverse demo files for ML testing")
    return demo_files

def demo_ml_summarization():
    """Demonstrate ML-powered document summarization"""
    print("\n" + "="*70)
    print("🤖 ML DOCUMENT SUMMARIZATION DEMO")
    print("="*70)
    
    try:
        # Initialize ML processor directly
        ml_processor = MLDocumentProcessor()
        
        demo_files = create_diverse_demo_files()
        
        for filepath in demo_files:
            print(f"\nProcessing: {os.path.basename(filepath)}")
            print("-" * 50)
            
            with open(filepath, 'r') as f:
                content = f.read()
            
            # Generate summary
            summary_result = ml_processor.summarize_document(content)
            
            print(f"📄 Original length: {len(content)} characters")
            print(f"📝 Summary length: {len(summary_result.get('summary', ''))} characters")
            print(f"🔧 Method: {summary_result.get('method', 'unknown')}")
            print(f"📊 Confidence: {summary_result.get('confidence', 0):.2f}")
            
            print(f"\n💡 Summary:")
            print(f"   {summary_result.get('summary', 'No summary generated')}")
            
            if summary_result.get('key_points'):
                print(f"\n🔍 Key Points:")
                for point in summary_result['key_points']:
                    print(f"   • {point}")
    
    except Exception as e:
        print(f"❌ ML Summarization failed: {e}")
        print("💡 Tip: Install ML dependencies with: pip install transformers sentence-transformers torch")

def demo_compliance_analysis():
    """Demonstrate compliance analysis and risk assessment"""
    print("\n" + "="*70)
    print("📋 COMPLIANCE ANALYSIS & RISK ASSESSMENT DEMO")
    print("="*70)
    
    try:
        dispatcher = EnhancedDocumentDispatcher()
        
        if not dispatcher.ml_enabled:
            print("⚠️ ML capabilities not available. Install dependencies first.")
            return
        
        demo_files = create_diverse_demo_files()
        
        # Process files and generate compliance reports
        for filepath in demo_files:
            print(f"\nAnalyzing: {os.path.basename(filepath)}")
            print("-" * 50)
            
            # Process the file first
            metadata = {
                'channel': 'ML_DEMO',
                'uploaded_by': 'demo_script',
                'timestamp': datetime.now().isoformat()
            }
            
            result = dispatcher.process_file_enhanced(filepath, metadata)
            
            if result['status'] == 'SUCCESS' and 'compliance' in result.get('ml_results', {}):
                compliance = result['ml_results']['compliance']
                
                print(f"🏢 Department: {result.get('department', 'N/A')}")
                print(f"✅ Compliance Status: {compliance.get('compliance_status', 'UNKNOWN')}")
                print(f"⚠️ Risk Level: {compliance.get('risk_level', 'LOW')}")
                print(f"⏰ Timeline: {compliance.get('timeline', 'N/A')} days")
                
                if compliance.get('missing_fields'):
                    print(f"❌ Missing Fields: {', '.join(compliance['missing_fields'])}")
                
                if compliance.get('recommendations'):
                    print(f"💡 Recommendations:")
                    for rec in compliance['recommendations']:
                        print(f"   • {rec}")
                
                if compliance.get('action_required'):
                    print(f"🚨 Actions Required: {', '.join(compliance['action_required'])}")
                
                if compliance.get('responsible_authority'):
                    print(f"👤 Approval Required: {compliance['responsible_authority']}")
            
    except Exception as e:
        print(f"❌ Compliance analysis failed: {e}")

def demo_semantic_search_alerts():
    """Demonstrate semantic search and intelligent alert generation"""
    print("\n" + "="*70)
    print("🔍 SEMANTIC SEARCH & INTELLIGENT ALERTS DEMO")
    print("="*70)
    
    try:
        dispatcher = EnhancedDocumentDispatcher()
        
        if not dispatcher.ml_enabled:
            print("⚠️ ML capabilities not available. Install dependencies first.")
            return
        
        # First, process some documents
        demo_files = create_diverse_demo_files()
        processed_docs = []
        
        print("Processing documents for search database...")
        for filepath in demo_files:
            metadata = {'channel': 'ML_DEMO', 'uploaded_by': 'demo_script'}
            result = dispatcher.process_file_enhanced(filepath, metadata)
            if result['status'] == 'SUCCESS':
                processed_docs.append(result['document_id'])
        
        print(f"Processed {len(processed_docs)} documents\n")
        
        # Demonstrate different types of searches
        search_queries = [
            {
                'query': 'safety critical incident emergency',
                'description': 'Safety-related incidents and emergencies'
            },
            {
                'query': 'financial budget payment urgent deadline', 
                'description': 'Financial documents with urgent deadlines'
            },
            {
                'query': 'compliance regulatory audit penalty',
                'description': 'Regulatory compliance and audit matters'
            },
            {
                'query': 'maintenance equipment failure critical',
                'description': 'Equipment maintenance and failures'
            }
        ]
        
        for search_info in search_queries:
            query = search_info['query']
            description = search_info['description']
            
            print(f"🔍 Search: {description}")
            print(f"Query: '{query}'")
            print("-" * 50)
            
            # Perform semantic search
            search_result = dispatcher.intelligent_search(
                query=query, 
                use_semantic=True, 
                limit=5
            )
            
            print(f"📊 Found {len(search_result['results'])} relevant documents")
            print(f"🔧 Search method: {search_result.get('search_method', 'unknown')}")
            
            # Show top results
            for i, result in enumerate(search_result['results'][:3], 1):
                doc = result['document']
                similarity = result['similarity_score']
                relevance = result['relevance']
                
                print(f"   {i}. {doc['filename']} ({doc['department']})")
                print(f"      Similarity: {similarity:.3f} | Relevance: {relevance}")
            
            # Show alerts if generated
            if search_result.get('summary_alerts'):
                print(f"\n🚨 ALERTS GENERATED ({len(search_result['summary_alerts'])}):")
                for alert in search_result['summary_alerts']:
                    severity = alert['severity']
                    alert_type = alert['alert_type']
                    count = alert['affected_documents']
                    departments = ', '.join(alert['departments'])
                    
                    print(f"   ⚠️ {severity} - {alert_type}")
                    print(f"      Affects {count} documents in {departments}")
                    print(f"      Action: {alert['recommended_action']}")
            
            print()
    
    except Exception as e:
        print(f"❌ Semantic search failed: {e}")

def demo_alert_dashboard():
    """Demonstrate management alert dashboard"""
    print("\n" + "="*70)
    print("📈 MANAGEMENT ALERT DASHBOARD DEMO")
    print("="*70)
    
    try:
        dispatcher = EnhancedDocumentDispatcher()
        
        # Process some demo files first
        demo_files = create_diverse_demo_files()
        for filepath in demo_files:
            metadata = {'channel': 'DASHBOARD_DEMO', 'uploaded_by': 'system'}
            dispatcher.process_file_enhanced(filepath, metadata)
        
        # Get dashboard data
        dashboard = dispatcher.get_alert_dashboard(days_back=7)
        
        print(f"📅 Period: {dashboard['period']}")
        print(f"📄 Total Documents: {dashboard['total_documents']}")
        
        print(f"\n🏢 By Department:")
        for dept, count in dashboard['by_department'].items():
            print(f"   • {dept}: {count} documents")
        
        print(f"\n📋 Compliance Summary:")
        for status, count in dashboard['compliance_summary'].items():
            print(f"   • {status}: {count} documents")
        
        print(f"\n🤖 ML Insights:")
        ml_insights = dashboard['ml_insights']
        print(f"   • Summaries generated: {ml_insights['summaries_generated']}")
        print(f"   • Compliance reports: {ml_insights['compliance_reports']}")
        print(f"   • Alerts found: {ml_insights['alerts_found']}")
        print(f"   • High-risk documents: {ml_insights['high_risk_documents']}")
        
        if dashboard['high_risk_documents']:
            print(f"\n🚨 HIGH-RISK DOCUMENTS:")
            for doc in dashboard['high_risk_documents']:
                print(f"   ⚠️ {doc['filename']} ({doc['department']})")
                print(f"      Risk: {doc['risk_level']} | Status: {doc['compliance_status']}")
                if doc['action_required']:
                    print(f"      Actions: {', '.join(doc['action_required'])}")
    
    except Exception as e:
        print(f"❌ Dashboard generation failed: {e}")

def demo_individual_document_analysis():
    """Demonstrate individual document analysis features"""
    print("\n" + "="*70)
    print("🔬 INDIVIDUAL DOCUMENT ANALYSIS DEMO")
    print("="*70)
    
    try:
        dispatcher = EnhancedDocumentDispatcher()
        
        if not dispatcher.ml_enabled:
            print("⚠️ ML capabilities not available.")
            return
        
        # Process a demo file
        demo_files = create_diverse_demo_files()
        safety_file = demo_files[0]  # Use the safety incident file
        
        print(f"Analyzing: {os.path.basename(safety_file)}")
        
        metadata = {'channel': 'INDIVIDUAL_DEMO', 'uploaded_by': 'analyst'}
        result = dispatcher.process_file_enhanced(safety_file, metadata)
        
        if result['status'] == 'SUCCESS':
            doc_id = result['document_id']
            print(f"✅ Document processed successfully (ID: {doc_id})")
            
            # Get detailed summary
            print(f"\n📝 DETAILED SUMMARY:")
            summary = dispatcher.generate_document_summary(doc_id)
            if 'error' not in summary:
                print(f"   {summary.get('summary', 'No summary available')}")
                
                if summary.get('key_points'):
                    print(f"\n🔍 Key Points:")
                    for point in summary['key_points']:
                        print(f"   • {point}")
            
            # Get compliance analysis
            print(f"\n📋 COMPLIANCE ANALYSIS:")
            compliance = dispatcher.generate_compliance_analysis(doc_id)
            if 'error' not in compliance:
                print(f"   Status: {compliance.get('compliance_status', 'UNKNOWN')}")
                print(f"   Risk Level: {compliance.get('risk_level', 'LOW')}")
                print(f"   Timeline: {compliance.get('timeline', 'N/A')} days")
                
                if compliance.get('recommendations'):
                    print(f"   Recommendations:")
                    for rec in compliance['recommendations'][:3]:
                        print(f"     • {rec}")
    
    except Exception as e:
        print(f"❌ Individual analysis failed: {e}")

def demo_processing_stats():
    """Show enhanced processing statistics"""
    print("\n" + "="*70)
    print("📊 ENHANCED PROCESSING STATISTICS")
    print("="*70)
    
    try:
        dispatcher = EnhancedDocumentDispatcher()
        stats = dispatcher.get_stats()
        
        print(f"📄 Documents Processed:")
        print(f"   • Total: {stats['total_processed']}")
        print(f"   • Successful: {stats['successful']}")
        print(f"   • Failed: {stats['failed']}")
        
        print(f"\n🤖 ML Processing:")
        print(f"   • Summaries generated: {stats['ml_summaries']}")
        print(f"   • Compliance reports: {stats['compliance_reports']}")
        print(f"   • Alerts generated: {stats['alerts_generated']}")
        
        if stats['by_department']:
            print(f"\n🏢 By Department:")
            for dept, count in stats['by_department'].items():
                print(f"   • {dept}: {count}")
        
        if stats['by_type']:
            print(f"\n📁 By File Type:")
            for file_type, count in stats['by_type'].items():
                print(f"   • {file_type}: {count}")
        
    except Exception as e:
        print(f"❌ Stats retrieval failed: {e}")

def cleanup_demo_files():
    """Clean up demo files"""
    demo_files = [
        './demo_safety_incident.txt',
        './demo_finance_urgent.txt',
        './demo_regulatory_notice.txt',
        './demo_engineering_report.txt'
    ]
    
    for file in demo_files:
        try:
            if os.path.exists(file):
                os.remove(file)
        except:
            pass

def main():
    """Run comprehensive ML demo"""
    print("🧠 KMRL ML-ENHANCED DOCUMENT PROCESSING SYSTEM DEMO")
    print("="*70)
    print("This demo showcases advanced ML capabilities including:")
    print("• 📝 Intelligent document summarization")
    print("• 📋 Automated compliance analysis") 
    print("• 🔍 Semantic search with alert generation")
    print("• 📈 Management dashboard with insights")
    print("• 🔬 Individual document analysis")
    print()
    
    try:
        # Check if ML dependencies are available
        try:
            import transformers
            import sentence_transformers
            import torch
            print("✅ All ML dependencies available")
        except ImportError as e:
            print(f"⚠️ Missing ML dependencies: {e}")
            print("💡 Install with: pip install transformers sentence-transformers torch numpy")
            print("\n📖 Running basic demo without ML features...")
        
        # Run all demos
        demo_ml_summarization()
        demo_compliance_analysis()
        demo_semantic_search_alerts()
        demo_alert_dashboard()
        demo_individual_document_analysis()
        demo_processing_stats()
        
        print("\n" + "="*70)
        print("✅ ML DEMO COMPLETED SUCCESSFULLY!")
        print("="*70)
        print("🎯 Key ML Features Demonstrated:")
        print("• Document summarization with key point extraction")
        print("• Compliance analysis with risk assessment")
        print("• Semantic search with intelligent alerts")
        print("• Management dashboard with ML insights")
        print("• Individual document deep analysis")
        print()
        print("🚀 Your KMRL system now has advanced ML capabilities!")
        print("📚 Use 'python ml_demo.py' to see these features anytime")
        
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Cleanup
        cleanup_demo_files()

if __name__ == "__main__":
    main()