import requests
from config import Config

PLANS_SEARCH_URL   = f"{Config.MARKETPLACE_BASE_URL}/plans/search"
COUNTIES_URL       = f"{Config.MARKETPLACE_BASE_URL}/counties/by/zip"


def get_county_fips(zipcode: str) -> str:
    """Return the first county FIPS code for a ZIP code."""
    response = requests.get(
        f"{COUNTIES_URL}/{zipcode}",
        params={"apikey": Config.MARKETPLACE_API_KEY},
        timeout=10,
    )
    response.raise_for_status()
    counties = response.json().get("counties", [])
    if not counties:
        raise ValueError(f"No county found for ZIP {zipcode}")
    return counties[0]["fips"]


def search_plans(household: dict, state: str, zipcode: str,
                 market: str = "Individual", year: int = 2024) -> dict:
    countyfips = get_county_fips(zipcode)

    payload = {
        "household": household,
        "market": market,
        "place": {
            "state": state,
            "zipcode": zipcode,
            "countyfips": countyfips,
        },
        "year": year,
    }

    response = requests.post(
        PLANS_SEARCH_URL,
        params={"apikey": Config.MARKETPLACE_API_KEY},
        json=payload,
        timeout=30,
    )
    # Surface the API's error body in the exception message
    if not response.ok:
        raise requests.HTTPError(
            f"{response.status_code} from Marketplace API: {response.text}",
            response=response,
        )
    return response.json()
