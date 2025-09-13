"""
HTTP GET triggered Azure Function
"""
import logging
import azure.functions as func

# Configure logger
logger = logging.getLogger(__name__)


def http_get(req: func.HttpRequest) -> func.HttpResponse:
    """
    HTTP GET triggered function
    
    Args:
        req: HTTP request with query parameter 'name'
        
    Returns:
        HTTP response with greeting message
    """
    name = req.params.get("name", "World")
    
    logger.info(f"Processing GET request. Name: {name}")
    
    return func.HttpResponse(f"Hello, {name}!")