import os
import queue
import threading
import cv2
import numpy as np
import psycopg2
from ultralytics import YOLO

WIN_IP = os.popen("ip route show | awk '/default/ {print $3}'").read().strip()
RTSP_URL = f"rtsp://{WIN_IP}:8554/traffic"

DB_CONFIG = {
    "host": WIN_IP,
    "port": 5432,
    "dbname": "vehicle_analytics",
    "user": "postgres",
    "password": "1234",
}

VEHICLE_CLASSES = {
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck",
}

event_queue: queue.Queue = queue.Queue(maxsize=1000)
stop_event = threading.Event()


def db_writer_worker():
    conn = psycopg2.connect(**DB_CONFIG)
    conn.autocommit = False
    try:
        while not stop_event.is_set() or not event_queue.empty():
            try:
                payload = event_queue.get(timeout=0.5)
            except queue.Empty:
                continue

            try:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO vehicle_events (vehicle_id, vehicle_type, color, direction)
                        VALUES (%s, %s, %s, %s)
                        """,
                        payload,
                    )
                conn.commit()
            except Exception as exc:
                conn.rollback()
                print(f"[DB ERROR] {exc}")
            finally:
                event_queue.task_done()
    finally:
        conn.close()


def get_dominant_color(bgr_crop: np.ndarray) -> str:
    if bgr_crop is None or bgr_crop.size == 0:
        return "unknown"

    h, w, _ = bgr_crop.shape
    y1, y2 = int(h * 0.25), int(h * 0.75)
    x1, x2 = int(w * 0.20), int(w * 0.80)
    roi = bgr_crop[y1:y2, x1:x2] if (y2 > y1 and x2 > x1) else bgr_crop
    if roi.size == 0:
        return "unknown"

    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    mean_h, mean_s, mean_v = cv2.mean(hsv)[:3]

    if mean_v < 55:
        return "black"
    if mean_s < 45 and mean_v > 175:
        return "white"
    if mean_s < 45:
        return "gray"
    if mean_h < 10 or mean_h >= 170:
        return "red"
    if 10 <= mean_h < 25:
        return "orange"
    if 25 <= mean_h < 35:
        return "yellow"
    if 35 <= mean_h < 85:
        return "green"
    if 85 <= mean_h < 130:
        return "blue"
    return "other"


def main():
    model = YOLO("yolov8n.pt")
    writer_thread = threading.Thread(target=db_writer_worker, daemon=True)
    writer_thread.start()

    cap = cv2.VideoCapture(RTSP_URL)
    if not cap.isOpened():
        print(f"Failed to open RTSP stream: {RTSP_URL}")
        stop_event.set()
        writer_thread.join(timeout=5)
        return

    print(f"Connected to stream: {RTSP_URL} (Async DB writer active)")
    prev_centers = {}
    counted_ids = set()
    line_y = None

    try:
        while True:
            ret, frame = cap.read()
            if not ret or frame is None:
                print("Frame read failed, reconnecting...")
                cap.release()
                cap = cv2.VideoCapture(RTSP_URL)
                continue

            frame_h, frame_w, _ = frame.shape
            if line_y is None:
                line_y = int(frame_h * 0.60)

            results = model.track(
                frame,
                persist=True,
                classes=list(VEHICLE_CLASSES.keys()),
                verbose=False,
            )

            if results and results[0].boxes is not None and results[0].boxes.id is not None:
                boxes = results[0].boxes.xyxy.cpu().numpy()
                track_ids = results[0].boxes.id.int().cpu().tolist()
                cls_ids = results[0].boxes.cls.int().cpu().tolist()

                for box, tid, cid in zip(boxes, track_ids, cls_ids):
                    v_type = VEHICLE_CLASSES.get(cid, "vehicle")
                    x1, y1, x2, y2 = map(int, box)
                    x1, y1 = max(0, x1), max(0, y1)
                    x2, y2 = min(frame_w, x2), min(frame_h, y2)

                    cx = (x1 + x2) // 2
                    cy = (y1 + y2) // 2
                    v_id = f"VEH-{tid}"

                    if tid in prev_centers:
                        _, prev_cy = prev_centers[tid]
                        crossed_down = prev_cy < line_y <= cy
                        crossed_up = prev_cy > line_y >= cy

                        if (crossed_down or crossed_up) and v_id not in counted_ids:
                            direction = "down" if crossed_down else "up"
                            crop = frame[y1:y2, x1:x2]
                            color = get_dominant_color(crop)
                            event_queue.put((v_id, v_type, color, direction))
                            counted_ids.add(v_id)
                            print(f"[ASYNC QUEUED] id={v_id} type={v_type} color={color} dir={direction}")

                    prev_centers[tid] = (cx, cy)
    finally:
        stop_event.set()
        event_queue.join()
        writer_thread.join(timeout=5)
        cap.release()


if __name__ == "__main__":
    main()
