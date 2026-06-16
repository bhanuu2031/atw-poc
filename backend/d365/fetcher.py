"""
D365 Data Fetcher — routes between dummy data and live Dataverse API
based on USE_DUMMY_DATA environment variable.

When USE_DUMMY_DATA=true  → returns data from dummy_data/dealers.py
When USE_DUMMY_DATA=false → calls Dataverse OData API via connector.py
"""

import os
from dotenv import load_dotenv

load_dotenv()

USE_DUMMY = os.getenv("USE_DUMMY_DATA", "true").lower() == "true"


def get_dealers() -> list[dict]:
    """
    Fetch all dealer records.
    Returns raw dealer dicts (before scoring).
    """
    if USE_DUMMY:
        from dummy_data.dealers import get_all_dealers
        return get_all_dealers()

    # --- Live D365 path (activate when D365 access confirmed) ---
    from d365.connector import dataverse_get
    result = dataverse_get("accounts", params={
        "$select": "accountid,name,_ownerid_value,creditlimit,creditused",
        "$filter": "statecode eq 0",  # Active accounts only
        "$orderby": "name asc",
    })
    # TODO: Transform Dataverse account records into scoring-engine format
    # This requires mapping orders, DSO, payment history from related entities
    raise NotImplementedError(
        "Live D365 fetching not yet implemented. Set USE_DUMMY_DATA=true."
    )


def get_dealer(dealer_id: str) -> dict | None:
    """Fetch a single dealer by ID."""
    if USE_DUMMY:
        from dummy_data.dealers import get_dealer_by_id
        return get_dealer_by_id(dealer_id)

    from d365.connector import dataverse_get
    result = dataverse_get(f"accounts({dealer_id})")
    return result


def is_using_dummy_data() -> bool:
    return USE_DUMMY
