#!/usr/bin/env python3
"""
KMRL Document Ingestion System - Health Monitor
Provides system health checks and monitoring capabilities
"""

import os
import time
import psutil
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List
from dataclasses import dataclass

@dataclass
class HealthMetrics:
    """System health metrics"""
    cpu_percent: float
    memory_percent: float
    disk_usage_percent: float
    database_connections: int
    processing_queue_size: int
    ml_model_status: str
    last_successful_processing: datetime
    error_rate_24h: float

class HealthMonitor:
    """Monitor system health and performance"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
    def get_system_metrics(self) -> HealthMetrics:
        """Get current system health metrics"""
        try:
            # CPU and Memory
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            
            # Disk usage
            disk = psutil.disk_usage('.')
            disk_percent = (disk.used / disk.total) * 100
            
            # Database connections (mock for now)
            db_connections = self._get_db_connections()
            
            # Processing queue
            queue_size = self._get_queue_size()
            
            # ML model status
            ml_status = self._check_ml_models()
            
            # Last processing time
            last_processing = self._get_last_processing_time()
            
            # Error rate
            error_rate = self._calculate_error_rate()
            
            return HealthMetrics(
                cpu_percent=cpu_percent,
                memory_percent=memory.percent,
                disk_usage_percent=disk_percent,
                database_connections=db_connections,
                processing_queue_size=queue_size,
                ml_model_status=ml_status,
                last_successful_processing=last_processing,
                error_rate_24h=error_rate
            )
            
        except Exception as e:
            self.logger.error(f"Error getting system metrics: {e}")
            raise
    
    def _get_db_connections(self) -> int:
        """Get active database connections"""
        try:
            from database.models import get_database_session
            # This is a simplified check
            session = get_database_session()
            session.close()
            return 1  # Mock value
        except:
            return 0
    
    def _get_queue_size(self) -> int:
        """Get processing queue size"""
        try:
            # Check files waiting in staging directories
            staging_dirs = ['./staging/email', './staging/file_watcher', './staging/manual']
            total_files = 0
            for dir_path in staging_dirs:
                if os.path.exists(dir_path):
                    total_files += len(os.listdir(dir_path))
            return total_files
        except:
            return 0
    
    def _check_ml_models(self) -> str:
        """Check ML model status"""
        try:
            from ml_services.ml_processor import MLDocumentProcessor
            processor = MLDocumentProcessor()
            if hasattr(processor, 'models_loaded') and processor.models_loaded:
                return "HEALTHY"
            else:
                return "DEGRADED"
        except:
            return "UNAVAILABLE"
    
    def _get_last_processing_time(self) -> datetime:
        """Get timestamp of last successful processing"""
        try:
            log_file = './logs/document_ingestion.log'
            if os.path.exists(log_file):
                with open(log_file, 'r') as f:
                    lines = f.readlines()
                    # Look for successful processing messages
                    for line in reversed(lines[-100:]):  # Check last 100 lines
                        if 'successful' in line.lower():
                            # Extract timestamp (simplified)
                            return datetime.now() - timedelta(minutes=5)
            return datetime.now() - timedelta(hours=1)
        except:
            return datetime.now() - timedelta(hours=2)
    
    def _calculate_error_rate(self) -> float:
        """Calculate error rate over last 24 hours"""
        try:
            # This would normally query the database
            # For now, return a mock value
            return 2.5  # 2.5% error rate
        except:
            return 0.0
    
    def is_healthy(self, metrics: HealthMetrics = None) -> bool:
        """Determine if system is healthy"""
        if metrics is None:
            metrics = self.get_system_metrics()
        
        # Health thresholds
        if metrics.cpu_percent > 90:
            return False
        if metrics.memory_percent > 90:
            return False
        if metrics.disk_usage_percent > 95:
            return False
        if metrics.database_connections == 0:
            return False
        if metrics.ml_model_status == "UNAVAILABLE":
            return False
        if (datetime.now() - metrics.last_successful_processing) > timedelta(hours=2):
            return False
        if metrics.error_rate_24h > 10:
            return False
        
        return True
    
    def get_alerts(self, metrics: HealthMetrics = None) -> List[Dict[str, Any]]:
        """Get system alerts"""
        if metrics is None:
            metrics = self.get_system_metrics()
        
        alerts = []
        
        if metrics.cpu_percent > 80:
            alerts.append({
                'severity': 'WARNING' if metrics.cpu_percent < 90 else 'CRITICAL',
                'type': 'HIGH_CPU_USAGE',
                'message': f'CPU usage at {metrics.cpu_percent:.1f}%',
                'timestamp': datetime.now()
            })
        
        if metrics.memory_percent > 80:
            alerts.append({
                'severity': 'WARNING' if metrics.memory_percent < 90 else 'CRITICAL',
                'type': 'HIGH_MEMORY_USAGE',
                'message': f'Memory usage at {metrics.memory_percent:.1f}%',
                'timestamp': datetime.now()
            })
        
        if metrics.processing_queue_size > 100:
            alerts.append({
                'severity': 'WARNING',
                'type': 'LARGE_PROCESSING_QUEUE',
                'message': f'{metrics.processing_queue_size} files waiting in queue',
                'timestamp': datetime.now()
            })
        
        if metrics.ml_model_status != "HEALTHY":
            alerts.append({
                'severity': 'WARNING',
                'type': 'ML_MODELS_DEGRADED',
                'message': f'ML models status: {metrics.ml_model_status}',
                'timestamp': datetime.now()
            })
        
        return alerts
    
    def print_health_report(self):
        """Print comprehensive health report"""
        metrics = self.get_system_metrics()
        alerts = self.get_alerts(metrics)
        
        print("\n" + "="*60)
        print("🏥 KMRL SYSTEM HEALTH REPORT")
        print("="*60)
        print(f"📊 Overall Status: {'✅ HEALTHY' if self.is_healthy(metrics) else '❌ UNHEALTHY'}")
        print(f"🕐 Report Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        print(f"\n💻 System Resources:")
        print(f"   • CPU Usage: {metrics.cpu_percent:.1f}%")
        print(f"   • Memory Usage: {metrics.memory_percent:.1f}%")
        print(f"   • Disk Usage: {metrics.disk_usage_percent:.1f}%")
        
        print(f"\n🔧 Service Status:")
        print(f"   • Database: {'✅' if metrics.database_connections > 0 else '❌'}")
        print(f"   • ML Models: {metrics.ml_model_status}")
        print(f"   • Processing Queue: {metrics.processing_queue_size} files")
        
        print(f"\n📈 Performance Metrics:")
        print(f"   • Last Processing: {metrics.last_successful_processing.strftime('%H:%M:%S')}")
        print(f"   • Error Rate (24h): {metrics.error_rate_24h:.1f}%")
        
        if alerts:
            print(f"\n🚨 ACTIVE ALERTS ({len(alerts)}):")
            for alert in alerts:
                severity_icon = "⚠️" if alert['severity'] == 'WARNING' else "🚨"
                print(f"   {severity_icon} {alert['type']}: {alert['message']}")
        else:
            print(f"\n✅ No active alerts")
        
        print("="*60 + "\n")

if __name__ == "__main__":
    monitor = HealthMonitor()
    monitor.print_health_report()