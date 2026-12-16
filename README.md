# Deteksi TPS Liar Realtime

Aplikasi untuk mendeteksi tempat pembuangan sampah (TPS) liar secara realtime dari kamera CCTV menggunakan YOLOv11, dengan notifikasi ke Telegram.

## Perangkat
Kamera CCTV TP-Link Tapo C500, diakses lewat RTSP.

## Struktur
- `app.py` : aplikasi utama
- `detector.py` : proses deteksi
- `notification.py` : notifikasi Telegram
- `stream_tapo.py` : koneksi ke kamera CCTV
- `templates/`, `static/` : tampilan web

## Model
- `best8.pt` : YOLOv11 (dipakai di aplikasi)
- `best7.pt` : YOLOv8 (pembanding)

## Instalasi
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Konfigurasi (PowerShell)
```powershell
$env:RTSP_URL="rtsp://USERNAME:PASSWORD@IP_KAMERA:554/stream1"
$env:TELEGRAM_TOKEN="TOKEN_BOT"
$env:CHAT_ID="CHAT_ID"
```

## Menjalankan
```bash
python app.py
```
