import os
from datetime import datetime, timedelta
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from passlib.context import CryptContext
import jwt

from database import get_db_connection
from aegis.bogota_data import BOGOTA_NODES, get_zones_geojson
from aegis.models import ChatRequest, ChatResponse, RouteComparison, RouteRequest
from aegis.routing import calculate_safe_route
from aegis.chatbot import handle_chat

load_dotenv()

app = FastAPI(title="SecureMapp API + IA-AEGIS", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = os.getenv("SECRET_KEY", "securemapp_super_secreto_2026")
ALGORITHM = "HS256"

# --- MODELOS DE DATOS (Pydantic) ---
class RegisterRequest(BaseModel):
    fullName: str
    docType: str
    docNumber: str
    birthDate: str
    expDate: str
    username: str
    email: str
    password: str

class LoginRequest(BaseModel):
    email: str
    password: str

class UpdateProfileRequest(BaseModel):
    fullName: str
    username: str
    email: str
    phone: str = ""

class ChangePasswordRequest(BaseModel):
    currentPassword: str
    newPassword: str

class MedicalInfoRequest(BaseModel):
    eps: str = ""
    bloodType: str = ""
    isDonor: bool = False
    allergies: str = ""
    conditions: str = ""
    medications: str = ""

class CreateReportRequest(BaseModel):
    usuario_id: int
    category: str
    description: str = ""
    latitude: float
    longitude: float
    isAnonymous: bool = False

# --- UTILIDAD JWT ---
def create_token(user_id: int, email: str):
    payload = {
        "sub": str(user_id),
        "email": email,
        "exp": datetime.utcnow() + timedelta(days=7)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

# --- RUTAS GENERALES ---
@app.get("/")
def health_check():
    has_gemini = bool(os.getenv("GEMINI_API_KEY", "").strip())
    return {
        "status": "ok",
        "message": "SecureMapp API + IA-AEGIS corriendo al 100%",
        "ai_engine": "gemini" if has_gemini else "local_fallback"
    }

@app.post("/api/register")
def register(user: RegisterRequest):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        hashed_pw = pwd_context.hash(user.password)
        query = """
            INSERT INTO usuarios (full_name, doc_type, doc_number, birth_date, exp_date, username, email, password_hash)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        cursor.execute(query, (
            user.fullName, user.docType, user.docNumber,
            user.birthDate, user.expDate, user.username,
            user.email, hashed_pw
        ))
        conn.commit()
        user_id = cursor.lastrowid
        token = create_token(user_id, user.email)
        return {
            "message": "Usuario registrado con éxito",
            "token": token,
            "user": {"id": user_id, "fullName": user.fullName, "username": user.username, "email": user.email}
        }
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=f"Error al registrar (¿correo, usuario o documento duplicado?): {str(e)}")
    finally:
        cursor.close()
        conn.close()

@app.post("/api/login")
def login(data: LoginRequest):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM usuarios WHERE email = %s", (data.email,))
        user = cursor.fetchone()
        if not user or not pwd_context.verify(data.password, user["password_hash"]):
            raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos")

        token = create_token(user["id"], user["email"])
        return {
            "message": "Inicio de sesión exitoso",
            "token": token,
            "user": {
                "id": user["id"],
                "fullName": user["full_name"],
                "username": user["username"],
                "email": user["email"],
                "phone": user["phone"]
            }
        }
    finally:
        cursor.close()
        conn.close()

@app.put("/api/profile/{user_id}")
def update_profile(user_id: int, data: UpdateProfileRequest):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        query = """
            UPDATE usuarios
            SET full_name = %s, username = %s, email = %s, phone = %s
            WHERE id = %s
        """
        cursor.execute(query, (data.fullName, data.username, data.email, data.phone, user_id))
        conn.commit()
        return {
            "message": "Perfil actualizado con éxito",
            "user": {
                "id": user_id,
                "fullName": data.fullName,
                "username": data.username,
                "email": data.email,
                "phone": data.phone
            }
        }
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=f"Error al actualizar (¿correo o usuario ya en uso?): {str(e)}")
    finally:
        cursor.close()
        conn.close()

@app.put("/api/change-password/{user_id}")
def change_password(user_id: int, data: ChangePasswordRequest):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT password_hash FROM usuarios WHERE id = %s", (user_id,))
        user = cursor.fetchone()
        if not user or not pwd_context.verify(data.currentPassword, user["password_hash"]):
            raise HTTPException(status_code=401, detail="La contraseña actual es incorrecta")

        new_hashed = pwd_context.hash(data.newPassword)
        cursor.execute("UPDATE usuarios SET password_hash = %s WHERE id = %s", (new_hashed, user_id))
        conn.commit()
        return {"message": "Contraseña actualizada correctamente"}
    finally:
        cursor.close()
        conn.close()

@app.delete("/api/users/{user_id}")
def delete_user(user_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM usuarios WHERE id = %s", (user_id,))
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")
        return {"message": "Cuenta eliminada definitivamente"}
    finally:
        cursor.close()
        conn.close()

@app.get("/api/medical/{user_id}")
def get_medical_info(user_id: int):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM ficha_medica WHERE usuario_id = %s", (user_id,))
        record = cursor.fetchone()
        if not record:
            return {
                "eps": "",
                "bloodType": "",
                "isDonor": False,
                "allergies": "",
                "conditions": "",
                "medications": ""
            }
        return {
            "eps": record["eps"] or "",
            "bloodType": record["blood_type"] or "",
            "isDonor": bool(record["is_organ_donor"]),
            "allergies": record["allergies"] or "",
            "conditions": record["conditions"] or "",
            "medications": record["medications"] or ""
        }
    finally:
        cursor.close()
        conn.close()

@app.put("/api/medical/{user_id}")
def save_medical_info(user_id: int, data: MedicalInfoRequest):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id FROM ficha_medica WHERE usuario_id = %s", (user_id,))
        existing = cursor.fetchone()

        if existing:
            query = """
                UPDATE ficha_medica
                SET eps = %s, blood_type = %s, is_organ_donor = %s, allergies = %s, `conditions` = %s, medications = %s
                WHERE usuario_id = %s
            """
            cursor.execute(query, (
                data.eps, data.bloodType, int(data.isDonor),
                data.allergies, data.conditions, data.medications, user_id
            ))
        else:
            query = """
                INSERT INTO ficha_medica (usuario_id, eps, blood_type, is_organ_donor, allergies, `conditions`, medications)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(query, (
                user_id, data.eps, data.bloodType, int(data.isDonor),
                data.allergies, data.conditions, data.medications
            ))

        conn.commit()
        return {"message": "Ficha médica guardada con éxito"}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=f"Error al guardar ficha médica: {str(e)}")
    finally:
        cursor.close()
        conn.close()

@app.post("/api/reports")
def create_report(data: CreateReportRequest):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM reportes WHERE created_at < (NOW() - INTERVAL 1 HOUR)")
        query = """
            INSERT INTO reportes (usuario_id, category, description, latitude, longitude, is_anonymous)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        cursor.execute(query, (
            data.usuario_id,
            data.category,
            data.description,
            data.latitude,
            data.longitude,
            int(data.isAnonymous)
        ))
        conn.commit()
        return {"message": "Reporte publicado con éxito", "report_id": cursor.lastrowid}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=f"Error al publicar reporte: {str(e)}")
    finally:
        cursor.close()
        conn.close()

@app.get("/api/reports")
def get_reports():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("DELETE FROM reportes WHERE created_at < (NOW() - INTERVAL 1 HOUR)")
        conn.commit()

        query = """
            SELECT r.id, r.category, r.description, r.latitude, r.longitude, r.is_anonymous, r.created_at,
                   u.username
            FROM reportes r
            JOIN usuarios u ON r.usuario_id = u.id
            WHERE r.created_at >= (NOW() - INTERVAL 1 HOUR)
            ORDER BY r.created_at DESC
        """
        cursor.execute(query)
        rows = cursor.fetchall()
        reports = []
        for row in rows:
            reports.append({
                "id": row["id"],
                "category": row["category"],
                "description": row["description"],
                "latitude": float(row["latitude"]),
                "longitude": float(row["longitude"]),
                "isAnonymous": bool(row["is_anonymous"]),
                "author": "Anónimo" if row["is_anonymous"] else f"@{row['username']}",
                "createdAt": str(row["created_at"])
            })
        return reports
    finally:
        cursor.close()
        conn.close()

@app.get("/api/safety-points")
def get_safety_points():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id, name, type, latitude, longitude FROM puntos_seguridad")
        rows = cursor.fetchall()
        points = []
        for row in rows:
            points.append({
                "id": row["id"],
                "name": row["name"],
                "type": row["type"],
                "latitude": float(row["latitude"]),
                "longitude": float(row["longitude"])
            })
        return points
    finally:
        cursor.close()
        conn.close()

# --- RUTAS DE IA-AEGIS (ZONAS DE COLOR, RUTAS SEGURAS Y CHATBOT) ---
@app.get("/api/zones")
def get_zones():
    return {
        "zones": get_zones_geojson(),
        "nodes": [
            {
                "id": n["id"],
                "name": n["name"],
                "localidad": n["localidad"],
                "lat": n["lat"],
                "lng": n["lng"],
            }
            for n in BOGOTA_NODES
        ],
    }

@app.post("/api/routes", response_model=RouteComparison)
def post_route(payload: RouteRequest):
    try:
        return calculate_safe_route(
            origin_query=payload.origin,
            destination_query=payload.destination,
            preference=payload.preference,
            avoid_red_zones=payload.avoid_red_zones,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

@app.post("/api/chat", response_model=ChatResponse)
def post_chat(payload: ChatRequest):
    if not payload.message.strip():
        raise HTTPException(status_code=400, detail="El mensaje no puede estar vacío.")
    return handle_chat(payload.message, payload.history)