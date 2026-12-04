"""Motor de enrutamiento seguro en Bogotá con ajuste real a calles (OSRM)."""

from __future__ import annotations

import heapq
from typing import Optional

import httpx

from aegis.bogota_data import BOGOTA_EDGES, BOGOTA_NODES, EdgeDef, NodeDef
from aegis.models import IncidentReport, RouteComparison, RouteOption, RoutePreference
from aegis.geo import find_node_by_text, get_zone_for_point, haversine_km
from aegis.reports_bridge import list_reports


NODE_MAP: dict[str, NodeDef] = {n["id"]: n for n in BOGOTA_NODES}

RISK_MULTIPLIER = {
    "safest": {"green": 0.72, "yellow": 1.65, "red": 7.5},
    "balanced": {"green": 0.85, "yellow": 1.25, "red": 3.2},
    "fastest": {"green": 1.0, "yellow": 1.0, "red": 1.0},
}

SEVERITY_PENALTY = {
    "baja": 0.15,
    "media": 0.35,
    "alta": 0.70,
    "critica": 1.15,
}


def _build_adjacency() -> dict[str, list[tuple[str, EdgeDef]]]:
    adj: dict[str, list[tuple[str, EdgeDef]]] = {n["id"]: [] for n in BOGOTA_NODES}
    for edge in BOGOTA_EDGES:
        adj[edge["source"]].append((edge["target"], edge))
        adj[edge["target"]].append((edge["source"], edge))
    return adj


ADJACENCY = _build_adjacency()


def _snap_waypoints_to_streets(waypoints: list[list[float]]) -> tuple[list[list[float]], Optional[float]]:
    """Ajusta los puntos de la ruta a las calles reales de Bogotá mediante OSRM."""
    if len(waypoints) < 2:
        return waypoints, None

    coords_param = ";".join(f"{lng},{lat}" for lat, lng in waypoints)
    for profile in ("foot", "driving"):
        url = f"https://router.project-osrm.org/route/v1/{profile}/{coords_param}"
        try:
            resp = httpx.get(
                url,
                params={"overview": "full", "geometries": "geojson"},
                timeout=4.5,
            )
            if resp.status_code == 200:
                data = resp.json()
                routes = data.get("routes") or []
                if routes and routes[0].get("geometry", {}).get("coordinates"):
                    raw_coords = routes[0]["geometry"]["coordinates"]
                    snapped = [[pt[1], pt[0]] for pt in raw_coords]
                    dist_km = round(float(routes[0].get("distance", 0)) / 1000.0, 2)
                    return snapped, (dist_km if dist_km > 0 else None)
        except Exception:
            continue

    return waypoints, None


def _evaluate_edge(
    src_id: str,
    dst_id: str,
    edge: EdgeDef,
    reports: list[IncidentReport],
) -> dict:
    src = NODE_MAP[src_id]
    dst = NODE_MAP[dst_id]
    dist_km = haversine_km(src["lat"], src["lng"], dst["lat"], dst["lng"])

    samples = 5
    zone_counts = {"green": 0, "yellow": 0, "red": 0}
    red_zone_names: set[str] = set()
    nearby_reports = 0
    report_penalty = 0.0
    counted_report_ids: set[str] = set()

    for i in range(samples):
        t = i / (samples - 1)
        lat = src["lat"] + t * (dst["lat"] - src["lat"])
        lng = src["lng"] + t * (dst["lng"] - src["lng"])
        zone = get_zone_for_point(lat, lng)
        risk = zone["risk"] if zone else "yellow"
        zone_counts[risk] += 1
        if zone and risk == "red":
            red_zone_names.add(zone["name"])

        for rep in reports:
            if rep.id in counted_report_ids:
                continue
            if haversine_km(lat, lng, rep.lat, rep.lng) <= 0.45:
                counted_report_ids.add(rep.id)
                nearby_reports += 1
                report_penalty += SEVERITY_PENALTY.get(rep.severity, 0.35)

    if zone_counts["red"] > 0:
        dominant_risk = "red"
    elif zone_counts["green"] >= zone_counts["yellow"]:
        dominant_risk = "green"
    else:
        dominant_risk = "yellow"

    return {
        "dist_km": dist_km,
        "dominant_risk": dominant_risk,
        "zone_counts": zone_counts,
        "red_zone_names": red_zone_names,
        "nearby_reports": nearby_reports,
        "report_penalty": report_penalty,
        "lighting": edge["lighting"],
        "street": edge["street"],
    }


def _dijkstra(
    start_node: NodeDef,
    end_node: NodeDef,
    preference: RoutePreference,
    reports: list[IncidentReport],
    avoid_red_zones: bool = True,
) -> Optional[RouteOption]:
    start_id = start_node["id"]
    end_id = end_node["id"]
    multipliers = RISK_MULTIPLIER[preference]
    pq: list[tuple[float, str]] = [(0.0, start_id)]
    best_cost: dict[str, float] = {start_id: 0.0}
    prev_node: dict[str, tuple[str, dict]] = {}

    while pq:
        curr_cost, curr_id = heapq.heappop(pq)
        if curr_id == end_id:
            break
        if curr_cost > best_cost.get(curr_id, float("inf")):
            continue

        for nxt_id, edge in ADJACENCY.get(curr_id, []):
            eval_info = _evaluate_edge(curr_id, nxt_id, edge, reports)
            dist_km = eval_info["dist_km"]

            if preference == "fastest":
                step_cost = dist_km
            else:
                mult = multipliers[eval_info["dominant_risk"]]
                if avoid_red_zones and eval_info["dominant_risk"] == "red":
                    mult *= 2.0
                lighting_factor = {"alta": 0.9, "media": 1.0, "baja": 1.35}.get(
                    eval_info["lighting"], 1.0
                )
                step_cost = dist_km * mult * lighting_factor + eval_info["report_penalty"]

            new_cost = curr_cost + step_cost
            if new_cost < best_cost.get(nxt_id, float("inf")):
                best_cost[nxt_id] = new_cost
                prev_node[nxt_id] = (curr_id, eval_info)
                heapq.heappush(pq, (new_cost, nxt_id))

    if end_id not in prev_node and start_id != end_id:
        return None

    node_path: list[str] = [end_id]
    edge_infos: list[dict] = []
    cursor = end_id
    while cursor != start_id:
        parent_id, info = prev_node[cursor]
        node_path.append(parent_id)
        edge_infos.append(info)
        cursor = parent_id
    node_path.reverse()
    edge_infos.reverse()

    waypoints = [[NODE_MAP[nid]["lat"], NODE_MAP[nid]["lng"]] for nid in node_path]
    waypoints[0] = [start_node["lat"], start_node["lng"]]
    waypoints[-1] = [end_node["lat"], end_node["lng"]]

    if preference == "fastest":
        street_coords, street_km = _snap_waypoints_to_streets([waypoints[0], waypoints[-1]])
    else:
        street_coords, street_km = _snap_waypoints_to_streets(waypoints)

    node_names = [NODE_MAP[nid]["name"] for nid in node_path]
    node_names[0] = start_node["name"]
    node_names[-1] = end_node["name"]
    streets = [info["street"] for info in edge_infos]

    fallback_km = round(sum(info["dist_km"] for info in edge_infos), 2)
    total_km = street_km if street_km else max(0.3, fallback_km)
    walk_min = max(1, round((total_km / 4.5) * 60))

    total_samples = sum(sum(info["zone_counts"].values()) for info in edge_infos) or 1
    green_samples = sum(info["zone_counts"]["green"] for info in edge_infos)
    yellow_samples = sum(info["zone_counts"]["yellow"] for info in edge_infos)
    red_samples = sum(info["zone_counts"]["red"] for info in edge_infos)

    green_pct = round((green_samples / total_samples) * 100, 1)
    yellow_pct = round((yellow_samples / total_samples) * 100, 1)
    red_pct = round((red_samples / total_samples) * 100, 1)

    nearby_reports_count = sum(info["nearby_reports"] for info in edge_infos)
    raw_score = 82 + (green_pct * 0.18) - (yellow_pct * 0.22) - (red_pct * 0.85) - (nearby_reports_count * 4)
    safety_score = max(5, min(99, round(raw_score)))

    instructions: list[str] = []
    for idx, info in enumerate(edge_infos):
        origin_name = node_names[idx]
        target_name = node_names[idx + 1]
        risk_tag = {
            "green": "Corredor verde / alta vigilancia",
            "yellow": "Precaución media",
            "red": "ZONA ROJA - precaución extrema",
        }[info["dominant_risk"]]
        instructions.append(
            f"Desde {origin_name}, sigue por {info['street']} hacia {target_name} "
            f"({info['dist_km']:.2f} km · {risk_tag})."
        )

    label_map = {
        "safest": "Ruta Segura SecureMapp",
        "balanced": "Ruta Equilibrada",
        "fastest": "Ruta Directa (menor distancia)",
    }

    return RouteOption(
        mode=preference,
        label=label_map[preference],
        coordinates=street_coords,
        node_names=node_names,
        streets=streets,
        instructions=instructions,
        distance_km=total_km,
        estimated_walk_min=walk_min,
        safety_score=safety_score,
        green_pct=green_pct,
        yellow_pct=yellow_pct,
        red_pct=red_pct,
        avoided_red_zones=[],
        nearby_reports_count=nearby_reports_count,
    )


def calculate_safe_route(
    origin_query: str,
    destination_query: str,
    preference: RoutePreference = "safest",
    avoid_red_zones: bool = True,
) -> RouteComparison:
    """Calcula la ruta recomendada sobre calles reales y la compara con la directa."""
    origin_node = find_node_by_text(origin_query)
    dest_node = find_node_by_text(destination_query)

    if not origin_node:
        raise ValueError(
            f"No encontré el punto de origen '{origin_query}' en Bogotá. "
            "Prueba con un barrio o hito como Fontibón, Plaza de Bolívar, Chapinero, Teusaquillo o Usaquén."
        )
    if not dest_node:
        raise ValueError(
            f"No encontré el destino '{destination_query}' en Bogotá. "
            "Prueba con un barrio o hito como Parque de la 93, Fontibón, Usaquén, Salitre o Kennedy."
        )
    if (
        origin_node["id"] == dest_node["id"]
        and haversine_km(origin_node["lat"], origin_node["lng"], dest_node["lat"], dest_node["lng"]) < 0.3
    ):
        raise ValueError("El origen y el destino corresponden al mismo punto en Bogotá.")

    reports = list_reports(limit=100)
    recommended = _dijkstra(
        origin_node,
        dest_node,
        preference=preference,
        reports=reports,
        avoid_red_zones=avoid_red_zones,
    )
    direct = _dijkstra(
        origin_node,
        dest_node,
        preference="fastest",
        reports=reports,
        avoid_red_zones=False,
    )

    if not recommended:
        raise ValueError("No se pudo calcular una ruta entre los puntos seleccionados.")

    if direct:
        direct_red_zones: set[str] = set()
        for lat, lng in direct.coordinates[:: max(1, len(direct.coordinates) // 25)]:
            zone = get_zone_for_point(lat, lng)
            if zone and zone["risk"] == "red":
                direct_red_zones.add(zone["name"])

        rec_red_zones: set[str] = set()
        for lat, lng in recommended.coordinates[:: max(1, len(recommended.coordinates) // 25)]:
            zone = get_zone_for_point(lat, lng)
            if zone and zone["risk"] == "red":
                rec_red_zones.add(zone["name"])

        recommended.avoided_red_zones = sorted(direct_red_zones - rec_red_zones)

    if direct and recommended.node_names != direct.node_names:
        extra_km = round(max(0.0, recommended.distance_km - direct.distance_km), 2)
        avoided_text = (
            f" evitando {', '.join(recommended.avoided_red_zones)}"
            if recommended.avoided_red_zones
            else " reduciendo exposición a zonas de riesgo"
        )
        summary = (
            f"Ruta Segura ({recommended.distance_km} km, puntaje {recommended.safety_score}/100) "
            f"prioriza corredores verdes ({recommended.green_pct}%){avoided_text}. "
            f"La ruta directa sería {extra_km} km más corta ({direct.distance_km} km)."
        )
    else:
        summary = (
            f"Ruta recomendada de {recommended.distance_km} km (~{recommended.estimated_walk_min} min caminando) "
            f"con puntaje de seguridad {recommended.safety_score}/100 y {recommended.green_pct}% en corredores verdes."
        )

    return RouteComparison(
        origin_name=origin_node["name"],
        destination_name=dest_node["name"],
        recommended=recommended,
        alternative_direct=direct if (direct and direct.node_names != recommended.node_names) else None,
        summary=summary,
    )