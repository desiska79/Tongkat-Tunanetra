"""
=====================================================
SMART BLIND CANE — Railway Server
ESP32 HTTP POST  →  gTTS  →  Telegram Voice Note
=====================================================
Deploy ke Railway:
  1. Upload file ini + requirements.txt + Procfile
  2. Set environment variables di Railway dashboard:
     BOT_TOKEN = token bot telegram kamu
     CHAT_ID   = chat id kamu
=====================================================
"""

import os
import io
import asyncio
from flask import Flask, request, jsonify
from gtts import gTTS
from telegram import Bot

app = Flask(__name__)

# =====================================================
# KONFIGURASI — diambil dari environment variable Railway
# =====================================================
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8931629816:AAHyti1mw0bgmZWtHN3vBdve50vK6HM5JvQ")
CHAT_ID   = os.environ.get("CHAT_ID",   "5687430531")

# =====================================================
# PESAN SUARA PER STATUS
# =====================================================
PESAN = {
    "BAHAYA" : "Bahaya! Ada rintangan sangat dekat. Segera berhenti!",
    "WASPADA": "Peringatan. Ada rintangan di depan. Hati-hati.",
}

# =====================================================
# GENERATE AUDIO DENGAN gTTS
# =====================================================
def buat_audio(teks: str) -> io.BytesIO:
    tts = gTTS(text=teks, lang="id", slow=False)
    buf = io.BytesIO()
    tts.write_to_fp(buf)
    buf.name = "warning.ogg"
    buf.seek(0)
    return buf

# =====================================================
# KIRIM VOICE NOTE KE TELEGRAM
# =====================================================
async def kirim_voice(pesan: str):
    bot   = Bot(token=BOT_TOKEN)
    audio = await asyncio.to_thread(buat_audio, pesan)
    await bot.send_voice(chat_id=CHAT_ID, voice=audio)

# =====================================================
# ENDPOINT — dipanggil oleh ESP32
# POST /alert
# Body JSON: {"status": "BAHAYA", "jarak": "25"}
# =====================================================
@app.route("/alert", methods=["POST"])
def alert():
    data   = request.get_json(force=True, silent=True) or {}
    status = data.get("status", "").upper()
    jarak  = data.get("jarak", "?")

    print(f"[ESP32] Status={status}  Jarak={jarak} cm")

    if status not in PESAN:
        return jsonify({"ok": False, "msg": "Status tidak dikenal atau AMAN"}), 200

    pesan = PESAN[status]

    try:
        asyncio.run(kirim_voice(pesan))
        print(f"[Telegram] ✅ Voice note terkirim: {pesan}")
        return jsonify({"ok": True, "msg": "Voice note terkirim"}), 200
    except Exception as e:
        print(f"[Telegram] ❌ Error: {e}")
        return jsonify({"ok": False, "msg": str(e)}), 500

# =====================================================
# HEALTH CHECK — untuk Railway
# =====================================================
@app.route("/", methods=["GET"])
def health():
    return jsonify({"status": "Smart Blind Cane server aktif ✅"}), 200

# =====================================================
# ENTRY POINT
# =====================================================
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
