"""Utilidades geoespaciales para Bogotá: distancias, polígonos y geocodificación."""

from __future__ import annotations

import math
import unicodedata
from typing import Optional

import httpx

from aegis.bogota_data import BOGOTA_NODES, BOGOTA_ZONES, NodeDef, ZoneDef


def normalize_text(text: str) -> str:
    """Normaliza texto removiendo tildes y convirtiendo a minúsculas."""
    normalized = unicodedata.normalize("NFD", text.lower().strip())
    return "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calcula la distancia geodésica en kilómetros entre dos coordenadas."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def point_in_polygon(lat: float, lng: float, polygon: list[list[float]]) -> bool:
    """Algoritmo ray-casting para verificar si (lat, lng) está dentro de un polígono."""
    inside = False
    n = len(polygon)
    j = n - 1
    for i in range(n):
        yi, xi = polygon[i][0], polygon[i][1]
        yj, xj = polygon[j][0], polygon[j][1]
        intersects = ((yi > lat) != (yj > lat)) and (
            lng < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-12) + xi
        )
        if intersects:
            inside = not inside
        j = i
    return inside


def get_zone_for_point(lat: float, lng: float) -> Optional[ZoneDef]:
    """Devuelve la zona de riesgo que contiene un punto, priorizando mayor riesgo si hay solapamiento."""
    matches = [z for z in BOGOTA_ZONES if point_in_polygon(lat, lng, z["polygon"])]
    if not matches:
        return None
    priority = {"red": 3, "yellow": 2, "green": 1}
    matches.sort(key=lambda z: priority.get(z["risk"], 0), reverse=True)
    return matches[0]


def _nearest_node(lat: float, lng: float) -> NodeDef:
    """Encuentra el nodo del grafo vial más cercano a una coordenada (lat, lng)."""
    return min(BOGOTA_NODES, key=lambda n: haversine_km(lat, lng, n["lat"], n["lng"]))


def _geocode_bogota_nominatim(query: str) -> Optional[tuple[str, float, float]]:
    """Consulta Nominatim limitado a Bogotá para cualquier dirección, parque o barrio."""
    try:
        resp = httpx.get(
            "https://nominatim.openstreetmap.org/search",
            params={
                "q": f"{query}, Bogotá, Colombia",
                "format": "json",
                "limit": 1,
                "viewbox": "-74.26,4.45,-73.98,4.85",
                "bounded": 1,
            },
            headers={"User-Agent": "SecureMappBogota/2.0"},
            timeout=4.0,
        )
        if resp.status_code == 200:
            items = resp.json()
            if items:
                lat = float(items[0]["lat"])
                lng = float(items[0]["lon"])
                label = items[0].get("display_name", query).split(",")[0].strip()
                return label, lat, lng
    except Exception:
        pass
    return None


def find_node_by_text(query: str) -> Optional[NodeDef]:
    """Resuelve un barrio, calle o hito de Bogotá al nodo del grafo (con respaldo Nominatim)."""
    q = normalize_text(query)
    if not q:
        return None

    # 1. Coincidencia exacta por id o nombre
    for node in BOGOTA_NODES:
        if q == normalize_text(node["id"]) or q == normalize_text(node["name"]):
            return node

    # 2. Coincidencia por alias más específico
    best_node: Optional[NodeDef] = None
    best_score = 0
    for node in BOGOTA_NODES:
        candidates = [node["name"], node["localidad"], *node["aliases"]]
        for alias in candidates:
            norm_alias = normalize_text(alias)
            if not norm_alias:
                continue
            if norm_alias in q or q in norm_alias:
                score = len(norm_alias) + (10 if norm_alias == q else 0)
                if score > best_score:
                    best_score = score
                    best_node = node

    if best_node:
        return best_node

    # 3. Coincidencia por tokens compartidos
    q_tokens = {tok for tok in q.replace("/", " ").replace(",", " ").split() if len(tok) > 2}
    if q_tokens:
        for node in BOGOTA_NODES:
            text_bag = normalize_text(" ".join([node["name"], node["localidad"], *node["aliases"]]))
            bag_tokens = set(text_bag.split())
            overlap = len(q_tokens & bag_tokens)
            if overlap > best_score:
                best_score = overlap
                best_node = node

    if best_node:
        return best_node

    # 4. Geocodificación abierta en Bogotá (Nominatim) -> engancha al nodo vial más cercano
    geo = _geocode_bogota_nominatim(query)
    if geo:
        label, lat, lng = geo
        nearest = _nearest_node(lat, lng)
        return {
            "id": nearest["id"],
            "name": f"{label} ({nearest['localidad']})",
            "aliases": [q],
            "localidad": nearest["localidad"],
            "lat": lat,
            "lng": lng,
        }

    return None


def resolve_bogota_location(location_text: str) -> tuple[float, float, str, str]:
    """Resuelve una descripción de lugar en Bogotá a (lat, lng, barrio, riesgo_zona)."""
    node = find_node_by_text(location_text)
    if node:
        zone = get_zone_for_point(node["lat"], node["lng"])
        risk = zone["risk"] if zone else "yellow"
        return node["lat"], node["lng"], node["localidad"], risk

    q = normalize_text(location_text)
    for zone in BOGOTA_ZONES:
        if normalize_text(zone["name"]) in q or normalize_text(zone["localidad"]) in q:
            poly = zone["polygon"]
            avg_lat = sum(pt[0] for pt in poly) / len(poly)
            avg_lng = sum(pt[1] for pt in poly) / len(poly)
            return avg_lat, avg_lng, zone["localidad"], zone["risk"]

    return 4.6382, -74.0695, "Bogotá (ubicación aproximada)", "yellow"