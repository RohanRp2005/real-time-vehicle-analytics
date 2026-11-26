# Real-Time Vehicle Analytics Pipeline

End-to-end real-time vehicle analytics system that ingests a live RTSP traffic stream via MediaMTX + FFmpeg, detects and tracks vehicles using YOLOv8, classifies dominant vehicle color, counts virtual line crossings without duplicates, persists events asynchronously to PostgreSQL, serves REST endpoints via FastAPI, and visualizes live telemetry on a React dashboard.

## System Architecture

```text
[Traffic Video / Camera]
        │  (FFmpeg RTSP Loop)
        ▼
[MediaMTX RTSP Broker]  ──►  rtsp://<HOST_IP>:8554/traffic
        │
        ▼
[Vision & Analytics Pipeline]  (pipeline/vehicle_pipeline.py)
  ├─ Vehicle Detection & Multi-Object Tracking (YOLOv8)
  ├─ Dominant Color Classification (HSV ROI Analysis)
  ├─ Virtual Line-Crossing Detection & Deduplication (Unique Track ID)
  └─ Asynchronous Queue Worker (Non-blocking DB Persistence)
        │
        ▼
[PostgreSQL Database]  (vehicle_analytics -> vehicle_events)
        │
        ▼
[FastAPI Backend]  (backend/main.py -> Port 8000)
  ├─ GET /health
  ├─ GET /stats
  └─ GET /events
        │
        ▼
[React.js Live Dashboard]  (react-dashboard/ -> Port 3000)
```

## Repository Structure

```text
real-time-vehicle-analytics/
├── pipeline/
│   └── vehicle_pipeline.py     # RTSP ingestion, YOLOv8 tracking, color classifier, line crossing, async DB writer
├── backend/
│   └── main.py                 # FastAPI REST API (/health, /stats, /events)
├── react-dashboard/            # React.js (Vite) live dashboard polling every 2s
├── dashboard/                  # Lightweight HTML fallback dashboard
├── mediamtx.yml                # MediaMTX RTSP broker config
└── README.md
```

## Prerequisites
- **Python 3.10+** (`ultralytics`, `opencv-python`, `psycopg2-binary`, `fastapi`, `uvicorn`, `numpy`)
- **PostgreSQL 14+**
- **MediaMTX** and **FFmpeg**
- **Node.js 18+ & npm**

## Step-by-Step Setup & Run Guide

### 1. Clone the Repository
```bash
git clone https://github.com/RohanRp2005/real-time-vehicle-analytics.git
cd real-time-vehicle-analytics
```

### 2. Create PostgreSQL Database & Table
```sql
CREATE DATABASE vehicle_analytics;

\c vehicle_analytics

CREATE TABLE IF NOT EXISTS vehicle_events (
    id SERIAL PRIMARY KEY,
    vehicle_id VARCHAR(50) NOT NULL,
    vehicle_type VARCHAR(50) NOT NULL,
    color VARCHAR(30) NOT NULL,
    direction VARCHAR(20) NOT NULL,
    crossed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```
*(Update `DB_CONFIG` in `pipeline/vehicle_pipeline.py` and `backend/main.py` if your PostgreSQL host or password differs.)*

### 3. Install Python Dependencies
```bash
python3 -m venv venv
# Linux / WSL2: source venv/bin/activate
# Windows PowerShell: .\venv\Scripts\Activate.ps1
pip install ultralytics opencv-python psycopg2-binary fastapi uvicorn numpy
```

### 4. Start Services (5 Separate Terminals)

**Terminal 1 — Start MediaMTX RTSP Server:**
```bash
# Windows: .\mediamtx.exe
# Linux/macOS: ./mediamtx
```

**Terminal 2 — Publish RTSP Traffic Stream (FFmpeg):**
```bash
ffmpeg -re -stream_loop -1 -i traffic.mp4 -c copy -f rtsp rtsp://localhost:8554/traffic
```

**Terminal 3 — Run Vision & Async DB Pipeline:**
```bash
python pipeline/vehicle_pipeline.py
```

**Terminal 4 — Start FastAPI Backend (Port 8000):**
```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000
```

**Terminal 5 — Start React Dashboard (Port 3000):**
```bash
cd react-dashboard
npm install
npm run dev
```

### 5. View Live Dashboard
Open **`http://localhost:3000`** in your browser.

## API Endpoints
- `GET http://localhost:8000/health` — API & database connectivity check
- `GET http://localhost:8000/stats` — Total vehicle count and breakdowns by type, color, and direction
- `GET http://localhost:8000/events?limit=20` — Latest vehicle crossing events

## Key Engineering Highlights
- **Duplicate Prevention:** Tracks unique vehicle IDs (`VEH-<id>`) in an in-memory set so each crossing is logged only once.
- **Color Classification:** Extracts the central ROI of each vehicle bounding box and classifies dominant color in HSV space (`black`, `white`, `gray`, `red`, `orange`, `yellow`, `green`, `blue`, `other`).
- **Asynchronous Persistence:** Uses a thread-safe `queue.Queue` with a background worker thread (`db_writer_worker`) so database writes never block real-time inference.
