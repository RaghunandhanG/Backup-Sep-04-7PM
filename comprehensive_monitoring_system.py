"""
Comprehensive Monitoring System for WelVision Application
Simplified reporting system without popup alarms
"""

import threading
import time
import os
import logging
from datetime import datetime
from typing import Dict, Any, Optional


class ComprehensiveMonitoringSystem:
    """
    Simplified monitoring system that handles basic reporting:
    - Model loading tracking
    - Login attempt tracking  
    - PLC connection status
    - Basic logging functionality
    
    Note: Popup alarms have been removed in favor of popup_alert_system.py
    """
    
    def __init__(self, parent_app):
        """
        Initialize the simplified monitoring system
        
        Args:
            parent_app: Main application instance
        """
        self.app = parent_app
        self.parent = parent_app if hasattr(parent_app, 'winfo_exists') else parent_app.parent
        
        # Model loading status
        self.models_loaded = {'od': False, 'bf': False}
        self.model_load_errors = []
        
        # Login security tracking
        self.login_attempts = {}  # {user_id: {'count': int, 'last_attempt': timestamp}}
        self.max_login_attempts = 3
        
        # PLC monitoring
        self.plc_startup_timeout = 5.0  # 5 seconds
        self.plc_startup_time = None
        self.plc_connection_established = False
        
        # Threading
        self.lock = threading.Lock()
        
        # Initialize logging
        self.setup_logging()
        
        self.logger.info("Simplified monitoring system initialized (alarms removed)")

    def setup_logging(self):
        """Setup logging for monitoring events"""
        log_dir = "logs"
        os.makedirs(log_dir, exist_ok=True)
        
        # Create logger
        self.logger = logging.getLogger('ComprehensiveMonitor')
        self.logger.setLevel(logging.INFO)
        
        # Create file handler
        log_file = os.path.join(log_dir, f"monitoring_{datetime.now().strftime('%Y%m%d')}.log")
        handler = logging.FileHandler(log_file)
        handler.setLevel(logging.INFO)
        
        # Create formatter
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        
        # Add handler to logger
        if not self.logger.handlers:
            self.logger.addHandler(handler)

    # Essential reporting methods used by main.py

    def report_model_load_failure(self, model_name: str, error: str):
        """Report model loading failure (logging only)"""
        self.model_load_errors.append({'model': model_name, 'error': error, 'time': time.time()})
        self.logger.error(f"Model load failure: {model_name} - {error}")

    def report_model_load_success(self, model_name: str):
        """Report successful model loading"""
        model_type = 'od' if 'od' in model_name.lower() else 'bf' if 'bf' in model_name.lower() else 'unknown'
        if model_type in self.models_loaded:
            self.models_loaded[model_type] = True
            
        self.logger.info(f"Model loaded successfully: {model_name}")

    def report_login_attempt(self, user_id: str, success: bool):
        """Report login attempt for basic tracking (logging only)"""
        current_time = time.time()
        
        if user_id not in self.login_attempts:
            self.login_attempts[user_id] = {'count': 0, 'last_attempt': current_time}
        
        if success:
            # Reset counter on successful login
            self.login_attempts[user_id]['count'] = 0
            self.logger.info(f"Successful login: {user_id}")
        else:
            # Increment failure counter
            self.login_attempts[user_id]['count'] += 1
            self.login_attempts[user_id]['last_attempt'] = current_time
            self.logger.warning(f"Failed login attempt: {user_id} (attempt {self.login_attempts[user_id]['count']})")

    def start_plc_connection_timer(self):
        """Start the PLC connection timeout timer"""
        self.plc_startup_time = time.time()
        self.plc_connection_established = False
        self.logger.info("PLC connection timer started")

    def report_plc_connection_established(self):
        """Report that PLC connection was established"""
        self.plc_connection_established = True
        self.plc_startup_time = None
        self.logger.info("PLC connection established")

    def get_monitoring_status(self) -> Dict[str, Any]:
        """Get current monitoring status"""
        return {
            'models_loaded': self.models_loaded,
            'plc_connection_established': self.plc_connection_established,
            'login_attempts': self.login_attempts
        } 