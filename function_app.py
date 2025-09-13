import json
import logging
import traceback
from datetime import datetime

import azure.functions as func
from azure.storage.blob import BlobServiceClient

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)

@app.route(route="httpget", methods=["GET"])
def http_get(req: func.HttpRequest) -> func.HttpResponse:
    name = req.params.get("name", "World")

    logging.info(f"Processing GET request. Name: {name}")

    return func.HttpResponse(f"Hello, {name}!")

@app.route(route="httppost", methods=["POST"])
def http_post(req: func.HttpRequest) -> func.HttpResponse:
    try:
        req_body = req.get_json()
        name = req_body.get('name')
        age = req_body.get('age')
        
        logging.info(f"Processing POST request. Name: {name}")

        if name and isinstance(name, str) and age and isinstance(age, int):
            return func.HttpResponse(f"Hello, {name}! You are {age} years old!")
        else:
            return func.HttpResponse(
                "Please provide both 'name' and 'age' in the request body.",
                status_code=400
            )
    except ValueError:
        return func.HttpResponse(
            "Invalid JSON in request body",
            status_code=400
        )

@app.route(route="synapse_pipeline", methods=["POST"])
def synapse_pipeline(req: func.HttpRequest) -> func.HttpResponse:
    try:
        req_body = req.get_json()
        
        # Process data from Synapse Pipeline
        pipeline_name = req_body.get('pipelineName')
        data = req_body.get('data')
        
        logging.info(f"Synapse Pipeline: {pipeline_name} - Processing data")
        
        # Simple data processing example
        result = {
            "status": "success",
            "pipelineName": pipeline_name,
            "processedRecords": len(data) if data else 0,
            "timestamp": datetime.now().isoformat()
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
        print(error_msg)
        print(f"ERROR OCCURRED:\n{error_msg}")
        
        return func.HttpResponse(
            json.dumps({"status": "error", "message": str(e), "traceback": tb_str}),
            status_code=500,
            mimetype="application/json"
        )

@app.route(route="zuper_combine_us_ccx_files", methods=["POST"])
def zuper_combine_us_ccx_files(req: func.HttpRequest) -> func.HttpResponse:
    # Configure logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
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

        print(sunday_date)
        print(sunday_date_compact)
        print(environment)
        print(storage_account)

        # set variables
        filename = f"ZuperUSA{sunday_date_compact}.txt"

        # Try Managed Identity or other credentials
        try:
            from azure.identity import DefaultAzureCredential
            logging.info("Using DefaultAzureCredential for authentication")
            account_url = f"https://{storage_account}.blob.core.windows.net"
            blob_service_client = BlobServiceClient(account_url, credential=DefaultAzureCredential())
        except Exception as auth_error:
            print(f"Authentication failed: {str(auth_error)}")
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
        
        # Read files with detailed debugging
        print(f"Container: {raw_container}")
        print(f"File1 path: {file1_blob_path}")
        print(f"File2 path: {file2_blob_path}")
        print(f"File3 path: {file3_blob_path}")
        print(f"Storage account URL: https://{storage_account}.blob.core.windows.net")
        
        raw_container_client = blob_service_client.get_container_client(raw_container)
        
        # List blobs in container to verify paths
        print(f"\nListing blobs in container '{raw_container}':")
        try:
            blobs = raw_container_client.list_blobs(name_starts_with="zuperccx/P1AG/")
            blob_count = 0
            for blob in blobs:
                blob_count += 1
                print(f"  - {blob.name}")
                if blob_count >= 10:  # Limit output
                    print("  ... (more blobs exist)")
                    break
            if blob_count == 0:
                print(f"  No blobs found with prefix 'zuperccx/P1AG/'")
        except Exception as list_error:
            print(f"  Error listing blobs: {list_error}")
        
        file1_blob = raw_container_client.get_blob_client(file1_blob_path)
        print(f"\nAttempting to download: {file1_blob_path}")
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
        mart_container_client = blob_service_client.get_container_client(mart_container)
        output_blob = mart_container_client.get_blob_client(output_blob_path)
        output_blob.upload_blob(merged_text, overwrite=True)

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
        print(f"ERROR OCCURRED:\n{error_msg}")
        
        return func.HttpResponse(
            json.dumps({"status": "error", "message": str(e), "traceback": tb_str}),
            status_code=500,
            mimetype="application/json"
        )
