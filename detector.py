from ultralytics import YOLO
from PIL import Image
import os
import sqlite3
import time

# ================= CONFIG =================
MODEL_PATH = os.getenv("YOLO_MODEL", "best.pt")
CAMERA_LOCATION = os.getenv("CAMERA_LOCATION", "Kamera 1 - Jl. Mawar")
CONF_THRESHOLD = float(os.getenv("YOLO_CONF", 0.25))

# ================= INIT =================
model = YOLO(MODEL_PATH)

# ================= DATABASE =================
def init_db():
    conn = sqlite3.connect("detections.db")
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS detections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    label TEXT,
                    score REAL,
                    location TEXT,
                    timestamp TEXT
                )""")
    conn.commit()
    conn.close()

def save_to_db(label, score, location):
    conn = sqlite3.connect("detections.db")
    c = conn.cursor()
    c.execute("INSERT INTO detections (label, score, location, timestamp) VALUES (?, ?, ?, ?)",
              (label, score, location, time.strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()

# ================= PREDICT FUNCTION =================
def predict(img: Image.Image, conf_threshold=CONF_THRESHOLD, location=CAMERA_LOCATION):
    detections = []
    try:
        results = model(img, conf=conf_threshold)
    except Exception as e:
        print("⚠️ Error YOLO inference:", e)
        return detections

    if not results or not results[0].boxes:
        return detections

    for r in results[0].boxes:
        x1, y1, x2, y2 = r.xyxy[0].tolist()
        label = model.names[int(r.cls[0])]
        score = float(r.conf[0])
        w, h = int(x2 - x1), int(y2 - y1)

        det = {
            "label": label,
            "score": score,
            "bbox": [int(x1), int(y1), w, h],
            "location": location
        }
        detections.append(det)

        # Simpan ke database
        save_to_db(label, score, location)

    return detections

# ================= MAIN TEST =================
if __name__ == "__main__":
    init_db()
    # Contoh uji dengan gambar statis
    try:
        img = Image.open("test.jpg")  # ganti dengan path gambar uji
        hasil = predict(img)
        print("Hasil deteksi:", hasil)
    except FileNotFoundError:
        print("⚠️ Tidak ada file test.jpg untuk uji coba.")