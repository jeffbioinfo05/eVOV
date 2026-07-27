"""
geo_utils.py — RADAGAST
Geospatial utility functions.
"""
from __future__ import annotations
import math


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    return 2 * R * math.asin(math.sqrt(a))


def is_in_americas(lat: float, lon: float) -> bool:
    return (-168.0 <= lon <= -34.0) and (-56.0 <= lat <= 83.0)


def get_americas_region(lat: float, lon: float) -> str:
    if not is_in_americas(lat, lon):
        return "outside_americas"
    if lat >= 60:
        return "Arctic / Subarctic North America"
    if lat >= 50:
        return "Boreal North America"
    if lat >= 30:
        return "Temperate North America"
    if lat >= 23:
        return "Subtropical North America"
    if lat >= 7:
        return "Mexico / Central America"
    if lat >= -5 and lon >= -82:
        return "Northern South America"
    if lat >= -15:
        return "Central Amazonia"
    if lat >= -23:
        return "Central South America"
    if lat >= -35:
        return "Southern South America"
    return "Patagonia / Southern Cone"


def coord_to_dms(dd: float, is_lat: bool) -> str:
    direction = ("N" if dd >= 0 else "S") if is_lat else ("E" if dd >= 0 else "W")
    dd = abs(dd)
    deg = int(dd)
    minutes = int((dd - deg) * 60)
    seconds = (dd - deg - minutes/60) * 3600
    return f"{deg}°{minutes}'{seconds:.1f}\"{direction}"
