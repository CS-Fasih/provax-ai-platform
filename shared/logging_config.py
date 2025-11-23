"""
Structured logging configuration for all services.
Provides JSON-formatted logs with tracing information.
"""

import os
import sys
import logging
import json
from datetime import datetime
from typing import Any, Dict

try:
    # Try old package name first
    from pythonjsonlogger import jsonlogger
except ImportError:
    # Use new package name (python-json-logger)
    try:
        import pythonjsonlogger.jsonlogger as jsonlogger
    except ImportError:
        # Last resort: create a basic JSON formatter
        class jsonlogger:
            class JsonFormatter(logging.Formatter):
                def format(self, record):
                    return json.dumps({
                        'message': record.getMessage(),
                        'level': record.levelname,
                        'timestamp': datetime.utcnow().isoformat() + 'Z'
                    })


class CustomJsonFormatter(jsonlogger.JsonFormatter):
    """Custom JSON formatter with additional fields."""
    
    def add_fields(self, log_record: Dict[str, Any], record: logging.LogRecord, message_dict: Dict[str, Any]):
        """Add custom fields to log record."""
        super().add_fields(log_record, record, message_dict)
        
        # Add timestamp in ISO format
        log_record['timestamp'] = datetime.utcnow().isoformat() + 'Z'
        
        # Add log level
        log_record['level'] = record.levelname
        
        # Add service name from environment
        log_record['service'] = os.getenv('MODULE_NAME', 'unknown')
        
        # Add model version
        log_record['model_version'] = os.getenv('MODEL_VERSION', 'unknown')
        
        # Remove default asctime
        log_record.pop('asctime', None)


def setup_logging(
    level: str = None,
    log_format: str = None,
    service_name: str = None
) -> logging.Logger:
    """
    Configure structured logging.
    
    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_format: 'json' or 'text'
        service_name: Service name for logging context
        
    Returns:
        Configured logger
    """
    # Get configuration from environment or parameters
    level = level or os.getenv('LOG_LEVEL', 'INFO')
    log_format = log_format or os.getenv('LOG_FORMAT', 'json')
    
    if service_name:
        os.environ['MODULE_NAME'] = service_name
    
    # Configure root logger
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, level.upper()))
    
    # Remove existing handlers
    logger.handlers.clear()
    
    # Create handler
    handler = logging.StreamHandler(sys.stdout)
    
    # Set formatter based on format type
    if log_format.lower() == 'json':
        formatter = CustomJsonFormatter(
            '%(timestamp)s %(level)s %(name)s %(message)s'
        )
    else:
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    
    # Reduce noise from third-party libraries
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('botocore').setLevel(logging.WARNING)
    logging.getLogger('s3transfer').setLevel(logging.WARNING)
    logging.getLogger('PIL').setLevel(logging.WARNING)
    
    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get logger for specific module.
    
    Args:
        name: Logger name (typically __name__)
        
    Returns:
        Logger instance
    """
    return logging.getLogger(name)


class ContextLogger:
    """Logger wrapper that adds context to all log messages."""
    
    def __init__(self, logger: logging.Logger, **context):
        """
        Initialize context logger.
        
        Args:
            logger: Base logger
            **context: Context fields to add to all logs
        """
        self.logger = logger
        self.context = context
    
    def _log(self, level: int, msg: str, *args, **kwargs):
        """Log with context."""
        # Merge context into extra
        extra = kwargs.get('extra', {})
        extra.update(self.context)
        kwargs['extra'] = extra
        self.logger.log(level, msg, *args, **kwargs)
    
    def debug(self, msg: str, *args, **kwargs):
        self._log(logging.DEBUG, msg, *args, **kwargs)
    
    def info(self, msg: str, *args, **kwargs):
        self._log(logging.INFO, msg, *args, **kwargs)
    
    def warning(self, msg: str, *args, **kwargs):
        self._log(logging.WARNING, msg, *args, **kwargs)
    
    def error(self, msg: str, *args, **kwargs):
        self._log(logging.ERROR, msg, *args, **kwargs)
    
    def critical(self, msg: str, *args, **kwargs):
        self._log(logging.CRITICAL, msg, *args, **kwargs)
    
    def with_context(self, **additional_context):
        """Create new logger with additional context."""
        new_context = {**self.context, **additional_context}
        return ContextLogger(self.logger, **new_context)


def get_context_logger(name: str, **context) -> ContextLogger:
    """
    Get context logger with initial context.
    
    Args:
        name: Logger name
        **context: Initial context fields
        
    Returns:
        ContextLogger instance
    """
    logger = logging.getLogger(name)
    return ContextLogger(logger, **context)


# Example usage for services
def create_request_logger(job_id: str, vehicle_id: str = None) -> ContextLogger:
    """
    Create logger for a specific request/job.
    
    Args:
        job_id: Job identifier
        vehicle_id: Optional vehicle identifier
        
    Returns:
        Context logger with job info
    """
    context = {'job_id': job_id}
    if vehicle_id:
        context['vehicle_id'] = vehicle_id
    
    return get_context_logger(__name__, **context)
