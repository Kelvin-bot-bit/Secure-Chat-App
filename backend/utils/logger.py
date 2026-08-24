# backend/utils/logger.py
import logging
import sys
from datetime import datetime
from logging.handlers import RotatingFileHandler
import json
import os
from flask import request, has_request_context

class JSONFormatter(logging.Formatter):
    """
    Custom JSON formatter for logs
    """
    def format(self, record):
        log_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'level': record.levelname,
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno,
            'message': record.getMessage()
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)
        
        # Add request context if available
        if has_request_context():
            log_data['request'] = {
                'method': request.method,
                'path': request.path,
                'ip': request.remote_addr,
                'user_agent': request.headers.get('User-Agent')
            }
        
        return json.dumps(log_data)

def setup_logging(app=None):
    """
    Setup logging configuration
    """
    # Create logs directory if it doesn't exist
    if not os.path.exists('logs'):
        os.makedirs('logs')
    
    # Configure root logger
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)
    
    # Remove existing handlers
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG)
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    # File handler with rotation
    file_handler = RotatingFileHandler(
        'logs/app.log',
        maxBytes=10485760,  # 10MB
        backupCount=10
    )
    file_handler.setLevel(logging.INFO)
    
    # Use JSON formatter for file logs
    json_formatter = JSONFormatter()
    file_handler.setFormatter(json_formatter)
    logger.addHandler(file_handler)
    
    # Error file handler
    error_handler = RotatingFileHandler(
        'logs/error.log',
        maxBytes=10485760,  # 10MB
        backupCount=10
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(json_formatter)
    logger.addHandler(error_handler)
    
    # Access log handler
    access_handler = RotatingFileHandler(
        'logs/access.log',
        maxBytes=10485760,  # 10MB
        backupCount=10
    )
    access_handler.setLevel(logging.INFO)
    access_handler.setFormatter(json_formatter)
    logger.addHandler(access_handler)
    
    # Set logging levels for third-party libraries
    logging.getLogger('werkzeug').setLevel(logging.WARNING)
    logging.getLogger('sqlalchemy').setLevel(logging.WARNING)
    logging.getLogger('socketio').setLevel(logging.WARNING)
    logging.getLogger('engineio').setLevel(logging.WARNING)
    
    if app:
        app.logger.handlers = logger.handlers
        app.logger.setLevel(logger.level)
    
    return logger

def get_logger(name: str = None) -> logging.Logger:
    """
    Get a logger instance
    """
    if name:
        return logging.getLogger(name)
    return logging.getLogger()

def log_request():
    """
    Log request details
    """
    logger = get_logger()
    logger.info(f"Request: {request.method} {request.path} - IP: {request.remote_addr}")

def log_error(error: Exception, context: dict = None):
    """
    Log an error with context
    """
    logger = get_logger()
    
    log_data = {
        'error': str(error),
        'type': error.__class__.__name__
    }
    
    if context:
        log_data['context'] = context
    
    if has_request_context():
        log_data['request'] = {
            'method': request.method,
            'path': request.path,
            'ip': request.remote_addr,
            'user_agent': request.headers.get('User-Agent')
        }
        if request.get_json():
            log_data['request']['body'] = request.get_json()
    
    logger.error(json.dumps(log_data), exc_info=True)

def log_info(message: str, context: dict = None):
    """
    Log info message with context
    """
    logger = get_logger()
    
    log_data = {'message': message}
    if context:
        log_data['context'] = context
    
    if has_request_context():
        log_data['request'] = {
            'method': request.method,
            'path': request.path,
            'ip': request.remote_addr
        }
    
    logger.info(json.dumps(log_data))

def log_warning(message: str, context: dict = None):
    """
    Log warning message with context
    """
    logger = get_logger()
    
    log_data = {'message': message}
    if context:
        log_data['context'] = context
    
    if has_request_context():
        log_data['request'] = {
            'method': request.method,
            'path': request.path,
            'ip': request.remote_addr
        }
    
    logger.warning(json.dumps(log_data))

def log_debug(message: str, context: dict = None):
    """
    Log debug message with context
    """
    logger = get_logger()
    
    if logger.isEnabledFor(logging.DEBUG):
        log_data = {'message': message}
        if context:
            log_data['context'] = context
        
        if has_request_context():
            log_data['request'] = {
                'method': request.method,
                'path': request.path,
                'ip': request.remote_addr
            }
        
        logger.debug(json.dumps(log_data))

def log_security_event(action: str, user_id: int = None, details: dict = None):
    """
    Log security-related events
    """
    logger = get_logger('security')
    
    log_data = {
        'action': action,
        'timestamp': datetime.utcnow().isoformat()
    }
    
    if user_id:
        log_data['user_id'] = user_id
    
    if details:
        log_data['details'] = details
    
    if has_request_context():
        log_data['ip'] = request.remote_addr
        log_data['user_agent'] = request.headers.get('User-Agent')
    
    logger.info(json.dumps(log_data))

class LoggerMiddleware:
    """
    Middleware for logging requests and responses
    """
    def __init__(self, app):
        self.app = app
        self.logger = get_logger()
    
    def __call__(self, environ, start_response):
        # Log request
        path = environ.get('PATH_INFO', '')
        method = environ.get('REQUEST_METHOD', '')
        
        self.logger.info(f"Request: {method} {path}")
        
        # Process request
        return self.app(environ, start_response)