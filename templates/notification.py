import cv2
import os
import time
import requests
from datetime import datetime

# Konfigurasi Telegram
TELEGRAM_TOKEN = "8588812937:AAHrg5iQ3IZ2e0biq81BMfY61Nzj6OfnrOQ"  # Token asli dari BotFather
CHAT_ID = "ISI_CHAT_ID_KAMU"  # Ganti dengan chat_id kamu atau grup target

# Folder penyimpanan gambar
SAVE_FOLDER = "static/deteksi"
os.makedirs(SAVE_FOLDER, exist_ok=True)

def send_telegram_photo(photo_path, caption):
    """Kirim foto ke Telegram"""
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto"
    with open(photo_path, "rb") as photo:
        response = requests.post(
            url,
            data={"chat_id": CHAT_ID, "caption": caption},
            files={"photo": photo}
        )
    if response.status_code == 200:
        print("✅ Notifikasi berhasil dikirim ke Telegram.")
    else:
        print(f"❌ Gagal kirim Telegram. Status code: {response.status_code}")

def capture_and_notify(frame, label, score, lat=None, lng=None):
    """Capture frame, simpan, dan kirim ke Telegram"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"deteksi_{timestamp}.jpg"
    filepath = os.path.join(SAVE_FOLDER, filename)

    cv2.imwrite(filepath, frame)

    caption = f"Deteksi: {label} (confidence: {score:.2f})"
    if lat and lng:
        caption += f"\nLokasi: https://www.google.com/maps?q={lat},{lng}"

    send_telegram_photo(filepath, caption)

def cleanup_old_images(max_age_hours=24):
    """Hapus gambar lama lebih dari max_age_hours"""
    now = time.time()
    max_age = max_age_hours * 3600
    for file in os.listdir(SAVE_FOLDER):
        path = os.path.join(SAVE_FOLDER, file)
        if os.path.isfile(path):
            if now - os.path.getmtime(path) > max_age:
                os.remove(path)
                print(f"🗑️ Gambar lama dihapus: {file}")