import cv2
from ultralytics import YOLO


# URL RTSP kamera Tapo C500
rtsp_url = os.getenv("RTSP_URL", "rtsp://USERNAME:PASSWORD@IP_KAMERA:554/stream1")

# Load model YOLOv8 (gunakan best.pt kalau sudah dilatih)
model = YOLO("best.pt")  # atau "yolov8n.pt" untuk model default

# Buka stream kamera
cap = cv2.VideoCapture(rtsp_url, cv2.CAP_FFMPEG)

if not cap.isOpened():
    print("❌ Gagal membuka stream RTSP. Cek koneksi atau URL.")
    exit()

print("✅ Stream RTSP berhasil dibuka. Menjalankan deteksi YOLOv8...")

while True:
    ret, frame = cap.read()
    if not ret:
        print("⚠️ Gagal membaca frame dari kamera.")
        break

    # Jalankan deteksi YOLOv8
    results = model(frame)

    # Ambil frame dengan bounding box hasil deteksi
    annotated_frame = results[0].plot()

    # Tampilkan hasil deteksi
    cv2.imshow("Deteksi Realtime Tapo C500", annotated_frame)

    # Tekan 'q' untuk keluar
    if cv2.waitKey(1) & 0xFF == ord('q'):
        print("🛑 Stream dihentikan oleh pengguna.")
        break

# Bersihkan
cap.release()
cv2.destroyAllWindows()
