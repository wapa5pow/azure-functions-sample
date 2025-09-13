import logging
import sys

import azure.functions as func

# Import functions from functions folder
from functions.httpget import http_get
from functions.httppost import http_post
from functions.zuper_combine_us_ccx_files import zuper_combine_us_ccx_files

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)

# Configure logging to stdout
logging.getLogger().handlers = []
logging.basicConfig(
    level=logging.INFO,
    handlers=[
        logging.StreamHandler(sys.stdout)  # Explicitly output to stdout
    ]
)

# Register HTTP GET function
app.route(route="httpget", methods=["GET"])(http_get)

# Register HTTP POST function
app.route(route="httppost", methods=["POST"])(http_post)

# Register the zuper_combine_us_ccx_files function
app.route(route="zuper_combine_us_ccx_files", methods=["POST"])(zuper_combine_us_ccx_files)
