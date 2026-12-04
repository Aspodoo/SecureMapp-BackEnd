"""Datos geoespaciales de Bogotá: zonas de riesgo, localidades y red vial."""

from __future__ import annotations

from typing import TypedDict


class ZoneDef(TypedDict):
    id: str
    name: str
    localidad: str
    risk: str  # "green" | "yellow" | "red"
    risk_score: int
    description: str
    tips: list[str]
    polygon: list[list[float]]


class NodeDef(TypedDict):
    id: str
    name: str
    aliases: list[str]
    localidad: str
    lat: float
    lng: float


class EdgeDef(TypedDict):
    source: str
    target: str
    street: str
    lighting: str  # "alta" | "media" | "baja"


BOGOTA_ZONES: list[ZoneDef] = [
    # --- ZONAS VERDES ---
    {
        "id": "z_parque_93",
        "name": "Parque de la 93 y Chico Norte",
        "localidad": "Chapinero",
        "risk": "green",
        "risk_score": 2,
        "description": "Zona comercial y residencial con alta iluminación, cámaras y presencia constante de vigilancia.",
        "tips": ["Prefiere las carreras 11, 13 y 15 con buena iluminación."],
        "polygon": [[4.6825, -74.0545], [4.6825, -74.0435], [4.6710, -74.0435], [4.6710, -74.0545]],
    },
    {
        "id": "z_usaquen",
        "name": "Usaquén Centro Histórico",
        "localidad": "Usaquén",
        "risk": "green",
        "risk_score": 2,
        "description": "Corredor turístico y gastronómico con alto flujo peatonal y buena iluminación.",
        "tips": ["Camina por la Carrera 6A y Calle 119B donde hay mayor flujo."],
        "polygon": [[4.7020, -74.0365], [4.7020, -74.0275], [4.6915, -74.0275], [4.6915, -74.0365]],
    },
    {
        "id": "z_parkway",
        "name": "Parkway y La Soledad",
        "localidad": "Teusaquillo",
        "risk": "green",
        "risk_score": 3,
        "description": "Corredor cultural arbolado con actividad vecinal y buena visibilidad.",
        "tips": ["Evita calles secundarias muy solas después de las 10:00 p. m."],
        "polygon": [[4.6325, -74.0805], [4.6325, -74.0715], [4.6225, -74.0715], [4.6225, -74.0805]],
    },
    {
        "id": "z_salitre",
        "name": "Salitre, Modelia y Parque Simón Bolívar",
        "localidad": "Teusaquillo / Fontibón",
        "risk": "green",
        "risk_score": 2,
        "description": "Avenidas amplias, complejos empresariales y presencia de seguridad en Av. Esperanza y Calle 26.",
        "tips": ["Usa los puentes peatonales iluminados sobre Av. Boyacá y Av. 26."],
        "polygon": [[4.6720, -74.1260], [4.6720, -74.0870], [4.6480, -74.0870], [4.6480, -74.1260]],
    },
    {
        "id": "z_rosales_g",
        "name": "Zona G, Parque Nacional y Corredor Carrera 7",
        "localidad": "Chapinero / Santa Fe",
        "risk": "green",
        "risk_score": 2,
        "description": "Corredor seguro e iluminado entre Parque Nacional y Zona G por la Carrera 7.",
        "tips": ["Excelente alternativa peatonal evitando la Av. Caracas."],
        "polygon": [[4.6640, -74.0628], [4.6640, -74.0470], [4.6230, -74.0470], [4.6230, -74.0628]],
    },
    {
        "id": "z_candelaria_eje",
        "name": "La Candelaria Cultural y Eje Ambiental (Cra 7)",
        "localidad": "La Candelaria / Santa Fe",
        "risk": "green",
        "risk_score": 3,
        "description": "Corredor turístico peatonal vigilado entre la Plaza de Bolívar y Las Nieves por la Carrera 7.",
        "tips": ["Mantente sobre la Carrera 7 sin bajar hacia la Av. Caracas."],
        "polygon": [[4.6230, -74.0764], [4.6230, -74.0665], [4.5960, -74.0665], [4.5960, -74.0764]],
    },

    # --- ZONAS AMARILLAS ---
    {
        "id": "z_chapinero_central",
        "name": "Chapinero Central (Caracas - Cra 13, Cll 45-64)",
        "localidad": "Chapinero",
        "risk": "yellow",
        "risk_score": 6,
        "description": "Alta congestión comercial; riesgo medio de cosquilleo y raponazo.",
        "tips": ["Prefiere desviarte por la Carrera 7 o Carrera 9."],
        "polygon": [[4.6515, -74.0695], [4.6515, -74.0630], [4.6335, -74.0630], [4.6335, -74.0695]],
    },
    {
        "id": "z_fontibon_calle13",
        "name": "Corredor Calle 13 / Fontibón Industrial",
        "localidad": "Fontibón",
        "risk": "yellow",
        "risk_score": 5,
        "description": "Alto tráfico pesado y flujo comercial; precaución moderada en horas nocturnas.",
        "tips": ["Prefiere desplazarte por Av. La Esperanza o Calle 26 hacia el oriente."],
        "polygon": [[4.6780, -74.1560], [4.6780, -74.1320], [4.6640, -74.1320], [4.6640, -74.1560]],
    },
    {
        "id": "z_galerias",
        "name": "Galerías y Calle 53",
        "localidad": "Teusaquillo",
        "risk": "yellow",
        "risk_score": 5,
        "description": "Zona universitaria y comercial activa; precaución moderada en la noche.",
        "tips": ["Camina por vías principales iluminadas como la Calle 53."],
        "polygon": [[4.6465, -74.0790], [4.6465, -74.0696], [4.6360, -74.0696], [4.6360, -74.0790]],
    },

    # --- ZONAS ROJAS ---
    {
        "id": "z_martires_caracas",
        "name": "Santa Fe / Mártires (Caracas Cll 19 - Cll 24)",
        "localidad": "Los Mártires / Santa Fe",
        "risk": "red",
        "risk_score": 9,
        "description": "Zona crítica con alta concentración de reportes de hurto y baja seguridad nocturna.",
        "tips": ["Evita transitar a pie por la Av. Caracas entre Calle 13 y Calle 26."],
        "polygon": [[4.6145, -74.0830], [4.6145, -74.0755], [4.6035, -74.0755], [4.6035, -74.0830]],
    },
    {
        "id": "z_san_victorino_jimenez",
        "name": "Av. Jiménez y San Victorino (Cll 13 - Caracas)",
        "localidad": "Santa Fe / Candelaria",
        "risk": "red",
        "risk_score": 9,
        "description": "Aglomeración intensa durante el día y puntos críticos de atraco al caer la tarde.",
        "tips": ["Usa la Carrera 7 hacia el norte evitando la Calle 13 con Caracas."],
        "polygon": [[4.6034, -74.0835], [4.6034, -74.0765], [4.5965, -74.0765], [4.5965, -74.0835]],
    },
    {
        "id": "z_san_bernardo",
        "name": "San Bernardo y Las Cruces",
        "localidad": "Santa Fe",
        "risk": "red",
        "risk_score": 10,
        "description": "Zona roja de alto riesgo por atracos y poca iluminación.",
        "tips": ["Evita esta zona por completo en rutas peatonales o en bicicleta."],
        "polygon": [[4.5945, -74.0835], [4.5945, -74.0735], [4.5855, -74.0735], [4.5855, -74.0835]],
    },
    {
        "id": "z_caracas_calle_39",
        "name": "Av. Caracas entre Calle 34 y Calle 45",
        "localidad": "Teusaquillo / Chapinero",
        "risk": "red",
        "risk_score": 8,
        "description": "Corredor con reportes frecuentes de hurto en puentes y estaciones de TransMilenio.",
        "tips": ["Desvíate por el Parkway o por la Carrera 7."],
        "polygon": [[4.6334, -74.0715], [4.6334, -74.0650], [4.6215, -74.0650], [4.6215, -74.0715]],
    },
    {
        "id": "z_kennedy_patio_bonito",
        "name": "Sector Patio Bonito / Av. Ciudad de Cali Sur",
        "localidad": "Kennedy",
        "risk": "red",
        "risk_score": 9,
        "description": "Zona con alta incidencia de hurtos y baja iluminación en calles secundarias.",
        "tips": ["Transita únicamente por avenidas principales iluminadas."],
        "polygon": [[4.6420, -74.1670], [4.6420, -74.1510], [4.6280, -74.1510], [4.6280, -74.1670]],
    },
]


BOGOTA_NODES: list[NodeDef] = [
    {"id": "plaza_bolivar", "name": "Plaza de Bolívar / La Candelaria", "aliases": ["plaza de bolivar", "candelaria", "la candelaria", "centro historico", "bolivar"], "localidad": "La Candelaria", "lat": 4.5981, "lng": -74.0760},
    {"id": "san_bernardo", "name": "San Bernardo / Las Cruces", "aliases": ["san bernardo", "las cruces", "cruces"], "localidad": "Santa Fe", "lat": 4.5898, "lng": -74.0785},
    {"id": "jimenez_cra7", "name": "Av. Jiménez con Carrera 7", "aliases": ["jimenez con septima", "eje ambiental", "museo del oro", "las aguas"], "localidad": "La Candelaria", "lat": 4.6015, "lng": -74.0720},
    {"id": "jimenez_caracas", "name": "Av. Jiménez con Caracas (San Victorino)", "aliases": ["san victorino", "jimenez con caracas", "calle 13 con caracas", "jimenez"], "localidad": "Santa Fe", "lat": 4.6012, "lng": -74.0785},
    {"id": "calle19_caracas", "name": "Calle 19 con Av. Caracas", "aliases": ["calle 19 con caracas", "calle 19", "martires", "santa fe", "estacion calle 19"], "localidad": "Los Mártires", "lat": 4.6085, "lng": -74.0772},
    {"id": "calle19_cra7", "name": "Calle 19 con Carrera 7 (Las Nieves)", "aliases": ["las nieves", "calle 19 con septima", "cra 7 calle 19"], "localidad": "Santa Fe", "lat": 4.6068, "lng": -74.0702},
    {"id": "calle26_cra7", "name": "Centro Internacional (Calle 26 con Cra 7)", "aliases": ["centro internacional", "calle 26 con septima", "torre colpatria", "museo nacional"], "localidad": "Santa Fe", "lat": 4.6148, "lng": -74.0685},
    {"id": "calle26_caracas", "name": "Calle 26 con Av. Caracas", "aliases": ["calle 26 con caracas", "calle 26", "el dorado con caracas"], "localidad": "Santa Fe", "lat": 4.6152, "lng": -74.0738},
    {"id": "teusaquillo_parkway", "name": "Parkway (Teusaquillo)", "aliases": ["parkway", "teusaquillo", "la soledad"], "localidad": "Teusaquillo", "lat": 4.6275, "lng": -74.0758},
    {"id": "calle39_caracas", "name": "Av. Caracas con Calle 39", "aliases": ["calle 39", "calle 39 con caracas", "marly sur"], "localidad": "Chapinero", "lat": 4.6278, "lng": -74.0672},
    {"id": "calle39_cra7", "name": "Parque Nacional (Cra 7 con Cll 39)", "aliases": ["parque nacional", "javeriana", "cra 7 calle 39", "carrera 7 con 39"], "localidad": "Chapinero", "lat": 4.6275, "lng": -74.0618},
    {"id": "corferias", "name": "Corferias / Av. Esperanza", "aliases": ["corferias", "esperanza", "embajada", "quinta paredes"], "localidad": "Teusaquillo", "lat": 4.6305, "lng": -74.0905},
    {"id": "galerias_nqs", "name": "Galerías / Estadio El Campín (Cll 53)", "aliases": ["galerias", "campin", "el campin", "calle 53 con 30", "nqs"], "localidad": "Teusaquillo", "lat": 4.6425, "lng": -74.0762},
    {"id": "chapinero_caracas53", "name": "Calle 53 con Av. Caracas (Chapinero)", "aliases": ["chapinero", "calle 53 con caracas", "marly", "lourdes"], "localidad": "Chapinero", "lat": 4.6418, "lng": -74.0652},
    {"id": "chapinero_cra7_53", "name": "Carrera 7 con Calle 53", "aliases": ["septima con 53", "cra 7 calle 53", "chapinero alto"], "localidad": "Chapinero", "lat": 4.6415, "lng": -74.0608},
    {"id": "salitre_simon", "name": "Parque Simón Bolívar / Salitre", "aliases": ["salitre", "simon bolivar", "parque simon bolivar", "gran estacion", "salitre plaza"], "localidad": "Teusaquillo", "lat": 4.6565, "lng": -74.0940},
    {"id": "zona_g_cra7_67", "name": "Zona G (Carrera 7 con Calle 67)", "aliases": ["zona g", "rosales", "calle 67 con septima", "calle 72 con septima"], "localidad": "Chapinero", "lat": 4.6538, "lng": -74.0558},
    {"id": "calle72_caracas", "name": "Calle 72 con Av. Caracas", "aliases": ["calle 72", "avenida chile", "calle 72 con caracas"], "localidad": "Chapinero", "lat": 4.6582, "lng": -74.0628},
    {"id": "zona_t_andino", "name": "Zona T / Centro Comercial Andino", "aliases": ["zona t", "andino", "calle 82", "el retiro", "zona rosa"], "localidad": "Chapinero", "lat": 4.6668, "lng": -74.0535},
    {"id": "parque_93", "name": "Parque de la 93", "aliases": ["parque 93", "parque de la 93", "la 93", "chico"], "localidad": "Chapinero", "lat": 4.6768, "lng": -74.0485},
    {"id": "calle100_cra15", "name": "Calle 100 con Carrera 15", "aliases": ["calle 100", "carrera 15 con 100", "autopista norte calle 100"], "localidad": "Usaquén", "lat": 4.6845, "lng": -74.0498},
    {"id": "usaquen_centro", "name": "Usaquén Centro (Calle 119 con Cra 6)", "aliases": ["usaquen", "hacienda santa barbara", "calle 119", "plaza usaquen", "unicentro"], "localidad": "Usaquén", "lat": 4.6952, "lng": -74.0315},
    {"id": "portal_norte", "name": "Portal Norte / Calle 170", "aliases": ["portal norte", "calle 170", "tobarin", "verbenal", "autonorte 170"], "localidad": "Usaquén / Suba", "lat": 4.7545, "lng": -74.0462},
    {"id": "suba_calle127", "name": "Suba / Av. Boyacá con Calle 127", "aliases": ["niza", "bulevar niza", "calle 127", "av suba 127"], "localidad": "Suba", "lat": 4.7125, "lng": -74.0725},
    {"id": "portal_suba", "name": "Suba Centro / Portal Suba", "aliases": ["suba", "portal suba", "plaza imperial", "suba centro"], "localidad": "Suba", "lat": 4.7462, "lng": -74.0925},
    {"id": "engativa_calle80", "name": "Engativá / Av. Calle 80 (Portal 80)", "aliases": ["engativa", "calle 80", "portal 80", "titan plaza", "quirigua", "minuto de dios"], "localidad": "Engativá", "lat": 4.7025, "lng": -74.1068},
    {"id": "modelia_hayuelos", "name": "Modelia / Hayuelos (Av. Esperanza)", "aliases": ["modelia", "hayuelos", "av esperanza con cali", "capellania"], "localidad": "Fontibón", "lat": 4.6665, "lng": -74.1225},
    {"id": "portal_eldorado", "name": "Portal El Dorado / Av. Calle 26", "aliases": ["portal el dorado", "el dorado", "aeropuerto", "calle 26 con cali", "avenida el dorado"], "localidad": "Fontibón", "lat": 4.6818, "lng": -74.1215},
    {"id": "fontibon_centro", "name": "Fontibón Centro / Zona Franca", "aliases": ["fontibon", "fontibon centro", "parque fontibon", "zona franca", "recodo", "ciudad salitre occidente"], "localidad": "Fontibón", "lat": 4.6738, "lng": -74.1435},
    {"id": "puente_aranda", "name": "Puente Aranda / Calle 13 con Cra 50", "aliases": ["puente aranda", "zona industrial", "calle 13", "san andresito", "estacion distrito grafiti"], "localidad": "Puente Aranda", "lat": 4.6265, "lng": -74.1085},
    {"id": "kennedy_central", "name": "Kennedy / Plaza de las Américas", "aliases": ["kennedy", "primero de mayo", "patio bonito", "plaza de las americas", "mundo aventura", "tintal"], "localidad": "Kennedy", "lat": 4.6345, "lng": -74.1575},
    {"id": "bosa_centro", "name": "Bosa Centro / Portal Sur", "aliases": ["bosa", "bosa centro", "portal sur", "bosa laureles", "pablo vi"], "localidad": "Bosa", "lat": 4.6115, "lng": -74.1855},
    {"id": "restrepo", "name": "Restrepo / Olaya (Antonio Nariño)", "aliases": ["restrepo", "olaya", "antonio narino", "ciudad jardin", "primera de mayo sur"], "localidad": "Antonio Nariño", "lat": 4.5855, "lng": -74.1025},
    {"id": "tunal", "name": "Parque El Tunal / Venecia", "aliases": ["tunal", "el tunal", "venecia", "tunjuelito", "portal tunal", "meissen"], "localidad": "Tunjuelito", "lat": 4.5735, "lng": -74.1315},
    {"id": "veinte_julio", "name": "20 de Julio / San Cristóbal", "aliases": ["20 de julio", "veinte de julio", "san cristobal", "altamira"], "localidad": "San Cristóbal", "lat": 4.5685, "lng": -74.0845},
    {"id": "usme_centro", "name": "Usme / Portal Usme", "aliases": ["usme", "portal usme", "yomasa", "santa librada"], "localidad": "Usme", "lat": 4.5285, "lng": -74.1155},
]


BOGOTA_EDGES: list[EdgeDef] = [
    # Centro / Suroriente
    {"source": "san_bernardo", "target": "plaza_bolivar", "street": "Carrera 8 / Calle 7", "lighting": "baja"},
    {"source": "san_bernardo", "target": "jimenez_caracas", "street": "Av. Caracas Sur", "lighting": "baja"},
    {"source": "san_bernardo", "target": "veinte_julio", "street": "Carrera 10 / Av. 1 de Mayo", "lighting": "media"},
    {"source": "san_bernardo", "target": "restrepo", "street": "Av. Caracas / Calle 11 Sur", "lighting": "media"},
    {"source": "plaza_bolivar", "target": "jimenez_cra7", "street": "Carrera 7 (Peatonal)", "lighting": "alta"},
    {"source": "plaza_bolivar", "target": "jimenez_caracas", "street": "Calle 11 / Av. Jiménez", "lighting": "media"},
    {"source": "jimenez_cra7", "target": "jimenez_caracas", "street": "Av. Jiménez", "lighting": "media"},

    # Eje Av. Caracas
    {"source": "jimenez_caracas", "target": "calle19_caracas", "street": "Av. Caracas (Cll 13-19)", "lighting": "baja"},
    {"source": "calle19_caracas", "target": "calle26_caracas", "street": "Av. Caracas (Cll 19-26)", "lighting": "baja"},
    {"source": "calle26_caracas", "target": "calle39_caracas", "street": "Av. Caracas (Cll 26-39)", "lighting": "baja"},
    {"source": "calle39_caracas", "target": "chapinero_caracas53", "street": "Av. Caracas (Cll 39-53)", "lighting": "media"},
    {"source": "chapinero_caracas53", "target": "calle72_caracas", "street": "Av. Caracas (Cll 53-72)", "lighting": "media"},
    {"source": "calle72_caracas", "target": "zona_t_andino", "street": "Calle 76 / Carrera 14", "lighting": "alta"},

    # Eje Oriental Seguro (Carrera 7 / Zona G / Carrera 11)
    {"source": "jimenez_cra7", "target": "calle19_cra7", "street": "Carrera 7 (Las Nieves)", "lighting": "alta"},
    {"source": "calle19_cra7", "target": "calle26_cra7", "street": "Carrera 7 (Centro Internacional)", "lighting": "alta"},
    {"source": "calle26_cra7", "target": "calle39_cra7", "street": "Carrera 7 (Parque Nacional)", "lighting": "alta"},
    {"source": "calle39_cra7", "target": "chapinero_cra7_53", "street": "Carrera 7 (Cll 39-53)", "lighting": "alta"},
    {"source": "chapinero_cra7_53", "target": "zona_g_cra7_67", "street": "Carrera 7 (Zona G)", "lighting": "alta"},
    {"source": "zona_g_cra7_67", "target": "zona_t_andino", "street": "Carrera 11 / Calle 72-82", "lighting": "alta"},
    {"source": "zona_g_cra7_67", "target": "parque_93", "street": "Carrera 11 (Corredor Seguro)", "lighting": "alta"},
    {"source": "zona_t_andino", "target": "parque_93", "street": "Carrera 11 / Calle 85-93", "lighting": "alta"},

    # Transversales Centro - Teusaquillo - Chapinero
    {"source": "calle19_cra7", "target": "calle19_caracas", "street": "Calle 19", "lighting": "media"},
    {"source": "calle26_cra7", "target": "calle26_caracas", "street": "Calle 26 (Av. El Dorado)", "lighting": "alta"},
    {"source": "calle26_cra7", "target": "teusaquillo_parkway", "street": "Diagonal 34 / Av. 28", "lighting": "alta"},
    {"source": "calle26_caracas", "target": "teusaquillo_parkway", "street": "Calle 34 / Av. 28", "lighting": "media"},
    {"source": "calle39_cra7", "target": "calle39_caracas", "street": "Calle 39", "lighting": "media"},
    {"source": "teusaquillo_parkway", "target": "calle39_cra7", "street": "Calle 39 / Parkway", "lighting": "alta"},
    {"source": "teusaquillo_parkway", "target": "galerias_nqs", "street": "Parkway / Av. 24", "lighting": "alta"},
    {"source": "chapinero_cra7_53", "target": "chapinero_caracas53", "street": "Calle 53", "lighting": "media"},
    {"source": "chapinero_caracas53", "target": "galerias_nqs", "street": "Calle 53 (Galerías)", "lighting": "media"},
    {"source": "zona_g_cra7_67", "target": "calle72_caracas", "street": "Calle 72 (Av. Chile)", "lighting": "alta"},

    # Occidente (Corferias, Salitre, Fontibón, Modelia, Portal El Dorado, Engativá)
    {"source": "calle26_caracas", "target": "corferias", "street": "Av. El Dorado (Cll 26)", "lighting": "alta"},
    {"source": "teusaquillo_parkway", "target": "corferias", "street": "Calle 26 / Av. Esperanza", "lighting": "alta"},
    {"source": "corferias", "target": "salitre_simon", "street": "Av. Carrera 50 / Av. Esperanza", "lighting": "alta"},
    {"source": "galerias_nqs", "target": "salitre_simon", "street": "Calle 53 / Av. 68", "lighting": "alta"},
    {"source": "salitre_simon", "target": "calle72_caracas", "street": "Calle 63 / Av. Chile", "lighting": "alta"},
    {"source": "salitre_simon", "target": "modelia_hayuelos", "street": "Av. La Esperanza / Av. Boyacá", "lighting": "alta"},
    {"source": "modelia_hayuelos", "target": "portal_eldorado", "street": "Av. Ciudad de Cali / Calle 26", "lighting": "alta"},
    {"source": "portal_eldorado", "target": "fontibon_centro", "street": "Av. Centenario / Carrera 100", "lighting": "media"},
    {"source": "modelia_hayuelos", "target": "fontibon_centro", "street": "Av. La Esperanza / Calle 17", "lighting": "alta"},
    {"source": "fontibon_centro", "target": "puente_aranda", "street": "Calle 13 (Av. Centenario)", "lighting": "media"},
    {"source": "puente_aranda", "target": "corferias", "street": "Carrera 50 / Av. Américas", "lighting": "alta"},
    {"source": "puente_aranda", "target": "calle19_caracas", "street": "Calle 13 / Av. Américas", "lighting": "media"},

    # Suroccidente y Sur (Kennedy, Bosa, Restrepo, Tunal, Usme)
    {"source": "puente_aranda", "target": "kennedy_central", "street": "Av. de las Américas / Av. Boyacá", "lighting": "media"},
    {"source": "fontibon_centro", "target": "kennedy_central", "street": "Av. Ciudad de Cali", "lighting": "media"},
    {"source": "kennedy_central", "target": "bosa_centro", "street": "Av. Primera de Mayo / Autopista Sur", "lighting": "media"},
    {"source": "kennedy_central", "target": "tunal", "street": "Av. Boyacá Sur", "lighting": "media"},
    {"source": "bosa_centro", "target": "tunal", "street": "Autopista Sur / Av. Villavicencio", "lighting": "media"},
    {"source": "tunal", "target": "restrepo", "street": "Av. Caracas Sur / Calle 44 Sur", "lighting": "media"},
    {"source": "tunal", "target": "usme_centro", "street": "Av. Boyacá / Av. Caracas Sur", "lighting": "media"},
    {"source": "restrepo", "target": "veinte_julio", "street": "Av. Primera de Mayo", "lighting": "media"},
    {"source": "veinte_julio", "target": "usme_centro", "street": "Carrera 10 / Vía Usme", "lighting": "media"},

    # Noroccidente y Norte (Engativá, Suba, Parque 93, Usaquén, Portal Norte)
    {"source": "modelia_hayuelos", "target": "engativa_calle80", "street": "Av. Ciudad de Cali Norte", "lighting": "alta"},
    {"source": "salitre_simon", "target": "engativa_calle80", "street": "Av. Boyacá / Calle 80", "lighting": "alta"},
    {"source": "engativa_calle80", "target": "suba_calle127", "street": "Av. Boyacá / Av. Suba", "lighting": "alta"},
    {"source": "suba_calle127", "target": "portal_suba", "street": "Av. Suba (Calle 127 - Portal)", "lighting": "alta"},
    {"source": "parque_93", "target": "calle100_cra15", "street": "Carrera 15 / Calle 93-100", "lighting": "alta"},
    {"source": "calle100_cra15", "target": "usaquen_centro", "street": "Carrera 7 / Calle 100-119", "lighting": "alta"},
    {"source": "calle100_cra15", "target": "suba_calle127", "street": "Calle 100 / Av. Suba", "lighting": "alta"},
    {"source": "usaquen_centro", "target": "suba_calle127", "street": "Calle 127", "lighting": "alta"},
    {"source": "usaquen_centro", "target": "portal_norte", "street": "Autopista Norte / Carrera 7", "lighting": "alta"},
    {"source": "suba_calle127", "target": "portal_norte", "street": "Calle 170 / Av. Boyacá", "lighting": "alta"},
]


INCIDENT_RECOMMENDATIONS: dict[str, list[str]] = {
    "hurto_celular": [
        "Evita usar el celular en esquinas o al abordar transporte público.",
        "Reporta el IMEI a tu operador y realiza el denuncio virtual en ¡ADenunciar! de la Policía Nacional.",
    ],
    "atraco": [
        "Busca un lugar seguro e iluminado de inmediato y llama al 123.",
        "No persigas a los agresores; describe ruta de escape a las autoridades.",
    ],
    "cosquilleo": [
        "Lleva mochilas y bolsos hacia adelante en zonas concurridas.",
        "Verifica de inmediato tus pertenencias si notaste contacto sospechoso.",
    ],
    "sospechoso": [
        "Mantén distancia prudente y muévete hacia vías principales con CAI cercano.",
        "Comparte tu ubicación en tiempo real con un contacto de confianza.",
    ],
    "iluminacion_deficiente": [
        "Usa la ruta alterna recomendada por corredores principales iluminados.",
        "Reporta fallas de alumbrado público en Bogotá en la línea 195.",
    ],
    "acoso": [
        "Acércate a un establecimiento abierto, estación vigilada o cuadrante de Policía (123).",
        "En Bogotá también puedes comunicarte con la Línea Púrpura (01 8000 112 137).",
    ],
}


def get_zones_geojson() -> dict:
    """Devuelve las zonas de riesgo de Bogotá en formato GeoJSON FeatureCollection."""
    features = []
    for zone in BOGOTA_ZONES:
        ring = [[pt[1], pt[0]] for pt in zone["polygon"]]
        if ring[0] != ring[-1]:
            ring.append(ring[0])
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "id": zone["id"],
                    "name": zone["name"],
                    "localidad": zone["localidad"],
                    "risk": zone["risk"],
                    "risk_score": zone["risk_score"],
                    "description": zone["description"],
                    "tips": zone["tips"],
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [ring],
                },
            }
        )
    return {"type": "FeatureCollection", "features": features}