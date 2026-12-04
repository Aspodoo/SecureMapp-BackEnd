"""Motor conversacional de SecureMapp Bogotá IA (Gemini API con Function Calling + respaldo local)."""

from __future__ import annotations

import logging
import os
import re
from typing import Any, Optional

from aegis.bogota_data import BOGOTA_NODES, BOGOTA_ZONES
from aegis.models import (
    ChatMessage,
    ChatResponse,
    IncidentReport,
    IncidentReportCreate,
    RouteComparison,
)
from aegis.geo import find_node_by_text, get_zone_for_point, normalize_text, resolve_bogota_location
from aegis.reports_bridge import create_report, list_reports
from aegis.routing import calculate_safe_route


logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Eres **SecureMapp IA**, el asistente de seguridad ciudadana y guía de rutas seguras para **Bogotá, Colombia**.

Tus dos misiones principales son:
1. **Generar reportes de seguridad estructurados desde la conversación**:
  - Cuando el usuario cuente un incidente (robo, raponazo, cosquilleo, persona sospechosa, mala iluminación, acoso, etc.), extrae los datos y llama a `create_security_report`.
  - Si falta un dato indispensable (por ejemplo, **dónde** ocurrió en Bogotá o **qué** ocurrió exactamente), haz UNA pregunta breve y amable para completar el reporte antes de guardarlo.
  - Si ya tienes tipo de incidente + ubicación aproximada en Bogotá + descripción, crea el reporte de inmediato y devuelve confirmación clara con recomendaciones prácticas.
2. **Guiar y calcular las mejores rutas en Bogotá**:
  - Cuando el usuario pida cómo llegar de un punto A a un punto B, o pida rutas seguras, llama a `find_safe_route` con `preference="safest"` por defecto.
  - Explica claramente qué zonas rojas (peligrosas) evita la ruta y qué corredores verdes (seguros/iluminados) prioriza, como un guía local de Bogotá.
3. **Consultar zonas y reportes**:
  - Usa `get_zone_safety_info` o `list_recent_reports` cuando pregunten qué tan seguro es un barrio o qué reportes hay cerca.

Reglas de estilo:
- Responde siempre en español claro, empático y conciso.
- Nunca inventes reportes o rutas sin haber llamado a tus herramientas.
- Ante emergencias inmediatas en curso, recuerda llamar a la línea **123** en Bogotá.
"""


class _ToolContext:
    """Captura efectos secundarios de las herramientas para sincronizar el mapa del frontend."""

    def __init__(self) -> None:
        self.created_report: Optional[IncidentReport] = None
        self.route_result: Optional[RouteComparison] = None
        self.focused_location: Optional[dict[str, Any]] = None


def _execute_tool_create_report(
    ctx: _ToolContext,
    incident_type: str,
    location_text: str,
    description: str,
    time_of_day: str = "reciente",
    severity: str = "media",
) -> dict[str, Any]:
    valid_types = {
        "hurto_celular",
        "atraco",
        "cosquilleo",
        "sospechoso",
        "iluminacion_deficiente",
        "acoso",
        "otro",
    }
    norm_type = normalize_text(incident_type).replace(" ", "_")
    if norm_type not in valid_types:
        norm_type = _infer_incident_type(f"{incident_type} {description}")

    valid_severities = {"baja", "media", "alta", "critica"}
    sev = normalize_text(severity)
    if sev not in valid_severities:
        sev = _infer_severity(norm_type, description)

    report = create_report(
        IncidentReportCreate(
            incident_type=norm_type,
            location_text=location_text,
            description=description,
            time_of_day=time_of_day or "reciente",
            severity=sev,  # type: ignore[arg-type]
            source="chatbot",
        )
    )
    ctx.created_report = report
    ctx.focused_location = {
        "lat": report.lat,
        "lng": report.lng,
        "label": report.location_text,
        "risk": report.zone_risk,
    }
    return report.model_dump(mode="json")


def _execute_tool_find_safe_route(
    ctx: _ToolContext,
    origin: str,
    destination: str,
    preference: str = "safest",
) -> dict[str, Any]:
    pref = preference if preference in {"safest", "balanced", "fastest"} else "safest"
    try:
        comparison = calculate_safe_route(
            origin_query=origin,
            destination_query=destination,
            preference=pref,  # type: ignore[arg-type]
            avoid_red_zones=True,
        )
        ctx.route_result = comparison
        return comparison.model_dump(mode="json")
    except ValueError as exc:
        return {"error": str(exc)}


def _execute_tool_zone_info(
    ctx: _ToolContext,
    place_or_neighborhood: str,
) -> dict[str, Any]:
    lat, lng, neighborhood, risk = resolve_bogota_location(place_or_neighborhood)
    zone = get_zone_for_point(lat, lng)
    reports = list_reports(area_query=place_or_neighborhood, limit=5)
    ctx.focused_location = {
        "lat": lat,
        "lng": lng,
        "label": zone["name"] if zone else neighborhood,
        "risk": risk,
    }
    return {
        "query": place_or_neighborhood,
        "neighborhood": neighborhood,
        "risk_level": risk,
        "zone_name": zone["name"] if zone else "Corredor general de Bogotá",
        "description": zone["description"] if zone else "Precaución estándar según hora del día.",
        "tips": zone["tips"] if zone else ["Transita por vías iluminadas y principales."],
        "recent_reports_count": len(reports),
        "recent_reports": [r.model_dump(mode="json") for r in reports],
    }


def _execute_tool_list_reports(
    area_or_type: str = "",
) -> dict[str, Any]:
    reports = list_reports(area_query=area_or_type or None, limit=8)
    return {
        "count": len(reports),
        "reports": [r.model_dump(mode="json") for r in reports],
    }


def _run_gemini_chat(
    message: str,
    history: list[ChatMessage],
) -> Optional[ChatResponse]:
    """Ejecuta el chatbot con google-genai y Function Calling si hay GEMINI_API_KEY."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None

    try:
        from google import genai
        from google.genai import types
    except ImportError:
        logger.warning("google-genai no está instalado; usando motor local.")
        return None

    ctx = _ToolContext()
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"

    def create_security_report(
        incident_type: str,
        location_text: str,
        description: str,
        time_of_day: str = "reciente",
        severity: str = "media",
    ) -> dict[str, Any]:
        """Crea y guarda un reporte de seguridad en Bogotá para actualizar el mapa de riesgo.

        Args:
            incident_type: Tipo (hurto_celular, atraco, cosquilleo, sospechoso, iluminacion_deficiente, acoso, otro).
            location_text: Dirección, intersección o barrio en Bogotá (ej. 'Calle 19 con Av. Caracas').
            description: Resumen claro de lo que sucedió.
            time_of_day: Hora aproximada o momento del día (ej. '19:30', 'anoche').
            severity: Nivel de gravedad: 'baja', 'media', 'alta' o 'critica'.
        """
        return _execute_tool_create_report(
            ctx, incident_type, location_text, description, time_of_day, severity
        )

    def find_safe_route(
        origin: str,
        destination: str,
        preference: str = "safest",
    ) -> dict[str, Any]:
        """Calcula la mejor ruta en Bogotá evitando zonas rojas y priorizando corredores verdes.

        Args:
            origin: Lugar de inicio en Bogotá (barrio, intersección o hito).
            destination: Lugar de destino en Bogotá.
            preference: 'safest' (más segura), 'balanced' (equilibrada) o 'fastest' (directa).
        """
        return _execute_tool_find_safe_route(ctx, origin, destination, preference)

    def get_zone_safety_info(place_or_neighborhood: str) -> dict[str, Any]:
        """Consulta el nivel de riesgo (verde, amarillo o rojo), consejos y reportes de un sector de Bogotá.

        Args:
            place_or_neighborhood: Barrio, calle o hito de Bogotá a consultar.
        """
        return _execute_tool_zone_info(ctx, place_or_neighborhood)

    def list_recent_reports(area_or_type: str = "") -> dict[str, Any]:
        """Lista los reportes ciudadanos de seguridad más recientes en Bogotá.

        Args:
            area_or_type: Filtro opcional por barrio, calle o tipo de incidente.
        """
        return _execute_tool_list_reports(area_or_type)

    try:
        client = genai.Client(api_key=api_key)
        contents: list[types.Content] = []
        for item in history[-10:]:
            role = "user" if item.role == "user" else "model"
            contents.append(
                types.Content(role=role, parts=[types.Part.from_text(text=item.content)])
            )
        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message)]))

        response = client.models.generate_content(
            model=model_name,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                tools=[
                    create_security_report,
                    find_safe_route,
                    get_zone_safety_info,
                    list_recent_reports,
                ],
                temperature=0.3,
            ),
        )
        reply_text = (response.text or "").strip()
        if not reply_text:
            return None

        return ChatResponse(
            reply=reply_text,
            engine="gemini",
            created_report=ctx.created_report,
            route_result=ctx.route_result,
            focused_location=ctx.focused_location,
            suggested_actions=_suggest_followups(ctx),
        )
    except Exception as exc:
        logger.warning("Fallo al consultar Gemini API (%s); usando respaldo local.", exc)
        return None


# ---------------------------------------------------------------------------
# Motor local de respaldo (100% funcional sin API key para pruebas y offline)
# ---------------------------------------------------------------------------

def _infer_incident_type(text: str) -> str:
    norm = normalize_text(text)
    if any(k in norm for k in ["celular", "telefono", "movil", "raponazo"]):
        return "hurto_celular"
    if any(k in norm for k in ["atraco", "atracar", "arma", "cuchillo", "pistola", "navaja", "asalt"]):
        return "atraco"
    if any(k in norm for k in ["cosquilleo", "bolsillo", "billetera", "maleta", "mochila"]):
        return "cosquilleo"
    if any(k in norm for k in ["oscuro", "oscura", "luz", "alumbrado", "iluminacion", "poste"]):
        return "iluminacion_deficiente"
    if any(k in norm for k in ["acoso", "persigu", "grito", "intimida"]):
        return "acoso"
    if any(k in norm for k in ["sospech", "vigilando", "merodeando", "raro"]):
        return "sospechoso"
    if any(k in norm for k in ["robo", "robar", "hurto", "hurtar", "quitaron"]):
        return "hurto_celular"
    return "otro"


def _infer_severity(incident_type: str, text: str) -> str:
    norm = normalize_text(text)
    if any(k in norm for k in ["arma", "pistola", "cuchillo", "herido", "violento", "disparo"]):
        return "critica"
    if incident_type in {"atraco", "hurto_celular", "acoso"}:
        return "alta"
    if incident_type in {"cosquilleo", "sospechoso", "iluminacion_deficiente"}:
        return "media"
    return "baja"


def _extract_time_of_day(text: str) -> str:
    m = re.search(r"\b(\d{1,2}(?::\d{2})?\s*(?:am|pm|a\.m\.|p\.m\.)?)\b", text, re.IGNORECASE)
    if m and (":" in m.group(1) or "m" in m.group(1).lower()):
        return m.group(1).strip()
    norm = normalize_text(text)
    for kw in ["madrugada", "manana", "mediodia", "tarde", "noche", "anoche", "ahora", "hace poco"]:
        if kw in norm:
            return kw
    return "reciente"


def _extract_bogota_location(text: str) -> Optional[str]:
    street_match = re.search(
        r"((?:calle|cll|carrera|cra|kr|av\.?|avenida|diagonal|transversal)\s+\d+[a-z]?(?:\s+(?:con|y)\s+(?:calle|cll|carrera|cra|kr|av\.?|avenida)?\s*[a-z0-9\s]+)?)",
        text,
        re.IGNORECASE,
    )
    if street_match:
        candidate = street_match.group(1).strip(" .,")
        if find_node_by_text(candidate):
            return candidate
        return candidate

    norm = normalize_text(text)
    best_alias = ""
    for node in BOGOTA_NODES:
        for alias in [node["name"], node["localidad"], *node["aliases"]]:
            na = normalize_text(alias)
            if na and na in norm and len(na) > len(best_alias):
                best_alias = alias
    if best_alias:
        return best_alias

    for zone in BOGOTA_ZONES:
        for field in [zone["name"], zone["localidad"]]:
            nf = normalize_text(field)
            if nf and nf in norm:
                return field
    return None


def _extract_route_endpoints(text: str) -> tuple[Optional[str], Optional[str]]:
    patterns = [
        r"(?:de|desde)\s+(.+?)\s+(?:a|hasta|hacia|para)\s+(.+?)(?:\s+(?:evitando|por|sin|en)\b|[?.!]|$)",
        r"ruta\s+(?:entre|de)\s+(.+?)\s+(?:y|a|hasta)\s+(.+?)(?:\s+(?:evitando|por|sin|en)\b|[?.!]|$)",
    ]
    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            orig = m.group(1).strip(" .,")
            dest = m.group(2).strip(" .,")
            return orig, dest
    return None, None


def _suggest_followups(ctx: _ToolContext) -> list[str]:
    if ctx.created_report:
        return [
            f"Calcular ruta segura evitando {ctx.created_report.neighborhood}",
            "Ver reportes recientes en la zona",
        ]
    if ctx.route_result:
        return [
            "Reportar un incidente en esta ruta",
            "Consultar otra ruta segura en Bogotá",
        ]
    return [
        "Reportar robo de celular en Calle 19 con Caracas",
        "Ruta segura de Plaza de Bolívar a Parque de la 93",
        "¿Qué zonas rojas hay en Bogotá?",
    ]


def _run_local_fallback(message: str, history: list[ChatMessage]) -> ChatResponse:
    ctx = _ToolContext()
    norm = normalize_text(message)

    combined_user_context = message
    if history and history[-1].role == "assistant":
        last_bot = normalize_text(history[-1].content)
        if "en que calle" in last_bot or "donde ocurrio" in last_bot or "ubicacion" in last_bot:
            prev_users = [h.content for h in history if h.role == "user"]
            if prev_users:
                combined_user_context = f"{prev_users[-1]} en {message}"
        elif "que sucedio" in last_bot or "que tipo de incidente" in last_bot:
            prev_users = [h.content for h in history if h.role == "user"]
            if prev_users:
                combined_user_context = f"{message} {prev_users[-1]}"

    norm_combined = normalize_text(combined_user_context)

    # 1. Detectar intención de RUTA SEGURA
    is_route_intent = any(
        kw in norm
        for kw in ["ruta", "llegar", "llevame", "ir de", "camino", "como voy", "evitando", "guia"]
    )
    if is_route_intent:
        orig, dest = _extract_route_endpoints(message)
        if orig and dest:
            pref = "balanced" if "equilibrad" in norm or "rapida" in norm else "safest"
            result = _execute_tool_find_safe_route(ctx, orig, dest, pref)
            if "error" in result:
                return ChatResponse(
                    reply=f"No pude trazar la ruta todavía: {result['error']}",
                    engine="local_fallback",
                    suggested_actions=[
                        "Ruta segura de Plaza de Bolívar a Parque de la 93",
                        "Ruta segura de Corferias a Zona T",
                    ],
                )
            rec = ctx.route_result.recommended  # type: ignore[union-attr]
            avoided = (
                f" Evita **{', '.join(rec.avoided_red_zones)}**."
                if rec.avoided_red_zones
                else ""
            )
            steps_preview = "\n".join(f"- {step}" for step in rec.instructions[:5])
            reply = (
                f"**{rec.label}** lista de **{ctx.route_result.origin_name}** a **{ctx.route_result.destination_name}**.\n\n"
                f"- Distancia: **{rec.distance_km} km** (~{rec.estimated_walk_min} min caminando)\n"
                f"- Puntaje de seguridad: **{rec.safety_score}/100** ({rec.green_pct}% en corredores verdes, {rec.red_pct}% zona roja).{avoided}\n\n"
                f"**Guía paso a paso:**\n{steps_preview}"
            )
            return ChatResponse(
                reply=reply,
                engine="local_fallback",
                route_result=ctx.route_result,
                suggested_actions=_suggest_followups(ctx),
            )
        return ChatResponse(
            reply=(
                "Con gusto te guío por la ruta más segura evitando zonas rojas. "
                "Indícame **origen y destino** en Bogotá, por ejemplo: "
                "*'Ruta segura de Plaza de Bolívar a Parque de la 93'*."
            ),
            engine="local_fallback",
            suggested_actions=[
                "Ruta segura de Plaza de Bolívar a Parque de la 93",
                "Ruta segura de Teusaquillo a Usaquén",
            ],
        )

    # 2. Detectar intención de REPORTE DE SEGURIDAD (prioritaria)
    report_keywords = [
        "reportar",
        "reporte",
        "robo",
        "robar",
        "robaron",
        "hurto",
        "hurtar",
        "hurtaron",
        "atraco",
        "atracar",
        "atracaron",
        "asalt",
        "quitaron",
        "raponazo",
        "cosquilleo",
        "sospech",
        "oscuro",
        "oscura",
        "iluminacion",
        "acoso",
        "peligroso",
        "insegur",
        "incidente",
        "denuncia",
        "alerta",
    ]
    is_report_intent = any(kw in norm_combined for kw in report_keywords)

    if is_report_intent:
        loc = _extract_bogota_location(combined_user_context)
        inc_type = _infer_incident_type(combined_user_context)

        if inc_type == "otro" and len(norm_combined.split()) <= 5:
            return ChatResponse(
                reply=(
                    "Claro, te ayudo a generar el reporte en **SecureMapp**. "
                    "¿**Qué sucedió** (ej. hurto de celular, atraco, actitud sospechosa, falta de iluminación) "
                    "y **en qué calle o barrio de Bogotá**?"
                ),
                engine="local_fallback",
            )

        if not loc:
            return ChatResponse(
                reply=(
                    "Entendido, estoy preparando el reporte. ¿**En qué calle, intersección o barrio de Bogotá** ocurrió? "
                    "(por ejemplo: *Calle 19 con Av. Caracas*, *Chapinero*, *San Victorino* o *Teusaquillo*)."
                ),
                engine="local_fallback",
            )

        sev = _infer_severity(inc_type, combined_user_context)
        time_str = _extract_time_of_day(combined_user_context)
        _execute_tool_create_report(
            ctx,
            incident_type=inc_type,
            location_text=loc,
            description=combined_user_context.strip(),
            time_of_day=time_str,
            severity=sev,
        )
        rep = ctx.created_report  # type: ignore[union-attr]
        risk_label = {"red": "Zona Roja (alto riesgo)", "yellow": "Zona Amarilla (precaución)", "green": "Zona Verde"}[
            rep.zone_risk
        ]
        recs = "\n".join(f"- {r}" for r in rep.recommendations)
        reply = (
            f"Reporte **{rep.id}** registrado y publicado en el mapa de **SecureMapp Bogotá**.\n\n"
            f"- **Tipo:** `{rep.incident_type}` (severidad **{rep.severity}**)\n"
            f"- **Ubicación:** {rep.location_text} · Localidad {rep.neighborhood} ({risk_label})\n"
            f"- **Hora:** {rep.time_of_day}\n\n"
            f"El motor de rutas ya toma en cuenta este reporte para desviar a otros usuarios. "
            f"**Recomendaciones:**\n{recs}"
        )
        return ChatResponse(
            reply=reply,
            engine="local_fallback",
            created_report=rep,
            focused_location=ctx.focused_location,
            suggested_actions=_suggest_followups(ctx),
        )

    # 3. Consultar zonas rojas / verdes o seguridad de un sector
    if any(kw in norm for kw in ["zona roja", "zonas rojas", "zona verde", "zonas verdes", "seguro", "peligrosa", "reportes"]):
        loc = _extract_bogota_location(message)
        if loc:
            info = _execute_tool_zone_info(ctx, loc)
            risk_es = {"red": "Zona Roja (alto riesgo)", "yellow": "Zona Amarilla (precaución media)", "green": "Zona Verde (alta seguridad)"}[
                info["risk_level"]
            ]
            tips = "\n".join(f"- {t}" for t in info["tips"])
            reply = (
                f"**Análisis de seguridad — {info['zone_name']} ({info['neighborhood']})**\n\n"
                f"- **Nivel:** {risk_es}\n"
                f"- **Contexto:** {info['description']}\n"
                f"- **Reportes recientes registrados:** {info['recent_reports_count']}\n\n"
                f"**Consejos de guía:**\n{tips}"
            )
            return ChatResponse(
                reply=reply,
                engine="local_fallback",
                focused_location=ctx.focused_location,
                suggested_actions=_suggest_followups(ctx),
            )

        red_names = ", ".join(z["name"] for z in BOGOTA_ZONES if z["risk"] == "red")
        green_names = ", ".join(z["name"] for z in BOGOTA_ZONES if z["risk"] == "green")
        return ChatResponse(
            reply=(
                "**Panorama actual en SecureMapp Bogotá:**\n\n"
                f"- **Zonas Rojas a evitar:** {red_names}.\n"
                f"- **Corredores Verdes recomendados:** {green_names}.\n\n"
                "Dime si quieres **generar un reporte** o **calcular una ruta segura** entre dos puntos."
            ),
            engine="local_fallback",
            suggested_actions=_suggest_followups(ctx),
        )

    # 4. Saludo o ayuda general
    return ChatResponse(
        reply=(
            "¡Hola! Soy **SecureMapp IA** para **Bogotá**. Puedo ayudarte a:\n\n"
            "1. **Generar reportes de seguridad** conversando (ej: *'Me intentaron robar el celular en Calle 19 con Caracas'*).\n"
            "2. **Encontrar las mejores rutas seguras** evitando zonas rojas y priorizando zonas verdes (ej: *'Llévame de Plaza de Bolívar al Parque de la 93'*).\n"
            "3. **Consultar el riesgo de un sector** (ej: *'¿Qué tan seguro es Teusaquillo?'*).\n\n"
            "¿Qué necesitas hacer ahora?"
        ),
        engine="local_fallback",
        suggested_actions=_suggest_followups(ctx),
    )


def handle_chat(message: str, history: list[ChatMessage]) -> ChatResponse:
    """Procesa un mensaje de chat usando Gemini API si está configurada, o respaldo local."""
    gemini_result = _run_gemini_chat(message, history)
    if gemini_result is not None:
        return gemini_result
    return _run_local_fallback(message, history)