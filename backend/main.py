import os
from typing import Optional
import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

WIN_IP = os.popen("ip route show | awk '/default/ {print $3}'").read().strip()

DB_CONFIG = {
    "host": WIN_IP,
    "port": 5432,
    "dbname": "vehicle_analytics",
    "user": "postgres",
    "password": "1234",
}

app = FastAPI(title="Vehicle Analytics API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_conn():
    return psycopg2.connect(**DB_CONFIG)


@app.get("/health")
def health():
    return {"status": "ok", "db_host": WIN_IP}


@app.get("/events")
def get_events(
    limit: int = Query(50, ge=1, le=500),
    vehicle_type: Optional[str] = None,
    direction: Optional[str] = None,
):
    query = """
        SELECT id, vehicle_id, vehicle_type, color, direction, crossed_at
        FROM vehicle_events
        WHERE 1=1
    """
    params = []
    if vehicle_type:
        query += " AND vehicle_type = %s"
        params.append(vehicle_type)
    if direction:
        query += " AND direction = %s"
        params.append(direction)

    query += " ORDER BY id DESC LIMIT %s"
    params.append(limit)

    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, params)
            rows = cur.fetchall()
    return {"count": len(rows), "events": rows}


@app.get("/stats")
def get_stats():
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT COUNT(*) AS total_vehicles FROM vehicle_events;")
            total = cur.fetchone()["total_vehicles"]

            cur.execute(
                """
                SELECT COALESCE(vehicle_type, 'unknown') AS vehicle_type, COUNT(*) AS count
                FROM vehicle_events
                GROUP BY vehicle_type
                ORDER BY count DESC;
                """
            )
            by_type = cur.fetchall()

            cur.execute(
                """
                SELECT COALESCE(color, 'unknown') AS color, COUNT(*) AS count
                FROM vehicle_events
                GROUP BY color
                ORDER BY count DESC;
                """
            )
            by_color = cur.fetchall()

            cur.execute(
                """
                SELECT COALESCE(direction, 'unknown') AS direction, COUNT(*) AS count
                FROM vehicle_events
                GROUP BY direction
                ORDER BY count DESC;
                """
            )
            by_direction = cur.fetchall()

    return {
        "total_vehicles": total,
        "by_type": by_type,
        "by_color": by_color,
        "by_direction": by_direction,
    }
