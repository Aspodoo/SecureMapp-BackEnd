"""Modelos de datos Pydantic para reportes, zonas, rutas y chat de SecureMapp."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


RiskLevel = Literal["green", "yellow", "red"]
RoutePreference = Literal["safest", "balanced", "fastest"]
SeverityLevel = Literal["baja", "media", "alta", "critica"]


class Coordinate(BaseModel):
    lat: float
    lng: float


class IncidentReportCreate(BaseModel):
    incident_type: str = Field(
        ...,
        description="Tipo de incidente: hurto_celular, atraco, cosquilleo, sospechoso, iluminacion_deficiente, acoso, otro",
    )
    location_text: str = Field(..., description="Dirección, intersección o barrio en Bogotá")
    description: str = Field(..., description="Descripción breve de lo ocurrido")
    time_of_day: str = Field(default="reciente", description="Hora aproximada o momento del día")
    severity: SeverityLevel = Field(default="media")
    lat: Optional[float] = None
    lng: Optional[float] = None
    source: str = Field(default="chatbot")


class IncidentReport(BaseModel):
    id: str
    incident_type: str
    location_text: str
    neighborhood: str
    description: str
    time_of_day: str
    severity: SeverityLevel
    zone_risk: RiskLevel
    lat: float
    lng: float
    created_at: datetime
    source: str = "chatbot"
    recommendations: list[str] = Field(default_factory=list)


class RouteRequest(BaseModel):
    origin: str = Field(..., description="Lugar de origen en Bogotá")
    destination: str = Field(..., description="Lugar de destino en Bogotá")
    preference: RoutePreference = Field(default="safest")
    avoid_red_zones: bool = Field(default=True)


class RouteOption(BaseModel):
    mode: RoutePreference
    label: str
    coordinates: list[list[float]]  # [[lat, lng], ...]
    node_names: list[str]
    streets: list[str]
    instructions: list[str]
    distance_km: float
    estimated_walk_min: int
    safety_score: int  # 0 a 100
    green_pct: float
    yellow_pct: float
    red_pct: float
    avoided_red_zones: list[str]
    nearby_reports_count: int


class RouteComparison(BaseModel):
    origin_name: str
    destination_name: str
    recommended: RouteOption
    alternative_direct: Optional[RouteOption] = None
    summary: str


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = Field(default_factory=list)
    session_id: str = Field(default="default")


class ChatResponse(BaseModel):
    reply: str
    engine: Literal["gemini", "local_fallback"]
    created_report: Optional[IncidentReport] = None
    route_result: Optional[RouteComparison] = None
    focused_location: Optional[dict] = None
    suggested_actions: list[str] = Field(default_factory=list)
