import os
import json
import numpy as np
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
import logging
from transformers import pipeline, AutoTokenizer, AutoModel
import torch
from sentence_transformers import SentenceTransformer
import warnings
warnings.filterwarnings("ignore")

class MLDocumentProcessor:
    """Advanced ML processing for documents including summarization, compliance, and semantic search"""
    
    def __init__(self):
        """Initialize ML models"""
        self.logger = logging.getLogger(__name__)
        
        # Initialize models
        self._load_models()
        
        # Compliance templates and rules
        self.compliance_rules = self._load_compliance_rules()
        
        # Alert keywords for different departments
        self.alert_keywords = self._load_alert_keywords()
        
        # Document embeddings cache
        self.embeddings_cache = {}
        
    def _load_models(self):
        """Load ML models with fallback options"""
        try:
            # Force CPU usage to avoid CUDA memory issues
            device = -1  # Force CPU usage
            
            # Text Summarization - Using BART for better Malayalam + English support
            self.logger.info("Loading summarization model on CPU...")
            self.summarizer = pipeline(
                "summarization", 
                model="facebook/bart-large-cnn",
                device=device
            )
            
            # Sentence embeddings for semantic search
            self.logger.info("Loading sentence transformer...")
            self.sentence_model = SentenceTransformer('all-MiniLM-L6-v2', device='cpu')
            
            #Named Entity Recognition for compliance extraction
            self.logger.info("Loading NER model...")
            self.ner_model = pipeline(
                "ner",
                model="dslim/bert-base-NER",
                aggregation_strategy="simple",
                device=device
            )
            
            self.logger.info("All ML models loaded successfully on CPU!")
            
        except Exception as e:
            self.logger.error(f"Error loading models: {e}")
            # Fallback to basic implementations
            self.summarizer = None
            self.sentence_model = None
            self.ner_model = None
    
    def _load_compliance_rules(self) -> Dict[str, Any]:
        """Load compliance rules and templates"""
        return {
            'SAFETY': {
                'required_fields': [
                    'incident_date', 'location', 'severity', 'personnel_involved',
                    'immediate_action', 'root_cause', 'preventive_measures'
                ],
                'mandatory_reviews': ['Safety Officer', 'Dept Head', 'GM'],
                'timeline_days': 7,
                'alert_triggers': [
                    'fatality', 'major injury', 'derailment', 'fire',
                    'structural damage', 'signal failure'
                ]
            },
            'FINANCE': {
                'required_fields': [
                    'amount', 'budget_code', 'approval_authority',
                    'vendor_details', 'payment_terms', 'gst_details'
                ],
                'approval_limits': {
                    'below_1_lakh': 'Dept Head',
                    'below_10_lakh': 'GM',
                    'above_10_lakh': 'Board Approval'
                },
                'timeline_days': 15,
                'alert_triggers': [
                    'budget overrun', 'unauthorized expense', 'payment delay',
                    'audit observation', 'tax liability'
                ]
            },
            'REGULATORY': {
                'required_fields': [
                    'regulation_type', 'compliance_date', 'responsible_dept',
                    'action_required', 'deadline', 'penalty_risk'
                ],
                'monitoring_agencies': ['CRS', 'RDSO', 'Railway Board', 'State Govt'],
                'timeline_days': 30,
                'alert_triggers': [
                    'deadline approaching', 'non-compliance', 'penalty notice',
                    'inspection due', 'license renewal'
                ]
            }
        }
    
    def _load_alert_keywords(self) -> Dict[str, List[str]]:
        """Keywords that trigger alerts for each department"""
        return {
            'HIGH_PRIORITY': [
                'urgent', 'emergency', 'critical', 'immediate', 'deadline',
                'violation', 'accident', 'failure', 'breach', 'overrun'
            ],
            'SAFETY_CRITICAL': [
                'derailment', 'collision', 'fire', 'explosion', 'fatality',
                'injury', 'structural failure', 'signal passed at danger'
            ],
            'FINANCIAL_RISK': [
                'budget exceeded', 'cost overrun', 'payment default',
                'audit objection', 'penalty imposed', 'fine levied'
            ],
            'COMPLIANCE_RISK': [
                'non-compliance', 'violation', 'regulatory breach',
                'inspection failed', 'license suspended', 'approval pending'
            ]
        }
    
    def summarize_document(self, text: str, max_length: int = 150, 
                          min_length: int = 50) -> Dict[str, Any]:
        """Generate intelligent summary of document"""
        try:
            if not text or len(text.strip()) < 100:
                return {
                    'summary': 'Document too short for summarization',
                    'key_points': [],
                    'method': 'rule_based'
                }
            
            if self.summarizer:
                # ML-based summarization
                # Chunk text if too long
                chunks = self._chunk_text(text, max_chunk_size=1024)
                summaries = []
                
                for chunk in chunks:
                    try:
                        # Adjust max_length dynamically
                        adjusted_max_length = min(max_length, len(chunk.split()))
                        result = self.summarizer(
                            chunk, 
                            max_length=adjusted_max_length, 
                            min_length=min(min_length, adjusted_max_length - 1),
                            do_sample=False
                        )
                        summaries.append(result[0]['summary_text'])
                    except Exception as e:
                        self.logger.warning(f"Chunk summarization failed: {e}")
                        continue
                
                # Combine chunk summaries
                combined_summary = ' '.join(summaries)
                
                # Extract key points
                key_points = self._extract_key_points(text)
                
                return {
                    'summary': combined_summary,
                    'key_points': key_points,
                    'method': 'ml_transformer',
                    'confidence': 0.85
                }
            
            else:
                # Fallback rule-based summarization
                return self._rule_based_summarization(text)
                
        except Exception as e:
            self.logger.error(f"Summarization failed: {e}")
            return {
                'summary': 'Summarization failed',
                'key_points': [],
                'method': 'error',
                'error': str(e)
            }
    
    def _chunk_text(self, text: str, max_chunk_size: int = 1024) -> List[str]:
        """Split text into chunks for processing"""
        sentences = text.split('. ')
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            if len(current_chunk + sentence) < max_chunk_size:
                current_chunk += sentence + ". "
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence + ". "
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def _extract_key_points(self, text: str) -> List[str]:
        """Extract key points using NER and pattern matching"""
        key_points = []
        
        try:
            if self.ner_model:
                # Extract named entities
                entities = self.ner_model(text)
                
                # Group entities by type
                entity_groups = {}
                for entity in entities:
                    entity_type = entity['entity_group']
                    if entity_type not in entity_groups:
                        entity_groups[entity_type] = []
                    entity_groups[entity_type].append(entity['word'])
                
                # Create key points from entities
                for entity_type, words in entity_groups.items():
                    unique_words = list(set(words))[:3]  # Top 3 unique entities
                    if unique_words:
                        key_points.append(f"{entity_type}: {', '.join(unique_words)}")
            
            # Pattern-based key point extraction
            import re
            
            # Extract dates
            date_pattern = r'\b\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\b'
            dates = re.findall(date_pattern, text)
            if dates:
                key_points.append(f"Dates mentioned: {', '.join(dates[:3])}")
            
            # Extract amounts
            amount_pattern = r'₹\s*[\d,]+(?:\.\d{2})?|Rs\.?\s*[\d,]+|\$\s*[\d,]+(?:\.\d{2})?'
            amounts = re.findall(amount_pattern, text)
            if amounts:
                key_points.append(f"Amounts: {', '.join(amounts[:3])}")
            
            # Extract important keywords
            important_words = []
            for category, keywords in self.alert_keywords.items():
                found_words = [word for word in keywords if word.lower() in text.lower()]
                if found_words:
                    important_words.extend(found_words[:2])
            
            if important_words:
                key_points.append(f"Key terms: {', '.join(set(important_words)[:5])}")
                
        except Exception as e:
            self.logger.warning(f"Key point extraction failed: {e}")
        
        return key_points[:5]  # Return top 5 key points
    
    def _rule_based_summarization(self, text: str) -> Dict[str, Any]:
        """Fallback rule-based summarization"""
        sentences = text.split('. ')
        
        # Score sentences based on position, length, and keywords
        sentence_scores = {}
        
        for i, sentence in enumerate(sentences):
            score = 0
            
            # Position scoring (first and last sentences are important)
            if i == 0:
                score += 3
            elif i == len(sentences) - 1:
                score += 2
            
            # Length scoring (not too short, not too long)
            if 10 < len(sentence.split()) < 30:
                score += 2
            
            # Keyword scoring
            for category, keywords in self.alert_keywords.items():
                for keyword in keywords:
                    if keyword.lower() in sentence.lower():
                        score += 1
            
            sentence_scores[i] = score
        
        # Select top sentences for summary
        top_sentences = sorted(sentence_scores.items(), key=lambda x: x[1], reverse=True)[:3]
        top_sentences = sorted(top_sentences, key=lambda x: x[0])  # Maintain order
        
        summary_sentences = [sentences[i] for i, _ in top_sentences]
        summary = '. '.join(summary_sentences) + '.'
        
        return {
            'summary': summary,
            'key_points': self._extract_key_points(text),
            'method': 'rule_based',
            'confidence': 0.6
        }
    
    def generate_compliance_report(self, document_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate compliance analysis and recommendations"""
        try:
            department = document_data.get('department', 'GENERAL')
            text = document_data.get('extracted_text', '')
            filename = document_data.get('filename', '')
            
            compliance_result = {
                'document_id': document_data.get('id'),
                'department': department,
                'compliance_status': 'UNKNOWN',
                'missing_fields': [],
                'recommendations': [],
                'risk_level': 'LOW',
                'action_required': [],
                'timeline': None,
                'responsible_authority': None
            }
            
            # Get department-specific compliance rules
            dept_rules = self.compliance_rules.get(department, {})
            
            if not dept_rules:
                compliance_result['compliance_status'] = 'NO_RULES'
                compliance_result['recommendations'] = ['No specific compliance rules defined for this department']
                return compliance_result
            
            # Check required fields
            required_fields = dept_rules.get('required_fields', [])
            missing_fields = []
            
            for field in required_fields:
                if not self._field_present_in_text(field, text):
                    missing_fields.append(field)
            
            compliance_result['missing_fields'] = missing_fields
            
            # Determine compliance status
            if len(missing_fields) == 0:
                compliance_result['compliance_status'] = 'COMPLIANT'
                compliance_result['risk_level'] = 'LOW'
            elif len(missing_fields) <= len(required_fields) * 0.3:
                compliance_result['compliance_status'] = 'PARTIALLY_COMPLIANT'
                compliance_result['risk_level'] = 'MEDIUM'
            else:
                compliance_result['compliance_status'] = 'NON_COMPLIANT'
                compliance_result['risk_level'] = 'HIGH'
            
            # Generate recommendations
            recommendations = []
            action_required = []
            
            if missing_fields:
                recommendations.append(f"Complete missing information: {', '.join(missing_fields)}")
                action_required.append('UPDATE_DOCUMENT')
            
            # Check for alert triggers
            alert_triggers = dept_rules.get('alert_triggers', [])
            triggered_alerts = []
            
            for trigger in alert_triggers:
                if trigger.lower() in text.lower():
                    triggered_alerts.append(trigger)
            
            if triggered_alerts:
                compliance_result['risk_level'] = 'CRITICAL'
                recommendations.append(f"Immediate attention required for: {', '.join(triggered_alerts)}")
                action_required.extend(['IMMEDIATE_REVIEW', 'ESCALATE'])
            
            # Set timeline and authority
            compliance_result['timeline'] = dept_rules.get('timeline_days', 7)
            
            if department == 'FINANCE':
                # Determine approval authority based on amount
                amount = self._extract_amount_from_text(text)
                approval_limits = dept_rules.get('approval_limits', {})
                
                if amount:
                    if amount < 100000:  # 1 lakh
                        compliance_result['responsible_authority'] = approval_limits.get('below_1_lakh', 'Dept Head')
                    elif amount < 1000000:  # 10 lakh
                        compliance_result['responsible_authority'] = approval_limits.get('below_10_lakh', 'GM')
                    else:
                        compliance_result['responsible_authority'] = approval_limits.get('above_10_lakh', 'Board Approval')
                        action_required.append('BOARD_APPROVAL_REQUIRED')
            
            compliance_result['recommendations'] = recommendations
            compliance_result['action_required'] = action_required
            
            return compliance_result
            
        except Exception as e:
            self.logger.error(f"Compliance generation failed: {e}")
            return {
                'error': str(e),
                'compliance_status': 'ERROR'
            }
    
    def _field_present_in_text(self, field: str, text: str) -> bool:
        """Check if required field information is present in text"""
        # Convert field name to possible text patterns
        field_patterns = {
            'incident_date': [r'\b\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\b', 'date', 'occurred on', 'happened on'],
            'location': ['location', 'place', 'site', 'station', 'km'],
            'amount': [r'₹\s*[\d,]+', r'rs\.?\s*[\d,]+', 'amount', 'cost', 'value'],
            'vendor_details': ['vendor', 'supplier', 'contractor', 'firm'],
            'approval_authority': ['approved by', 'authority', 'sanctioned by'],
            'deadline': ['deadline', 'due date', 'completion by', 'timeline'],
            'severity': ['severity', 'serious', 'critical', 'minor', 'major']
        }
        
        patterns = field_patterns.get(field, [field.replace('_', ' ')])
        
        for pattern in patterns:
            if isinstance(pattern, str):
                if pattern.lower() in text.lower():
                    return True
            else:
                import re
                if re.search(pattern, text, re.IGNORECASE):
                    return True
        
        return False
    
    def _extract_amount_from_text(self, text: str) -> Optional[float]:
        """Extract monetary amount from text"""
        import re
        
        # Pattern for Indian currency
        patterns = [
            r'₹\s*([\d,]+(?:\.\d{2})?)',
            r'rs\.?\s*([\d,]+(?:\.\d{2})?)',
            r'rupees?\s*([\d,]+(?:\.\d{2})?)',
            r'inr\s*([\d,]+(?:\.\d{2})?)'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                try:
                    amount_str = matches[0].replace(',', '')
                    return float(amount_str)
                except ValueError:
                    continue
        
        return None
    
    def semantic_search_and_alerts(self, query: str, documents: List[Dict[str, Any]], 
                                 top_k: int = 10) -> Dict[str, Any]:
        """Perform semantic search and generate alerts"""
        try:
            if not self.sentence_model:
                return self._fallback_search(query, documents, top_k)
            
            # Generate query embedding
            query_embedding = self.sentence_model.encode([query])[0]
            
            # Process documents and calculate similarities
            results = []
            alerts = []
            
            for doc in documents:
                doc_id = doc.get('id')
                text = doc.get('extracted_text', '')
                department = doc.get('department', 'UNKNOWN')
                
                if not text:
                    continue
                
                # Get or generate document embedding
                if doc_id in self.embeddings_cache:
                    doc_embedding = self.embeddings_cache[doc_id]
                else:
                    doc_embedding = self.sentence_model.encode([text[:512]])[0]  # Limit text length
                    self.embeddings_cache[doc_id] = doc_embedding
                
                # Calculate similarity
                similarity = np.dot(query_embedding, doc_embedding) / (
                    np.linalg.norm(query_embedding) * np.linalg.norm(doc_embedding)
                )
                
                results.append({
                    'document': doc,
                    'similarity_score': float(similarity),
                    'relevance': 'HIGH' if similarity > 0.7 else 'MEDIUM' if similarity > 0.5 else 'LOW'
                })
                
                # Check for alerts
                alert = self._check_document_alerts(doc, query, similarity)
                if alert:
                    alerts.append(alert)
            
            # Sort by similarity
            results.sort(key=lambda x: x['similarity_score'], reverse=True)
            
            # Generate summary alerts
            summary_alerts = self._generate_summary_alerts(alerts, query)
            
            return {
                'query': query,
                'total_documents': len(documents),
                'results': results[:top_k],
                'individual_alerts': alerts,
                'summary_alerts': summary_alerts,
                'search_method': 'semantic_ml'
            }
            
        except Exception as e:
            self.logger.error(f"Semantic search failed: {e}")
            return self._fallback_search(query, documents, top_k)
    
    def _check_document_alerts(self, doc: Dict[str, Any], query: str, similarity: float) -> Optional[Dict[str, Any]]:
        """Check if document triggers any alerts"""
        text = doc.get('extracted_text', '').lower()
        department = doc.get('department', 'UNKNOWN')
        filename = doc.get('filename', '')
        
        alerts = []
        
        # High similarity with specific queries might indicate issues
        if similarity > 0.8:
            for category, keywords in self.alert_keywords.items():
                matched_keywords = [kw for kw in keywords if kw.lower() in text]
                if matched_keywords:
                    alerts.append({
                        'type': category,
                        'keywords': matched_keywords,
                        'severity': 'HIGH' if len(matched_keywords) > 2 else 'MEDIUM'
                    })
        
        # Department-specific alert rules
        dept_rules = self.compliance_rules.get(department, {})
        alert_triggers = dept_rules.get('alert_triggers', [])
        
        triggered = [trigger for trigger in alert_triggers if trigger.lower() in text]
        if triggered:
            alerts.append({
                'type': 'COMPLIANCE_ALERT',
                'department': department,
                'triggers': triggered,
                'severity': 'CRITICAL'
            })
        
        if alerts:
            return {
                'document_id': doc.get('id'),
                'filename': filename,
                'department': department,
                'alerts': alerts,
                'similarity_to_query': similarity,
                'timestamp': datetime.now().isoformat()
            }
        
        return None
    
    def _generate_summary_alerts(self, individual_alerts: List[Dict[str, Any]], query: str) -> List[Dict[str, Any]]:
        """Generate summary alerts from individual document alerts"""
        if not individual_alerts:
            return []
        
        summary_alerts = []
        
        # Group alerts by type and severity
        alert_groups = {}
        
        for alert in individual_alerts:
            for alert_item in alert.get('alerts', []):
                alert_type = alert_item['type']
                severity = alert_item['severity']
                key = f"{alert_type}_{severity}"
                
                if key not in alert_groups:
                    alert_groups[key] = {
                        'type': alert_type,
                        'severity': severity,
                        'count': 0,
                        'documents': [],
                        'departments': set()
                    }
                
                alert_groups[key]['count'] += 1
                alert_groups[key]['documents'].append(alert['document_id'])
                alert_groups[key]['departments'].add(alert['department'])
        
        # Convert to summary alerts
        for key, group in alert_groups.items():
            if group['count'] > 0:
                summary_alerts.append({
                    'alert_type': group['type'],
                    'severity': group['severity'],
                    'affected_documents': group['count'],
                    'departments': list(group['departments']),
                    'description': f"Found {group['count']} documents with {group['type']} issues",
                    'recommended_action': self._get_recommended_action(group['type'], group['severity']),
                    'query_context': query
                })
        
        # Sort by severity and count
        severity_order = {'CRITICAL': 3, 'HIGH': 2, 'MEDIUM': 1, 'LOW': 0}
        summary_alerts.sort(key=lambda x: (severity_order.get(x['severity'], 0), x['affected_documents']), reverse=True)
        
        return summary_alerts
    
    def _get_recommended_action(self, alert_type: str, severity: str) -> str:
        """Get recommended action for alert type and severity"""
        actions = {
            'SAFETY_CRITICAL': {
                'CRITICAL': 'Immediate escalation to Safety Committee and GM required',
                'HIGH': 'Urgent review by Safety Officer within 24 hours',
                'MEDIUM': 'Schedule safety review within 48 hours'
            },
            'FINANCIAL_RISK': {
                'CRITICAL': 'Immediate CFO and audit committee notification',
                'HIGH': 'Financial controller review required within 24 hours',
                'MEDIUM': 'Department head review and approval required'
            },
            'COMPLIANCE_RISK': {
                'CRITICAL': 'Immediate legal and regulatory team engagement',
                'HIGH': 'Compliance officer review within 24 hours',
                'MEDIUM': 'Department compliance check required'
            },
            'HIGH_PRIORITY': {
                'CRITICAL': 'GM/CMD immediate attention required',
                'HIGH': 'Department head urgent review',
                'MEDIUM': 'Prioritize in next review cycle'
            }
        }
        
        return actions.get(alert_type, {}).get(severity, 'Review and take appropriate action')
    
    def _fallback_search(self, query: str, documents: List[Dict[str, Any]], top_k: int) -> Dict[str, Any]:
        """Fallback keyword-based search when ML models are not available"""
        query_words = query.lower().split()
        results = []
        
        for doc in documents:
            text = doc.get('extracted_text', '').lower()
            score = 0
            
            for word in query_words:
                score += text.count(word)
            
            if score > 0:
                results.append({
                    'document': doc,
                    'similarity_score': score / len(query_words),  # Normalize
                    'relevance': 'HIGH' if score > len(query_words) else 'MEDIUM'
                })
        
        results.sort(key=lambda x: x['similarity_score'], reverse=True)
        
        return {
            'query': query,
            'total_documents': len(documents),
            'results': results[:top_k],
            'individual_alerts': [],
            'summary_alerts': [],
            'search_method': 'keyword_fallback'
        }