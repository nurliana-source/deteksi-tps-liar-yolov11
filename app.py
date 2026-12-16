import cv2
import time
import sqlite3
import threading
import queue
import json
import os
import requests
from datetime import datetime
from flask import Flask, render_template, Response, request, jsonify
from flask_socketio import SocketIO
from ultralytics import YOLO
from pywebpush import webpush, WebPushException

# ================= CONFIG =================
RTSP_URL = "rtsp://Nurliana:informatika123@192.168.1.5:554/stream1"

CAMERA_MAPPING = {
    "Kamera 1": {
        "location": "Jl. Enim 2 No. 152, Sungai Bambu, Tanjung Priok, Jakarta Utara",
        "latitude": -6.1121,
        "longitude": 106.8843
    }
}
ACTIVE_CAMERA = "Kamera 1"

confidence_threshold = 0.5
FRAME_SKIP = 30  # deteksi tiap 30 frame (~1 detik)

# Konfigurasi Telegram
TELEGRAM_TOKEN = "8588812937:AAHrg5iQ3IZ2e0biq81BMfY61Nzj6OfnrOQ"  # Token asli dari BotFather
CHAT_ID = "6699687036"  # Chat ID kamu dari getUpdates

# VAPID keys (untuk push browser)
VAPID_PUBLIC_KEY = os.getenv("VAPID_PUBLIC_KEY", "ISI_PUBLIC_KEY")
VAPID_PRIVATE_KEY = os.getenv("VAPID_PRIVATE_KEY", "ISI_PRIVATE_KEY")
VAPID_CLAIMS = {"sub": "mailto:admin@example.com"}

# ================= INIT =================
app = Flask(__name__)
socketio = SocketIO(app)
model = YOLO("best8.pt")
frame_queue = queue.Queue(maxsize=1)
subscriptions = []

# ================= DATABASE =================
def init_db():
    conn = sqlite3.connect("detections.db")
    c = conn.cursor()
    c.execute("DROP TABLE IF EXISTS detections")
    c.execute("""
    CREATE TABLE detections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        label TEXT,
        score REAL,
        location TEXT,
        latitude REAL,
        longitude REAL,
        timestamp TEXT
    )
    """)
    conn.commit()
    conn.close()

def save_to_db(label, score, camera_name):
    conn = sqlite3.connect("detections.db")
    c = conn.cursor()
    location = CAMERA_MAPPING[camera_name]["location"]
    lat = CAMERA_MAPPING[camera_name]["latitude"]
    lon = CAMERA_MAPPING[camera_name]["longitude"]
    c.execute("INSERT INTO detections (label, score, location, latitude, longitude, timestamp) VALUES (?, ?, ?, ?, ?, ?)",
              (label, score, location, lat, lon, time.strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()

# ================= TELEGRAM =================
SAVE_FOLDER = "static/deteksi"
os.makedirs(SAVE_FOLDER, exist_ok=True)

def send_telegram_photo(photo_path, caption):
    """Kirim foto ke Telegram"""
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto"
    try:
        with open(photo_path, "rb") as photo:
            response = requests.post(
                url,
                data={"chat_id": CHAT_ID, "caption": caption},
                files={"photo": photo}
            )
        if response.status_code == 200:
            print("✅ Notifikasi berhasil dikirim ke Telegram.")
            socketio.emit("notif_status", {"status": "success"})
        else:
            print(f"❌ Gagal kirim Telegram. Status code: {response.status_code}")
            socketio.emit("notif_status", {"status": "failed"})
    except Exception as e:
        print(f"❌ Error saat kirim Telegram: {e}")
        socketio.emit("notif_status", {"status": "failed"})

def capture_and_notify(frame, label, score, lat=None, lng=None):
    """Capture frame, simpan, dan kirim ke Telegram"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"deteksi_{timestamp}.jpg"
    filepath = os.path.join(SAVE_FOLDER, filename)

    cv2.imwrite(filepath, frame)

    caption = f"Deteksi: {label} (confidence: {score:.2f})"
    if lat is not None and lng is not None:
        caption += f"\nLokasi: https://www.google.com/maps?q={lat},{lng}"

    send_telegram_photo(filepath, caption)

# ================= CAMERA THREAD =================
def camera_thread():
    while True:
        cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)
        if not cap.isOpened():
            print("⚠️ Tidak bisa buka stream, retry...")
            time.sleep(5)
            continue

        frame_count = 0
        while True:
            ret, frame = cap.read()
            if not ret:
                print("⚠️ Stream putus, reconnect...")
                cap.release()
                break
            frame_count += 1
            if frame_count % FRAME_SKIP == 0 and not frame_queue.full():
                frame_queue.put(frame)

threading.Thread(target=camera_thread, daemon=True).start()

# ================= FLASK ROUTES =================
@app.route("/")
def index():
    return render_template(
        "index.html",
        vapid_public_key=VAPID_PUBLIC_KEY,
        camera_location=CAMERA_MAPPING[ACTIVE_CAMERA]["location"],
        camera_coordinates=f"{CAMERA_MAPPING[ACTIVE_CAMERA]['latitude']},{CAMERA_MAPPING[ACTIVE_CAMERA]['longitude']}"
    )

@app.route("/subscribe", methods=["POST"])
def subscribe():
    subscription = request.get_json()
    if subscription not in subscriptions:
        subscriptions.append(subscription)
    return jsonify({"status": "subscribed"}), 201

@app.route("/history")
def history():
    selected_date = request.args.get("date")
    conn = sqlite3.connect("detections.db")
    c = conn.cursor()
    if selected_date:
        c.execute("SELECT * FROM detections WHERE date(timestamp) = ? ORDER BY id DESC", (selected_date,))
    else:
        c.execute("SELECT * FROM detections ORDER BY id DESC")
    rows = c.fetchall()
    conn.close()
    return render_template("history.html", detections=rows, selected_date=selected_date)

# ================= PUSH NOTIFICATION =================
def send_push_notification(title, body):
    for sub in subscriptions:
        try:
            webpush(
                subscription_info=sub,
                data=json.dumps({"title": title, "body": body}),
                vapid_private_key=VAPID_PRIVATE_KEY,
                vapid_claims=VAPID_CLAIMS
            )
        except WebPushException as ex:
            print("⚠️ Push notification gagal:", repr(ex))

# ================= FRAME GENERATOR =================
def gen_frames():
    while True:
        frame = frame_queue.get()
        results = model(frame, verbose=False, imgsz=960)

        detected = []
        if results[0].boxes:
            for cls, conf in zip(results[0].boxes.cls, results[0].boxes.conf):
                if conf >= confidence_threshold:
                    label = model.names[int(cls)]
                    lat = CAMERA_MAPPING[ACTIVE_CAMERA]["latitude"]
                    lon = CAMERA_MAPPING[ACTIVE_CAMERA]["longitude"]
                    detected.append({
                        "label": label,
                        "score": float(conf),
                        "location": CAMERA_MAPPING[ACTIVE_CAMERA]["location"],
                        "latitude": lat,
                        "longitude": lon
                    })
                    save_to_db(label, float(conf), ACTIVE_CAMERA)
                    print(f"✅ {label} terdeteksi di {CAMERA_MAPPING[ACTIVE_CAMERA]['location']} "
                          f"(confidence {conf:.2f})")

                    # Capture + kirim Telegram
                    capture_and_notify(frame, label, float(conf), lat, lon)

        if detected:
            socketio.emit("new_detection", detected)
            send_push_notification(
                "Deteksi TPS Liar",
                f"{detected[0]['label']} terdeteksi di {CAMERA_MAPPING[ACTIVE_CAMERA]['location']} "
                f"(confidence {detected[0]['score']:.2f}, waktu {time.strftime('%H:%M:%S')})"
            )

        annotated = results[0].plot()
        _, buffer = cv2.imencode(".jpg", annotated)
        yield (b"--frame\r\n"
               b"Content-Type: image/jpeg\r\n\r\n" + buffer.tobytes() + b"\r\n")

@app.route("/video_feed")
def video_feed():
    return Response(gen_frames(),
                    mimetype="multipart/x-mixed-replace; boundary=frame")

# ================= MAIN =================
if __name__ == "__main__":
    init_db()
    print("🚀 Server deteksi YOLOv8 berjalan di http://0.0.0.0:5000")
    socketio.run(app, host="0.0.0.0", port=5000, debug=True)