"""
HTTP POST triggered Azure Function
"""
import logging
import azure.functions as func

# Configure logger
logger = logging.getLogger(__name__)


def http_post(req: func.HttpRequest) -> func.HttpResponse:
    """
    HTTP POST triggered function
    
    Args:
        req: HTTP request with JSON body containing 'name' and 'age'
        
    Returns:
        HTTP response with personalized message or error
    """
    try:
        req_body = req.get_json()
        name = req_body.get('name')
        age = req_body.get('age')
        
        logger.info(f"Processing POST request. Name: {name}, Age: {age}")

        if name and isinstance(name, str) and age and isinstance(age, int):
            return func.HttpResponse(f"Hello, {name}! You are {age} years old!")
        else:
            return func.HttpResponse(
                "Please provide both 'name' and 'age' in the request body.",
                status_code=400
            )
    except ValueError:
        logger.error("Invalid JSON in request body")
        return func.HttpResponse(
            "Invalid JSON in request body",
            status_code=400
        )
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return func.HttpResponse(
            f"An error occurred: {str(e)}",
            status_code=500
        )