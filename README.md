# Deteksi TPS Liar Realtime

Aplikasi untuk mendeteksi tempat pembuangan sampah (TPS) liar secara realtime dari kamera CCTV menggunakan model YOLOv11 yang sudah dilatih.

## Struktur
- `app.py` : aplikasi utama
- `detector.py` : proses deteksi
- `stream_tapo.py` : koneksi ke kamera CCTV Tapo
- `templates/`, `static/` : tampilan web
- `best8.pt` : model hasil training

## Cara Menjalankan
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
## Model
- `best7.pt` : YOLOv8 (pembanding)
- `best8.pt` : YOLOv11 (dipakai di aplikasi)

- ## Perangkat
Kamera CCTV TP-Link Tapo (isi tipenya), diakses lewat RTSP.
