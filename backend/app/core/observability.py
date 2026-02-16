import time
import json
import logging
import uuid
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from datetime import datetime

# --- Structured Logging Configuration ---

class JsonFormatter(logging.Formatter):
    """
    Formatter that outputs JSON structured logs.
    """
    def format(self, record):
        log_record = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
            "funcName": record.funcName,
            "lineno": record.lineno,
        }
        if hasattr(record, "request_id"):
            log_record["request_id"] = record.request_id
        if record.exc_info:
            log_record["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_record)

def setup_logging():
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    # Console handler with JSON formatting
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(JsonFormatter())
    logger.addHandler(console_handler)
    
    # Disable default uvicorn access log to prevent duplicates
    logging.getLogger("uvicorn.access").handlers = []

# --- Metrics Middleware ---

class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        start_time = time.time()
        
        # Log request start
        logging.info(f"Request started: {request.method} {request.url.path}", extra={"request_id": request_id})
        
        response = await call_next(request)
        
        process_time = time.time() - start_time
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = str(process_time)
        
        # Log request completion with duration and status
        logging.info(
            f"Request finished: {request.method} {request.url.path} {response.status_code}", 
            extra={
                "request_id": request_id, 
                "duration": process_time,
                "status_code": response.status_code,
                "path": request.url.path
            }
        )
        
        return response

# --- Prometheus Metrics Endpoint Mock ---
# In a real setup, we would use prometheus_client here.
# For this task, we will expose a summary of metrics via internal endpoint.

_metrics = {
    "requests_total": 0,
    "errors_total": 0,
    "last_request_time": None
}

def get_internal_metrics():
    return _metrics
