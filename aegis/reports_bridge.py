"""Puente entre el motor IA-AEGIS y la tabla `reportes` de MySQL (securemapp_db)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from database import get_db_connection
from aegis.bogota_data import INCIDENT_RECOMMENDATIONS
from aegis.geo import get_zone_for_point, normalize_text, resolve_bogota_location
from aegis.models import IncidentReport, IncidentReportCreate


def _infer_severity_from_cat(category: str) -> str:
    norm = normalize_text(category)
    if any(k in norm for k in ["atraco", "robo", "hurto", "acoso", "arma"]):
        return "alta"
    return "media"


def list_reports(
    area_query: Optional[str] = None,
    incident_type: Optional[str] = None,
    limit: int = 50,
) -> list[IncidentReport]:
    """Elimina reportes con más de 1 hora y lee solo los vigentes desde MySQL."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("DELETE FROM reportes WHERE created_at < (NOW() - INTERVAL 1 HOUR)")
        conn.commit()

        cursor.execute(
            """
            SELECT id, category, description, latitude, longitude, created_at
            FROM reportes
            WHERE created_at >= (NOW() - INTERVAL 1 HOUR)
            ORDER BY created_at DESC
            LIMIT %s
            """,
            (limit,),
        )
        rows = cursor.fetchall()
        results: list[IncidentReport] = []

        for row in rows:
            lat = float(row["latitude"])
            lng = float(row["longitude"])
            zone = get_zone_for_point(lat, lng)
            neighborhood = zone["localidad"] if zone else "Bogotá"
            zone_risk = zone["risk"] if zone else "yellow"
            loc_label = zone["name"] if zone else f"Sector ({lat:.4f}, {lng:.4f})"
            cat = row["category"] or "otro"
            desc = row["description"] or ""

            if area_query:
                q = normalize_text(area_query)
                if (
                    q not in normalize_text(loc_label)
                    and q not in normalize_text(neighborhood)
                    and q not in normalize_text(desc)
                ):
                    continue

            if incident_type:
                if normalize_text(incident_type) not in normalize_text(cat):
                    continue

            recs = INCIDENT_RECOMMENDATIONS.get(
                cat,
                ["Evita transitar solo por el punto reportado y llama al 123 ante emergencias."],
            )
            created_dt = row["created_at"] or datetime.now(timezone.utc)

            results.append(
                IncidentReport(
                    id=f"rep-{row['id']}",
                    incident_type=cat,
                    location_text=loc_label,
                    neighborhood=neighborhood,
                    description=desc,
                    time_of_day=str(created_dt),
                    severity=_infer_severity_from_cat(cat),  # type: ignore[arg-type]
                    zone_risk=zone_risk,  # type: ignore[arg-type]
                    lat=lat,
                    lng=lng,
                    created_at=created_dt,
                    source="mysql",
                    recommendations=recs,
                )
            )
        return results
    finally:
        cursor.close()
        conn.close()


def create_report(payload: IncidentReportCreate) -> IncidentReport:
    """Guarda un reporte creado desde el chat de IA directamente en MySQL."""
    if payload.lat is not None and payload.lng is not None:
        lat, lng = payload.lat, payload.lng
        zone = get_zone_for_point(lat, lng)
        neighborhood = zone["localidad"] if zone else "Bogotá"
        zone_risk = zone["risk"] if zone else "yellow"
    else:
        lat, lng, neighborhood, zone_risk = resolve_bogota_location(payload.location_text)

    recs = INCIDENT_RECOMMENDATIONS.get(
        payload.incident_type,
        ["Evita transitar solo por el punto reportado y comunícate con la línea 123 ante emergencias."],
    )

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    new_id = 0
    try:
        cursor.execute("DELETE FROM reportes WHERE created_at < (NOW() - INTERVAL 1 HOUR)")
        cursor.execute("SELECT id FROM usuarios ORDER BY id ASC LIMIT 1")
        user_row = cursor.fetchone()
        if user_row:
            cursor.execute(
                """
                INSERT INTO reportes (usuario_id, category, description, latitude, longitude, is_anonymous)
                VALUES (%s, %s, %s, %s, %s, 1)
                """,
                (user_row["id"], payload.incident_type, payload.description, lat, lng),
            )
            conn.commit()
            new_id = cursor.lastrowid
    except Exception:
        conn.rollback()
    finally:
        cursor.close()
        conn.close()

    return IncidentReport(
        id=f"rep-{new_id}" if new_id else "rep-ia",
        incident_type=payload.incident_type,
        location_text=payload.location_text,
        neighborhood=neighborhood,
        description=payload.description,
        time_of_day=payload.time_of_day,
        severity=payload.severity,
        zone_risk=zone_risk,  # type: ignore[arg-type]
        lat=lat,
        lng=lng,
        created_at=datetime.now(timezone.utc),
        source=payload.source,
        recommendations=recs,
    )