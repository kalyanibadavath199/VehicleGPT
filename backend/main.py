
from contextlib import asynccontextmanager
from pathlib import Path
import sqlite3

import requests
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "vehicle.db"

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
MODEL_NAME = "qwen2.5:1.5b"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS vehicle_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                recorded_at TEXT NOT NULL,
                battery_temp REAL NOT NULL,
                fuel_efficiency REAL NOT NULL,
                battery_level REAL NOT NULL,
                error_code TEXT NOT NULL
            )
        """)

        count = conn.execute(
            "SELECT COUNT(*) FROM vehicle_logs"
        ).fetchone()[0]

        if count == 0:
            sample_data = [
                ("2026-10-20 09:00", 31.0, 18.5, 90.0, "NONE"),
                ("2026-10-21 09:00", 33.0, 17.8, 84.0, "NONE"),
                ("2026-10-22 09:00", 37.0, 16.2, 76.0, "NONE"),
                ("2026-10-23 09:00", 41.0, 14.8, 68.0, "TEMP_WARN"),
                ("2026-10-24 09:00", 43.0, 13.9, 61.0, "TEMP_WARN"),
            ]

            conn.executemany("""
                INSERT INTO vehicle_logs (
                    recorded_at, battery_temp,
                    fuel_efficiency, battery_level, error_code
                )
                VALUES (?, ?, ?, ?, ?)
            """, sample_data)


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="VehicleGPT API",
    description="Local AI vehicle information assistant",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class Question(BaseModel):
    question: str


@app.get("/")
def home():
    return {
        "message": "Welcome to VehicleGPT!",
        "status": "running",
        "ai_model": MODEL_NAME
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/vehicles")
def get_vehicle_logs():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM vehicle_logs
            ORDER BY recorded_at DESC
        """).fetchall()

    return {
        "count": len(rows),
        "data": [dict(row) for row in rows]
    }




@app.post("/ask")
def ask_vehicle(question: Question):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT recorded_at, battery_temp, fuel_efficiency,
                   battery_level, error_code
            FROM vehicle_logs
            ORDER BY recorded_at ASC
        """).fetchall()

    if not rows:
        return {"answer": "No vehicle data is available."}

    vehicle_data = [dict(row) for row in rows]

    first = vehicle_data[0]
    latest = vehicle_data[-1]

    start_efficiency = first["fuel_efficiency"]
    end_efficiency = latest["fuel_efficiency"]

    efficiency_drop = (
        (start_efficiency - end_efficiency) / start_efficiency
    ) * 100

    trend_summary = f"""
Fuel efficiency changed from {start_efficiency} km/L
to {end_efficiency} km/L.
Percentage decrease: {efficiency_drop:.1f}%.
Battery temperature changed from {first["battery_temp"]}°C
to {latest["battery_temp"]}°C.

These are simultaneous trends. The records do not prove
that battery temperature caused the fuel-efficiency decrease.
Do not invent a cause.
"""

    prompt = f"""
You are VehicleGPT, a careful vehicle information assistant.

Use only the supplied vehicle records and calculated summary.
Fuel efficiency is measured in km/L, never miles per gallon.
Report values accurately. Do not invent measurements or faults.
Do not claim one measurement caused another to change.
If the cause is unknown, say the records do not establish it.
These are simulated records, not live vehicle data.
Never recommend disabling vehicle safety systems.

Calculated summary:
{trend_summary}

Vehicle records:
{vehicle_data}

User question:
{question.question}
"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Answer carefully using only the supplied "
                            "vehicle records. Do not invent facts or causes. "
                            "Use km/L for fuel efficiency. Keep answers concise. "
                            "Never infer causation from correlation. For fuel-efficiency "
                            "questions, state that the cause is unknown unless the records "
			    "directly establish it. Report error codes separately from "
			    "fuel-efficiency trends. Never invent facts or recommend "
			    "disabling vehicle safety systems."
                        )
                    },
                    {"role": "user", "content": prompt}
                ],
                "stream": False,
                "keep_alive": "10m",
                "options": {
                    "temperature": 0.2,
                    "num_predict": 120
                }
            },
            timeout=90
        )
        response.raise_for_status()
        result = response.json()


        answer = result.get("message", {}).get(
            "content", "The AI returned no answer."
        )

        return {
            "question": question.question,
            "answer": answer,
            "data_source": "local SQLite database with simulated readings",
            "ai_mode": "local Ollama model",
            "model": MODEL_NAME
        }

    except requests.exceptions.ConnectionError:
        return {
            "answer": (
                "Cannot connect to Ollama. Make sure Ollama is running."
            ),
            "ai_mode": "local AI unavailable"
        }

    except requests.exceptions.Timeout:
        return {
            "answer": "The local AI took too long to respond. Please retry.",
            "ai_mode": "local AI timeout"
        }

    except requests.exceptions.RequestException as exc:
        return {
            "answer": "The local AI request failed.",
            "details": str(exc),
            "ai_mode": "local AI error"
        }
