# Real-Time Vehicle Analytics Pipeline

End-to-end real-time vehicle analytics system ingesting RTSP video via MediaMTX + FFmpeg, detecting and tracking vehicles, classifying dominant color, queuing line-crossing events asynchronously into PostgreSQL, serving data via FastAPI, and visualizing metrics on a live React dashboard.

## Architecture Flow
1. **Ingestion:** FFmpeg loops traffic video into MediaMTX (`rtsp://<HOST_IP>:8554/traffic`).
2. **Vision & Tracking (`pipeline/vehicle_pipeline.py`):** Detects vehicles, tracks IDs across frames, extracts cropped vehicle color, detects virtual line crossings once per unique vehicle ID, and pushes payloads to an asynchronous DB writer worker.
3. **Persistence (`PostgreSQL`):** Stores events (`id`, `vehicle_id`, `vehicle_type`, `color`, `direction`, `crossed_at`) in `vehicle_analytics`.
4. **Backend API (`backend/main.py`):** FastAPI endpoints (`/health`, `/stats`, `/events`).
5. **Frontend (`react-dashboard/`):** React.js app polling `/stats` and `/events` every 2 seconds.

## Prerequisites
- MediaMTX and FFmpeg
- Python 3.10+ (`ultralytics`, `opencv-python`, `psycopg2-binary`, `fastapi`, `uvicorn`)
- PostgreSQL (`vehicle_analytics` database & `vehicle_events` table)
- Node.js & npm

## How to Run
1. Start MediaMTX and FFmpeg RTSP loop.
2. Run pipeline: `python3 /mnt/e/cv-assignment/pipeline/vehicle_pipeline.py`
3. Start backend: `cd /mnt/e/cv-assignment/backend && uvicorn main:app --host 0.0.0.0 --port 8000`
4. Start React frontend: `cd E:\cv-assignment\react-dashboard && npm run dev`
5. Open `http://localhost:3000` in your browser.
