import json
import logging
import sys
import traceback

import azure.functions as func
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)

# Configure logging to stdout

# Clear existing handlers and configure fresh
logging.getLogger().handlers = []
logging.basicConfig(
    level=logging.INFO,
    handlers=[
        logging.StreamHandler(sys.stdout)  # Explicitly output to stdout
    ]
)
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

@app.route(route="zuper_combine_us_ccx_files", methods=["POST"])
def zuper_combine_us_ccx_files(req: func.HttpRequest) -> func.HttpResponse:
    
    try:
        logger.info("=== Starting zuper_combine_us_ccx_files function ===")
        req_body = req.get_json()
        logger.info(f"Request body: {req_body}")
        
        # Process data from Synapse Pipeline
        sunday_date = req_body.get('sunday_date')
        environment = req_body.get('environment')

        # format parameters
        storage_account = "kiddletonlake" + environment
        sunday_date_compact = sunday_date.replace("-", "")

        logger.info(sunday_date)
        logger.info(sunday_date_compact)
        logger.info(environment)
        logger.info(storage_account)

        # set variables
        filename = f"ZuperUSA{sunday_date_compact}.txt"

        # Try Managed Identity or other credentials
        try:
            logging.info("Using DefaultAzureCredential for authentication")
            lake_url = f"https://{storage_account}.blob.core.windows.net"
            lake_client = BlobServiceClient(lake_url, credential=DefaultAzureCredential())
            zuper_url = "https://zupersnow.blob.core.windows.net"
            zuper_client = BlobServiceClient(zuper_url, credential=DefaultAzureCredential())
        except Exception as auth_error:
            logger.info(f"Authentication failed: {str(auth_error)}")
            return func.HttpResponse(
                json.dumps({
                    "status": "error", 
                    "message": "Storage authentication failed. Please configure AZURE_STORAGE_CONNECTION_STRING or enable Managed Identity."
                }),
                status_code=500,
                mimetype="application/json"
                )
        
        # Container names
        raw_container = "raw"
        mart_container = "mart"
        
        # File paths
        file1_blob_path = f"zuperccx/P1AG/USA3/{filename}"
        file2_blob_path = f"zuperccx/P1AG/USA4/{filename}"
        file3_blob_path = f"zuperccx/P1AG/USA5/{filename}"
        output_blob_path = f"zuperccx/P1AG/USA/{filename}"
        logger.info(file1_blob_path)
        logger.info(file2_blob_path)
        logger.info(file3_blob_path)
        logger.info(output_blob_path)
        
        # Read files
        raw_container_client = lake_client.get_container_client(raw_container)
        
        file1_blob = raw_container_client.get_blob_client(file1_blob_path)
        file1_content = file1_blob.download_blob().readall().decode('utf-8').splitlines()
        
        file2_blob = raw_container_client.get_blob_client(file2_blob_path)
        file2_content = file2_blob.download_blob().readall().decode('utf-8').splitlines()
        
        file3_blob = raw_container_client.get_blob_client(file3_blob_path)
        file3_content = file3_blob.download_blob().readall().decode('utf-8').splitlines()
        
        # Remove headers from file2 and file3 (skip first line)
        if len(file2_content) > 1:
            file2_content = file2_content[1:]
        if len(file3_content) > 1:
            file3_content = file3_content[1:]
        
        # Merge files
        merged_content = file1_content + file2_content + file3_content
        merged_text = "\n".join(merged_content)
        
        # Upload merged file
        mart_container_client = lake_client.get_container_client(mart_container)
        output_blob = mart_container_client.get_blob_client(output_blob_path)
        output_blob.upload_blob(merged_text, overwrite=True, blob_type="BlockBlob")

        # copy to zuper
        zuper_container_client = zuper_client.get_container_client("zuperccx")
        # FIXME: change to USA in production
        zuper_output_blob_path = f"P1AG/USADEV/{filename}"  # Path without container name
        zuper_output_blob = zuper_container_client.get_blob_client(zuper_output_blob_path)
        zuper_output_blob.upload_blob(merged_text, overwrite=True)

        # Simple data processing example
        result = {
            "status": "success",
        }
        
        return func.HttpResponse(
            json.dumps(result),
            status_code=200,
            mimetype="application/json"
        )
        
    except Exception as e:
        # Get full traceback with line numbers
        tb_str = traceback.format_exc()
        error_msg = f"Error: {str(e)}\nTraceback:\n{tb_str}"
        
        # Log error with full traceback
        logger.info(f"ERROR OCCURRED:\n{error_msg}")
        
        return func.HttpResponse(
            json.dumps({"status": "error", "message": str(e), "traceback": tb_str}),
            status_code=500,
            mimetype="application/json"
        )
