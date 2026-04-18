"""
nws.py — National Weather Service API wrapper
Resolves zip codes, city names, and county names to NWS grid points,
then fetches forecasts, current conditions, and alerts.
"""
 
import aiohttp
import asyncio
from dataclasses import dataclass
from typing import Optional
 
# NWS requires a User-Agent header identifying your app
HEADERS = {
    "User-Agent": "(WeatherBot/1.0, contact@yourbot.example)",
    "Accept": "application/geo+json",
}
 
GEOCODE_URL = "https://nominatim.openstreetmap.org/search"
NWS_POINTS_URL = "https://api.weather.gov/points/{lat},{lon}"
NWS_ALERTS_URL = "https://api.weather.gov/alerts/active"
 
 
@dataclass
class Location:
    display_name: str
    lat: float
    lon: float
 
 
@dataclass
class WeatherData:
    location: Location
    office: str
    grid_x: int
    grid_y: int
    forecast_url: str
    hourly_url: str
    forecast_zone: str
    county: str
    timezone: str
 
 
async def resolve_location(query: str) -> Optional[Location]:
    """
    Resolve a zip code, city name, or county name to lat/lon
    using the Nominatim geocoding API (OpenStreetMap).
    Returns None if not found.
    """
    params = {
        "q": query,
        "format": "json",
        "limit": 1,
        "countrycodes": "us",  # Restrict to US (NWS is US-only)
    }
    headers = {"User-Agent": "WeatherBot/1.0"}
 
    async with aiohttp.ClientSession() as session:
        async with session.get(GEOCODE_URL, params=params, headers=headers) as resp:
            if resp.status != 200:
                return None
            data = await resp.json()
            if not data:
                return None
            result = data[0]
            return Location(
                display_name=result["display_name"],
                lat=float(result["lat"]),
                lon=float(result["lon"]),
            )
 
 
async def get_nws_metadata(location: Location) -> Optional[WeatherData]:
    """
    Given a lat/lon, fetch the NWS grid point metadata.
    This tells us which office handles the area and gives us forecast URLs.
    """
    url = NWS_POINTS_URL.format(lat=round(location.lat, 4), lon=round(location.lon, 4))
 
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=HEADERS) as resp:
            if resp.status != 200:
                return None
            data = await resp.json()
            props = data.get("properties", {})
            return WeatherData(
                location=location,
                office=props.get("cwa", "Unknown"),
                grid_x=props.get("gridX", 0),
                grid_y=props.get("gridY", 0),
                forecast_url=props.get("forecast", ""),
                hourly_url=props.get("forecastHourly", ""),
                forecast_zone=props.get("forecastZone", ""),
                county=props.get("county", ""),
                timezone=props.get("timeZone", "America/Chicago"),
            )
 
 
async def get_forecast(weather: WeatherData, hourly: bool = False) -> Optional[dict]:
    """
    Fetch the 7-day (or hourly) forecast for a resolved NWS grid point.
    Returns the raw 'periods' list from the forecast response.
    """
    url = weather.hourly_url if hourly else weather.forecast_url
    if not url:
        return None
 
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=HEADERS) as resp:
            if resp.status != 200:
                return None
            data = await resp.json()
            return data.get("properties", {}).get("periods", [])
 
 
async def get_alerts(weather: WeatherData) -> list[dict]:
    """
    Fetch any active weather alerts for the location's zone.
    Returns a list of alert feature properties.
    """
    # Extract zone ID from the URL (e.g., "https://api.weather.gov/zones/forecast/TXZ218")
    zone_id = weather.forecast_zone.split("/")[-1] if weather.forecast_zone else None
    if not zone_id:
        return []
 
    params = {"zone": zone_id}
    async with aiohttp.ClientSession() as session:
        async with session.get(NWS_ALERTS_URL, params=params, headers=HEADERS) as resp:
            if resp.status != 200:
                return []
            data = await resp.json()
            features = data.get("features", [])
            return [f.get("properties", {}) for f in features]
 
 
async def lookup(query: str) -> tuple[Optional[WeatherData], Optional[str]]:
    """
    Top-level convenience function: resolve a user query to full NWS weather data.
    Returns (WeatherData, error_message). On success, error_message is None.
    """
    location = await resolve_location(query)
    if not location:
        return None, f"Could not find a US location matching **{query}**. Try a zip code, city name, or county name."
 
    weather = await get_nws_metadata(location)
    if not weather:
        return None, (
            f"Found **{location.display_name}** but the National Weather Service "
            "doesn't have data for that area. NWS only covers US territories."
        )
 
    return weather, None
 