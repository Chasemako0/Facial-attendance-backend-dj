import requests
import logging

logger = logging.getLogger(__name__)


def get_geolocation(ip: str) -> dict:
    """
    Get location data for a given IP address using ipapi.co.

    Args:
        ip (str): IP address to lookup.

    Returns:
        dict: Location info including city, country, region, etc.
    """
    try:
        if ip == "127.0.0.1":
            return {"city": "Localhost", "country": "Local Network"}

        response = requests.get(f"https://ipapi.co/{ip}/json/", timeout=3)
        if response.status_code == 200:
            data = response.json()
            return {
                "city": data.get("city"),
                "country": data.get("country_name"),
                "region": data.get("region"),
                "ip": ip,
            }
    except requests.RequestException as e:
        logger.warning("Geolocation failed for IP %s: %s", ip, e)

    return {"city": "Unknown", "country": "Unknown", "ip": ip}
