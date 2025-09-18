// KMRL Document System Dashboard JavaScript

class KMRLDashboard {
    constructor() {
        this.websocket = null;
        this.currentDocuments = [];
        this.charts = {};
        this.init();
    }

    init() {
        this.setupWebSocket();
        this.loadInitialData();
        this.setupEventListeners();
        this.setupAutoRefresh();
    }

    // WebSocket connection for real-time updates
    setupWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws`;
        
        this.websocket = new WebSocket(wsUrl);
        
        this.websocket.onmessage = (event) => {
            const data = JSON.parse(event.data);
            this.handleWebSocketMessage(data);
        };

        this.websocket.onclose = () => {
            console.log('WebSocket connection closed. Attempting to reconnect...');
            setTimeout(() => this.setupWebSocket(), 5000);
        };

        this.websocket.onerror = (error) => {
            console.error('WebSocket error:', error);
        };
    }

    handleWebSocketMessage(data) {
        switch (data.type) {
            case 'stats_update':
                this.updateStatsCards(data.data);
                break;
            case 'document_processed':
                this.showNotification('success', `Document processed: ${data.data.filename}`);
                this.loadDocuments(); // Refresh document list
                break;
        }
    }

    // Load initial dashboard data
    async loadInitialData() {
        try {
            await Promise.all([
                this.loadHealthStatus(),
                this.loadDocuments(),
                this.loadStats(),
                this.loadDashboardData()
            ]);
        } catch (error) {
            console.error('Failed to load initial data:', error);
            this.showNotification('error', 'Failed to load dashboard data');
        }
    }

    // Health status check
    async loadHealthStatus() {
        try {
            const response = await fetch('/api/health');
            const health = await response.json();
            
            document.getElementById('system-status').textContent = health.status;
            document.getElementById('ml-status').textContent = health.ml_enabled ? 'ML Enabled' : 'ML Disabled';
            document.getElementById('ml-status').className = `badge ${health.ml_enabled ? 'bg-success' : 'bg-warning'}`;
            
            if (health.metrics) {
                this.updateSystemMetrics(health.metrics, health.alerts || []);
            }
        } catch (error) {
            console.error('Failed to load health status:', error);
            this.showNotification('error', 'Failed to load system health');
        }
    }

    // Load and display documents
    async loadDocuments(department = null) {
        try {
            let url = '/api/documents?limit=50';
            if (department && department !== 'all') {
                url += `&department=${department}`;
            }
            
            const response = await fetch(url);
            const documents = await response.json();
            
            this.currentDocuments = documents;
            this.renderDocumentsTable(documents);
        } catch (error) {
            console.error('Failed to load documents:', error);
            this.showNotification('error', 'Failed to load documents');
        }
    }

    // Render documents table
    renderDocumentsTable(documents) {
        const tbody = document.getElementById('documents-tbody');
        
        if (!tbody) {
            console.error('Documents table body not found');
            return;
        }
        
        if (documents.length === 0) {
            tbody.innerHTML = '<tr><td colspan="6" class="text-center text-muted">No documents found</td></tr>';
            return;
        }
        
        tbody.innerHTML = documents.map(doc => `
            <tr>
                <td>
                    <i class="bi bi-file-earmark-${this.getFileIcon(doc.file_type)}"></i>
                    ${doc.filename}
                </td>
                <td>
                    <span class="badge dept-${doc.department.toLowerCase()}">${doc.department}</span>
                </td>
                <td>${doc.file_type}</td>
                <td>
                    <span class="status-${doc.status.toLowerCase()}">
                        <i class="bi bi-${this.getStatusIcon(doc.status)}"></i>
                        ${doc.status}
                    </span>
                </td>
                <td>${this.formatDate(doc.processed_at)}</td>
                <td>
                    <div class="btn-group btn-group-sm">
                        <button class="btn btn-outline-primary" onclick="dashboard.viewDocument(${doc.id})" title="View Details">
                            <i class="bi bi-eye"></i>
                        </button>
                        <button class="btn btn-outline-success" onclick="dashboard.generateSummary(${doc.id})" title="Generate Summary">
                            <i class="bi bi-file-text"></i>
                        </button>
                        <button class="btn btn-outline-info" onclick="dashboard.downloadDocument(${doc.id})" title="Download">
                            <i class="bi bi-download"></i>
                        </button>
                    </div>
                </td>
            </tr>
        `).join('');
    }

    // Load and update statistics
    async loadStats() {
        try {
            const response = await fetch('/api/stats');
            const stats = await response.json();
            this.updateStatsCards(stats);
        } catch (error) {
            console.error('Failed to load statistics:', error);
        }
    }

    // Update statistics cards
    updateStatsCards(stats) {
        const elements = {
            'total-documents': stats.total_processed || 0,
            'processed-success': stats.successful || 0,
            'ml-summaries': stats.ml_summaries || 0,
            'alerts-count': stats.alerts_generated || 0
        };

        Object.entries(elements).forEach(([id, value]) => {
            const element = document.getElementById(id);
            if (element) {
                element.textContent = value;
            }
        });
    }

    // Load dashboard insights data
    async loadDashboardData() {
        try {
            const response = await fetch('/api/dashboard?days=7');
            const dashboard = await response.json();
            
            this.updateDepartmentChart(dashboard.by_department || {});
            this.updateComplianceOverview(dashboard.compliance_summary || {});
            this.updatePriorityAlerts(dashboard.high_risk_documents || []);
        } catch (error) {
            console.error('Failed to load dashboard data:', error);
            const complianceElement = document.getElementById('compliance-overview');
            if (complianceElement) {
                complianceElement.innerHTML = '<p class="text-danger">ML capabilities not available</p>';
            }
        }
    }

    // Update department distribution chart
    updateDepartmentChart(departmentData) {
        const ctx = document.getElementById('departmentChart');
        if (!ctx) return;

        const context = ctx.getContext('2d');
        
        if (this.charts.departmentChart) {
            this.charts.departmentChart.destroy();
        }
        
        this.charts.departmentChart = new Chart(context, {
            type: 'doughnut',
            data: {
                labels: Object.keys(departmentData),
                datasets: [{
                    data: Object.values(departmentData),
                    backgroundColor: [
                        '#6f42c1', '#fd7e14', '#20c997', '#e83e8c',
                        '#6610f2', '#495057', '#dc3545', '#0dcaf0'
                    ]
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom'
                    }
                }
            }
        });
    }

    // Update compliance overview
    updateComplianceOverview(complianceData) {
        const container = document.getElementById('compliance-overview');
        if (!container) return;
        
        if (!complianceData || Object.keys(complianceData).length === 0) {
            container.innerHTML = '<p class="text-muted">No compliance data available</p>';
            return;
        }
        
        const total = Object.values(complianceData).reduce((a, b) => a + b, 0);
        
        container.innerHTML = Object.entries(complianceData).map(([status, count]) => {
            const percentage = total > 0 ? ((count / total) * 100).toFixed(1) : 0;
            const statusClass = this.getComplianceStatusClass(status);
            
            return `
                <div class="d-flex justify-content-between align-items-center mb-2">
                    <span class="${statusClass}">${status.replace('_', ' ')}</span>
                    <div>
                        <span class="badge bg-secondary">${count}</span>
                        <small class="text-muted ms-2">${percentage}%</small>
                    </div>
                </div>
                <div class="progress mb-3">
                    <div class="progress-bar ${this.getComplianceProgressClass(status)}" 
                         style="width: ${percentage}%"></div>
                </div>
            `;
        }).join('');
    }

    // Update priority alerts
    updatePriorityAlerts(highRiskDocs) {
        const container = document.getElementById('priority-alerts');
        if (!container) return;
        
        if (!highRiskDocs || highRiskDocs.length === 0) {
            container.innerHTML = '<p class="text-success"><i class="bi bi-check-circle"></i> No high priority alerts</p>';
            return;
        }
        
        container.innerHTML = highRiskDocs.map(doc => `
            <div class="alert-item alert-${doc.risk_level.toLowerCase()}">
                <div class="d-flex justify-content-between">
                    <div>
                        <strong>${doc.filename}</strong>
                        <span class="badge bg-danger ms-2">${doc.risk_level}</span>
                    </div>
                    <small class="text-muted">${doc.department}</small>
                </div>
                <small>Status: ${doc.compliance_status}</small>
            </div>
        `).join('');
    }

    // Update system metrics display
    updateSystemMetrics(metrics, alerts) {
        const container = document.getElementById('system-metrics');
        if (!container) return;
        
        container.innerHTML = `
            <div class="row g-3">
                <div class="col-6">
                    <div class="text-center">
                        <div class="h4 mb-0">${metrics.cpu_percent ? metrics.cpu_percent.toFixed(1) : '0'}%</div>
                        <small class="text-muted">CPU Usage</small>
                        <div class="progress mt-1">
                            <div class="progress-bar ${this.getMetricProgressClass(metrics.cpu_percent || 0)}" 
                                 style="width: ${metrics.cpu_percent || 0}%"></div>
                        </div>
                    </div>
                </div>
                <div class="col-6">
                    <div class="text-center">
                        <div class="h4 mb-0">${metrics.memory_percent ? metrics.memory_percent.toFixed(1) : '0'}%</div>
                        <small class="text-muted">Memory Usage</small>
                        <div class="progress mt-1">
                            <div class="progress-bar ${this.getMetricProgressClass(metrics.memory_percent || 0)}" 
                                 style="width: ${metrics.memory_percent || 0}%"></div>
                        </div>
                    </div>
                </div>
                <div class="col-6">
                    <div class="text-center">
                        <div class="h4 mb-0">${metrics.disk_usage_percent ? metrics.disk_usage_percent.toFixed(1) : '0'}%</div>
                        <small class="text-muted">Disk Usage</small>
                        <div class="progress mt-1">
                            <div class="progress-bar ${this.getMetricProgressClass(metrics.disk_usage_percent || 0)}" 
                                 style="width: ${metrics.disk_usage_percent || 0}%"></div>
                        </div>
                    </div>
                </div>
                <div class="col-6">
                    <div class="text-center">
                        <div class="h4 mb-0">${metrics.error_rate_24h ? metrics.error_rate_24h.toFixed(1) : '0'}%</div>
                        <small class="text-muted">Error Rate (24h)</small>
                        <div class="progress mt-1">
                            <div class="progress-bar ${this.getMetricProgressClass(metrics.error_rate_24h || 0)}" 
                                 style="width: ${Math.min((metrics.error_rate_24h || 0) * 10, 100)}%"></div>
                        </div>
                    </div>
                </div>
            </div>
            <div class="mt-3">
                <small><strong>ML Models:</strong> ${metrics.ml_model_status || 'Unknown'}</small><br>
                <small><strong>Queue Size:</strong> ${metrics.processing_queue_size || 0} files</small><br>
                <small><strong>DB Connections:</strong> ${metrics.database_connections || 0}</small>
            </div>
        `;

        // Update processing queue
        const queueContainer = document.getElementById('processing-queue');
        if (queueContainer) {
            queueContainer.innerHTML = `
                <div class="text-center">
                    <div class="h2 mb-2">${metrics.processing_queue_size || 0}</div>
                    <p class="mb-0">Files in Queue</p>
                    ${alerts && alerts.length > 0 ? `<div class="mt-3">${alerts.map(alert => 
                        `<div class="alert alert-${alert.severity ? alert.severity.toLowerCase() : 'info'}">${alert.message}</div>`
                    ).join('')}</div>` : ''}
                </div>
            `;
        }
    }

    // Document actions
    async viewDocument(documentId) {
        try {
            const response = await fetch(`/api/documents/${documentId}`);
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            const document = await response.json();
            
            const modalTitle = document.getElementById('document-modal-title');
            const modalBody = document.getElementById('document-modal-body');
            
            if (modalTitle) modalTitle.textContent = document.filename;
            if (modalBody) {
                modalBody.innerHTML = `
                    <div class="row">
                        <div class="col-md-6">
                            <h6>Document Information</h6>
                            <table class="table table-sm">
                                <tr><th>Department:</th><td><span class="badge dept-${document.department ? document.department.toLowerCase() : 'unknown'}">${document.department || 'UNKNOWN'}</span></td></tr>
                                <tr><th>File Type:</th><td>${document.file_type}</td></tr>
                                <tr><th>Channel:</th><td>${document.channel}</td></tr>
                                <tr><th>Status:</th><td><span class="status-${document.status.toLowerCase()}">${document.status}</span></td></tr>
                                <tr><th>Processed:</th><td>${this.formatDate(document.processed_at)}</td></tr>
                            </table>
                        </div>
                        <div class="col-md-6">
                            <h6>Actions</h6>
                            <div class="d-grid gap-2">
                                <button class="btn btn-primary btn-sm" onclick="dashboard.generateSummary(${documentId})">
                                    <i class="bi bi-file-text"></i> Generate Summary
                                </button>
                                <button class="btn btn-info btn-sm" onclick="dashboard.generateCompliance(${documentId})">
                                    <i class="bi bi-shield-check"></i> Compliance Analysis
                                </button>
                            </div>
                        </div>
                    </div>
                    ${document.extracted_text ? `
                        <div class="mt-3">
                            <h6>Document Content Preview</h6>
                            <div class="document-preview">${document.extracted_text.substring(0, 1000)}${document.extracted_text.length > 1000 ? '...' : ''}</div>
                        </div>
                    ` : ''}
                `;
            }
            
            const downloadBtn = document.getElementById('download-document');
            if (downloadBtn) {
                downloadBtn.onclick = () => this.downloadDocument(documentId);
            }
            
            const modalElement = document.getElementById('documentModal');
            if (modalElement) {
                new bootstrap.Modal(modalElement).show();
            }
        } catch (error) {
            console.error('Failed to load document details:', error);
            this.showNotification('error', 'Failed to load document details');
        }
    }

    async generateSummary(documentId) {
        try {
            this.showNotification('info', 'Generating AI summary...');
            
            const response = await fetch('/api/summary', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ document_id: documentId })
            });
            
            const summary = await response.json();
            
            if (response.ok) {
                this.showSummaryModal(summary);
            } else {
                this.showNotification('error', summary.detail || 'Failed to generate summary');
            }
        } catch (error) {
            console.error('Failed to generate summary:', error);
            this.showNotification('error', 'Failed to generate summary');
        }
    }

    async generateCompliance(documentId) {
        try {
            this.showNotification('info', 'Generating compliance analysis...');
            
            const response = await fetch('/api/compliance', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ document_id: documentId })
            });
            
            const compliance = await response.json();
            
            if (response.ok) {
                this.showComplianceModal(compliance);
            } else {
                this.showNotification('error', compliance.detail || 'Failed to generate compliance analysis');
            }
        } catch (error) {
            console.error('Failed to generate compliance analysis:', error);
            this.showNotification('error', 'Failed to generate compliance analysis');
        }
    }

    showSummaryModal(summary) {
        const modalElement = document.createElement('div');
        modalElement.className = 'modal fade';
        modalElement.innerHTML = `
            <div class="modal-dialog modal-lg">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title"><i class="bi bi-file-text"></i> AI Summary</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <div class="alert alert-info">
                            <strong>Method:</strong> ${summary.method || 'AI Generated'} 
                            ${summary.cached ? '<span class="badge bg-secondary ms-2">Cached</span>' : ''}
                            ${summary.confidence ? `<span class="badge bg-success ms-2">Confidence: ${(summary.confidence * 100).toFixed(0)}%</span>` : ''}
                        </div>
                        <h6>Summary:</h6>
                        <p class="lead">${summary.summary || 'No summary available'}</p>
                        ${summary.key_points && summary.key_points.length > 0 ? `
                            <h6>Key Points:</h6>
                            <ul>${summary.key_points.map(point => `<li>${point}</li>`).join('')}</ul>
                        ` : ''}
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Close</button>
                    </div>
                </div>
            </div>
        `;
        
        document.body.appendChild(modalElement);
        const bootstrapModal = new bootstrap.Modal(modalElement);
        modalElement.addEventListener('hidden.bs.modal', () => document.body.removeChild(modalElement));
        bootstrapModal.show();
    }

    showComplianceModal(compliance) {
        const modalElement = document.createElement('div');
        modalElement.className = 'modal fade';
        modalElement.innerHTML = `
            <div class="modal-dialog modal-lg">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title"><i class="bi bi-shield-check"></i> Compliance Analysis</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <div class="row mb-3">
                            <div class="col-md-6">
                                <h6>Compliance Status</h6>
                                <span class="compliance-${(compliance.compliance_status || 'UNKNOWN').toLowerCase().replace('_', '-')}">${(compliance.compliance_status || 'UNKNOWN').replace('_', ' ')}</span>
                            </div>
                            <div class="col-md-6">
                                <h6>Risk Level</h6>
                                <span class="badge bg-${this.getRiskLevelClass(compliance.risk_level || 'LOW')}">${compliance.risk_level || 'LOW'}</span>
                            </div>
                        </div>
                        ${compliance.missing_fields && compliance.missing_fields.length > 0 ? `
                            <div class="mb-3">
                                <h6>Missing Fields</h6>
                                <div class="d-flex flex-wrap gap-1">
                                    ${compliance.missing_fields.map(field => `<span class="badge bg-warning">${field}</span>`).join('')}
                                </div>
                            </div>
                        ` : ''}
                        ${compliance.recommendations && compliance.recommendations.length > 0 ? `
                            <div class="mb-3">
                                <h6>Recommendations</h6>
                                <ul>${compliance.recommendations.map(rec => `<li>${rec}</li>`).join('')}</ul>
                            </div>
                        ` : ''}
                        ${compliance.timeline ? `<p><strong>Timeline:</strong> ${compliance.timeline} days</p>` : ''}
                        ${compliance.responsible_authority ? `<p><strong>Responsible Authority:</strong> ${compliance.responsible_authority}</p>` : ''}
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Close</button>
                    </div>
                </div>
            </div>
        `;
        
        document.body.appendChild(modalElement);
        const bootstrapModal = new bootstrap.Modal(modalElement);
        modalElement.addEventListener('hidden.bs.modal', () => document.body.removeChild(modalElement));
        bootstrapModal.show();
    }

    async downloadDocument(documentId) {
        try {
            window.open(`/api/download/${documentId}`, '_blank');
        } catch (error) {
            this.showNotification('error', 'Failed to download document');
        }
    }

    // Search functionality
    async performSearch() {
        const queryElement = document.getElementById('search-query');
        const departmentElement = document.getElementById('search-department');
        const semanticElement = document.getElementById('use-semantic');
        
        if (!queryElement) return;
        
        const query = queryElement.value;
        const department = departmentElement ? departmentElement.value : '';
        const useSemantic = semanticElement ? semanticElement.checked : true;
        
        if (!query.trim()) {
            this.showNotification('warning', 'Please enter a search query');
            return;
        }
        
        try {
            const response = await fetch('/api/search', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    query: query,
                    department: department || null,
                    use_semantic: useSemantic
                })
            });
            
            const results = await response.json();
            this.displaySearchResults(results);
        } catch (error) {
            console.error('Search failed:', error);
            this.showNotification('error', 'Search failed');
        }
    }

    displaySearchResults(results) {
        const container = document.getElementById('search-results-content');
        const placeholder = document.getElementById('search-placeholder');
        const resultsDiv = document.getElementById('search-results');
        
        if (placeholder) placeholder.classList.add('d-none');
        if (resultsDiv) resultsDiv.classList.remove('d-none');
        if (!container) return;
        
        if (!results.results || results.results.length === 0) {
            container.innerHTML = '<p class="text-muted">No documents found matching your search criteria.</p>';
            return;
        }
        
        container.innerHTML = `
            <div class="mb-3">
                <small class="text-muted">
                    Found ${results.total_documents} results using ${results.search_method}
                    ${results.summary_alerts && results.summary_alerts.length > 0 ? ` • ${results.summary_alerts.length} alerts generated` : ''}
                </small>
            </div>
            ${results.results.map(result => `
                <div class="search-result-item relevance-${(result.relevance || 'medium').toLowerCase()}" 
                     onclick="dashboard.viewDocument(${result.document.id})">
                    <div class="d-flex justify-content-between">
                        <div>
                            <h6 class="mb-1">${result.document.filename}</h6>
                            <small class="text-muted">${result.document.department} • ${result.document.file_type}</small>
                        </div>
                        <div class="text-end">
                            <span class="badge bg-secondary">${((result.similarity_score || 0) * 100).toFixed(0)}%</span>
                            <br><small class="text-muted">${result.relevance || 'MEDIUM'}</small>
                        </div>
                    </div>
                    ${result.document.text_preview ? `<p class="mt-2 mb-0 small">${result.document.text_preview}</p>` : ''}
                </div>
            `).join('')}
            ${results.summary_alerts && results.summary_alerts.length > 0 ? `
                <div class="mt-4">
                    <h6>Generated Alerts</h6>
                    ${results.summary_alerts.map(alert => `
                        <div class="alert alert-${(alert.severity || 'info').toLowerCase()}">
                            <strong>${alert.alert_type}:</strong> ${alert.description}
                            <br><small><em>Recommendation:</em> ${alert.recommended_action}</small>
                        </div>
                    `).join('')}
                </div>
            ` : ''}
        `;
    }

    // Document upload
    async uploadDocument() {
        const formData = new FormData();
        const fileInput = document.getElementById('upload-file');
        const channelInput = document.getElementById('upload-channel');
        const uploaderInput = document.getElementById('upload-uploader');
        
        if (!fileInput || !fileInput.files[0]) {
            this.showNotification('warning', 'Please select a file to upload');
            return;
        }
        
        formData.append('file', fileInput.files[0]);
        formData.append('channel', channelInput ? channelInput.value : 'WEB_UPLOAD');
        formData.append('uploader', uploaderInput ? uploaderInput.value : 'web_user');
        
        try {
            this.showNotification('info', 'Uploading and processing document...');
            
            const response = await fetch('/api/upload', {
                method: 'POST',
                body: formData
            });
            
            const result = await response.json();
            
            if (response.ok) {
                this.showNotification('success', `Document uploaded successfully! Department: ${result.department || 'Unknown'}`);
                const uploadModal = document.getElementById('uploadModal');
                if (uploadModal) {
                    const modalInstance = bootstrap.Modal.getInstance(uploadModal);
                    if (modalInstance) modalInstance.hide();
                }
                
                const uploadForm = document.getElementById('upload-form');
                if (uploadForm) uploadForm.reset();
                
                this.loadDocuments(); // Refresh document list
                this.loadStats(); // Refresh statistics
            } else {
                this.showNotification('error', result.detail || 'Upload failed');
            }
        } catch (error) {
            console.error('Upload failed:', error);
            this.showNotification('error', 'Upload failed: ' + error.message);
        }
    }

    // Event listeners setup
    setupEventListeners() {
        // Search form
        const searchForm = document.getElementById('search-form');
        if (searchForm) {
            searchForm.addEventListener('submit', (e) => {
                e.preventDefault();
                this.performSearch();
            });
        }

        // Tab switching
        const insightsTab = document.getElementById('insights-tab');
        if (insightsTab) {
            insightsTab.addEventListener('shown.bs.tab', () => {
                this.loadDashboardData();
            });
        }

        const systemTab = document.getElementById('system-tab');
        if (systemTab) {
            systemTab.addEventListener('shown.bs.tab', () => {
                this.loadHealthStatus();
            });
        }
    }

    // Auto refresh setup
    setupAutoRefresh() {
        // Refresh stats every 30 seconds
        setInterval(() => {
            this.loadStats();
        }, 30000);

        // Refresh health status every 60 seconds
        setInterval(() => {
            this.loadHealthStatus();
        }, 60000);
    }

    // Utility functions
    formatDate(dateString) {
        if (!dateString) return 'N/A';
        try {
            return new Date(dateString).toLocaleString();
        } catch (error) {
            return 'Invalid Date';
        }
    }

    getFileIcon(fileType) {
        const icons = {
            'PDF': 'pdf',
            'DOCX': 'word',
            'DOC': 'word',
            'IMAGE': 'image',
            'TXT': 'text',
            'CSV': 'table',
            'XLSX': 'spreadsheet',
            'DWG': 'diagram-3',
            'DXF': 'diagram-3'
        };
        return icons[fileType] || 'file-earmark';
    }

    getStatusIcon(status) {
        const icons = {
            'PROCESSED': 'check-circle',
            'PROCESSING': 'clock',
            'ERROR': 'x-circle',
            'PENDING': 'hourglass'
        };
        return icons[status] || 'question-circle';
    }

    getComplianceStatusClass(status) {
        const classes = {
            'COMPLIANT': 'compliance-compliant',
            'PARTIALLY_COMPLIANT': 'compliance-partially-compliant',
            'NON_COMPLIANT': 'compliance-non-compliant',
            'UNKNOWN': 'compliance-unknown'
        };
        return classes[status] || 'compliance-unknown';
    }

    getComplianceProgressClass(status) {
        const classes = {
            'COMPLIANT': 'bg-success',
            'PARTIALLY_COMPLIANT': 'bg-warning',
            'NON_COMPLIANT': 'bg-danger',
            'UNKNOWN': 'bg-secondary'
        };
        return classes[status] || 'bg-secondary';
    }

    getMetricProgressClass(value) {
        if (value > 80) return 'bg-danger';
        if (value > 60) return 'bg-warning';
        return 'bg-success';
    }

    getRiskLevelClass(level) {
        const classes = {
            'LOW': 'success',
            'MEDIUM': 'warning',
            'HIGH': 'danger',
            'CRITICAL': 'dark'
        };
        return classes[level] || 'secondary';
    }

    showNotification(type, message) {
        // Create toast notification
        const toastContainer = document.getElementById('toast-container') || this.createToastContainer();
        
        const toast = document.createElement('div');
        toast.className = `toast align-items-center text-white bg-${type === 'error' ? 'danger' : type} border-0`;
        toast.setAttribute('role', 'alert');
        toast.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">${message}</div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        `;
        
        toastContainer.appendChild(toast);
        const bootstrapToast = new bootstrap.Toast(toast);
        bootstrapToast.show();
        
        toast.addEventListener('hidden.bs.toast', () => toast.remove());
    }

    createToastContainer() {
        const container = document.createElement('div');
        container.id = 'toast-container';
        container.className = 'toast-container position-fixed top-0 end-0 p-3';
        container.style.zIndex = '1055';
        document.body.appendChild(container);
        return container;
    }
}

// Global functions for HTML onclick handlers
window.filterDocuments = (department) => {
    if (window.dashboard) {
        window.dashboard.loadDocuments(department);
    }
};

window.refreshDashboard = () => {
    if (window.dashboard) {
        window.dashboard.loadInitialData();
    }
};

window.uploadDocument = () => {
    if (window.dashboard) {
        window.dashboard.uploadDocument();
    }
};

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    console.log('Initializing KMRL Dashboard...');
    window.dashboard = new KMRLDashboard();
    console.log('KMRL Dashboard initialized successfully');
});