"""
Azure Function to combine US CCX files from multiple sources
"""
import json
import logging
import traceback
from typing import List, Tuple

import azure.functions as func
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient

# Configure logger
logger = logging.getLogger(__name__)

# Constants
STORAGE_ACCOUNT_PREFIX = "kiddletonlake"
ZUPER_STORAGE_URL = "https://zupersnow.blob.core.windows.net"
ZUPER_CONTAINER = "zuperccx"
FILE_PREFIX = "ZuperUSA"
BASE_PATH = "P1AG"


def _validate_request_body(req_body: dict) -> Tuple[str, str]:
    """
    Validate and extract required parameters from request body
    
    Args:
        req_body: Request body dictionary
        
    Returns:
        Tuple of (sunday_date, environment)
        
    Raises:
        ValueError: If required parameters are missing
    """
    sunday_date = req_body.get('sunday_date')
    environment = req_body.get('environment')
    
    if not sunday_date or not environment:
        raise ValueError("Missing required parameters: 'sunday_date' and 'environment'")
    
    return sunday_date, environment


def _get_zuper_storage_client() -> BlobServiceClient:
    """
    Initialize storage client for zuper storage account
    
    Returns:
        BlobServiceClient for zuper storage
    """
    credential = DefaultAzureCredential()
    zuper_client = BlobServiceClient(ZUPER_STORAGE_URL, credential=credential)
    return zuper_client


def _read_file_content(container_client, blob_path: str) -> List[str]:
    """
    Read content from a blob file
    
    Args:
        container_client: Container client
        blob_path: Path to the blob
        
    Returns:
        List of lines from the file
    """
    blob_client = container_client.get_blob_client(blob_path)
    content = blob_client.download_blob().readall().decode('utf-8').splitlines()
    return content


def _merge_files(file1_content: List[str], file2_content: List[str], file3_content: List[str]) -> str:
    """
    Merge three files, removing headers from file2 and file3
    
    Args:
        file1_content: Content of first file (with header)
        file2_content: Content of second file
        file3_content: Content of third file
        
    Returns:
        Merged content as string
    """
    # Remove headers from file2 and file3 (skip first line)
    if len(file2_content) > 1:
        file2_content = file2_content[1:]
    if len(file3_content) > 1:
        file3_content = file3_content[1:]
    
    # Merge all content
    merged_content = file1_content + file2_content + file3_content
    return "\n".join(merged_content)


def _upload_blob(container_client, blob_path: str, content: str) -> None:
    """
    Upload content to a blob
    
    Args:
        container_client: Container client
        blob_path: Path for the blob
        content: Content to upload
    """
    blob_client = container_client.get_blob_client(blob_path)
    blob_client.upload_blob(content, overwrite=True, blob_type="BlockBlob")


def zuper_combine_us_ccx_files(req: func.HttpRequest) -> func.HttpResponse:
    """
    Azure Function to combine US CCX files from USA3, USA4, USA5 into a single file
    
    Args:
        req: HTTP request with JSON body containing:
            - sunday_date: Date in YYYY-MM-DD format
            - environment: Environment name (dev, prod, etc.)
            
    Returns:
        HTTP response with success/error status
    """
    try:
        logger.info("=== Starting zuper_combine_us_ccx_files function ===")
        
        # Parse and validate request
        req_body = req.get_json()
        logger.info(f"Request body: {req_body}")
        sunday_date, environment = _validate_request_body(req_body)
        
        # Prepare parameters
        storage_account = f"{STORAGE_ACCOUNT_PREFIX}{environment}"
        sunday_date_compact = sunday_date.replace("-", "")
        filename = f"{FILE_PREFIX}{sunday_date_compact}.txt"
        
        logger.info(f"Processing: date={sunday_date}, env={environment}, storage={storage_account}")
        
        # Initialize storage client
        try:
            zuper_client = _get_zuper_storage_client()
            logger.info("Storage client initialized successfully")
        except Exception as auth_error:
            logger.error(f"Authentication failed: {auth_error}")
            return func.HttpResponse(
                json.dumps({
                    "status": "error",
                    "message": "Storage authentication failed. Ensure Managed Identity is configured."
                }),
                status_code=500,
                mimetype="application/json"
            )
        
        # Define blob paths
        source_paths = {
            'USA3': f"{BASE_PATH}/USA3/{filename}",
            'USA4': f"{BASE_PATH}/USA4/{filename}",
            'USA5': f"{BASE_PATH}/USA5/{filename}"
        }
        output_path = f"{BASE_PATH}/USA/{filename}"
        zuper_output_path = f"P1AG/USADEV/{filename}"  # FIXME: Change to USA in production
        
        logger.info(f"Source paths: {source_paths}")
        logger.info(f"Output paths: lake={output_path}, zuper={zuper_output_path}")
        
        # Read source files
        zuper_container = zuper_client.get_container_client(ZUPER_CONTAINER)
        
        logger.info("Reading source files...")
        file1_content = _read_file_content(zuper_container, source_paths['USA3'])
        file2_content = _read_file_content(zuper_container, source_paths['USA4'])
        file3_content = _read_file_content(zuper_container, source_paths['USA5'])
        
        logger.info(f"Files read: USA3={len(file1_content)} lines, USA4={len(file2_content)} lines, USA5={len(file3_content)} lines")
        
        # Merge files
        merged_text = _merge_files(file1_content, file2_content, file3_content)
        logger.info(f"Files merged: total {len(merged_text.splitlines())} lines")
        
        # Upload to zuper storage
        _upload_blob(zuper_container, zuper_output_path, merged_text)
        logger.info(f"Uploaded to zuper: {zuper_output_path}")
        
        # Success response
        result = {
            "status": "success",
            "files_processed": 3,
            "output_locations": {
                "zuper": f"zupersnow/{ZUPER_CONTAINER}/{zuper_output_path}"
            },
            "total_lines": len(merged_text.splitlines())
        }
        
        return func.HttpResponse(
            json.dumps(result),
            status_code=200,
            mimetype="application/json"
        )
        
    except ValueError as ve:
        logger.error(f"Validation error: {ve}")
        return func.HttpResponse(
            json.dumps({"status": "error", "message": str(ve)}),
            status_code=400,
            mimetype="application/json"
        )
        
    except Exception as e:
        # Log full error with traceback
        tb_str = traceback.format_exc()
        logger.error(f"Unexpected error: {str(e)}\nTraceback:\n{tb_str}")
        
        return func.HttpResponse(
            json.dumps({
                "status": "error",
                "message": str(e),
                "traceback": tb_str
            }),
            status_code=500,
            mimetype="application/json"
        )
