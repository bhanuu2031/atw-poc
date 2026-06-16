"""
D365 / Azure Entra ID Authentication
OAuth 2.0 Client Credentials flow.

INACTIVE when USE_DUMMY_DATA=true.
Activate by setting D365 credentials in .env:
  AZURE_TENANT_ID=...
  AZURE_CLIENT_ID=...
  AZURE_CLIENT_SECRET=...
  D365_INSTANCE_URL=https://<your-org>.crm6.dynamics.com
"""

import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

_token_cache: dict = {"token": None, "expires_at": 0}


def get_bearer_token() -> str:
    """
    Obtain (or reuse cached) OAuth 2.0 bearer token from Azure Entra ID.
    Raises RuntimeError if D365 credentials are not configured.
    """
    tenant_id     = os.getenv("AZURE_TENANT_ID")
    client_id     = os.getenv("AZURE_CLIENT_ID")
    client_secret = os.getenv("AZURE_CLIENT_SECRET")
    instance_url  = os.getenv("D365_INSTANCE_URL")

    if not all([tenant_id, client_id, client_secret, instance_url]):
        raise RuntimeError(
            "D365 credentials not configured. "
            "Set AZURE_TENANT_ID, AZURE_CLIENT_ID, AZURE_CLIENT_SECRET, "
            "and D365_INSTANCE_URL in your .env file."
        )

    # Reuse token if still valid (with 60s buffer)
    if _token_cache["token"] and time.time() < _token_cache["expires_at"] - 60:
        return _token_cache["token"]

    url = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token"
    payload = {
        "grant_type":    "client_credentials",
        "client_id":     client_id,
        "client_secret": client_secret,
        "scope":         f"{instance_url}/.default",
    }

    resp = requests.post(url, data=payload, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    _token_cache["token"]      = data["access_token"]
    _token_cache["expires_at"] = time.time() + data.get("expires_in", 3600)

    return _token_cache["token"]


def get_dataverse_headers() -> dict:
    """Return headers for Dataverse OData API calls."""
    token = get_bearer_token()
    instance_url = os.getenv("D365_INSTANCE_URL", "")
    return {
        "Authorization":    f"Bearer {token}",
        "Accept":           "application/json",
        "OData-MaxVersion": "4.0",
        "OData-Version":    "4.0",
        "Content-Type":     "application/json; charset=utf-8",
        "Prefer":           "odata.include-annotations=OData.Community.Display.V1.FormattedValue",
    }


def dataverse_get(endpoint: str, params: dict | None = None) -> dict:
    """
    Make a GET request to the Dataverse OData API.
    
    Args:
        endpoint: Path after /api/data/v9.2/ (e.g. "accounts")
        params:   Optional OData query parameters ($select, $filter, etc.)
    
    Returns:
        Parsed JSON response.
    """
    instance_url = os.getenv("D365_INSTANCE_URL", "")
    url = f"{instance_url}/api/data/v9.2/{endpoint}"
    headers = get_dataverse_headers()

    resp = requests.get(url, headers=headers, params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()
