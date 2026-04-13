import requests
import time
import json
import re

# =========================
# 🔐 CONFIG
# =========================
TOKEN = "8619039543:AAFM1p0IsOGEgfBo7fPMfGm_PYEIlbia-8M"
GEMINI_KEY = "AIzaSyCYDszikuhYC4wBovE1wUoFKDMoYts8F2c"

TG_URL = f"https://api.telegram.org/bot{TOKEN}/"

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    f"gemini-2.5-flash:generateContent?key={GEMINI_KEY}"
)


# =========================
# 🧠 SAFE FALLBACK AI
# =========================
def fallback_ai(name):
    l = len(name)

    if l <= 3:
        return {"score": 8.5, "value": 1200, "category": "PREMIUM",
                "reason": "Very short brandable name"}
    elif l <= 5:
        return {"score": 6.5, "value": 300, "category": "HIGH",
                "reason": "Short and usable name"}
    elif l <= 8:
        return {"score": 4.5, "value": 80, "category": "MEDIUM",
                "reason": "Average length name"}
    else:
        return {"score": 2.5, "value": 10, "category": "LOW",
                "reason": "Long random structure"}


# =========================
# 🤖 GEMINI ENGINE (STRICT)
# =========================
def gemini_ai(name):
    try:
        prompt = f"""
You are a professional domain & username marketplace valuation AI.

Analyze username: {name}

RULES:
- Be realistic like Namecheap / Dan.com marketplace
- No unrealistic hype values
- Max normal value <= 5000 USD
- Only dictionary-grade words can exceed 5000

Return ONLY valid JSON:

{{
  "score": 0-10 float,
  "value": integer USD,
  "category": "LOW|MEDIUM|HIGH|PREMIUM",
  "reason": "short explanation"
}}
"""

        data = {
            "contents": [
                {"parts": [{"text": prompt}]}
            ]
        }

        res = requests.post(GEMINI_URL, json=data, timeout=6)
        js = res.json()

        text = js["candidates"][0]["content"]["parts"][0]["text"]

        # extract JSON safely
        match = re.search(r"\{.*\}", text, re.S)
        if not match:
            return None

        parsed = json.loads(match.group())

        # HARD SAFETY CAPS (IMPORTANT)
        parsed["score"] = min(max(parsed.get("score", 0), 0), 10)
        parsed["value"] = min(max(parsed.get("value", 0), 1), 5000)

        return parsed

    except:
        return None


# =========================
# 🔁 UNIFIED AI
# =========================
def analyze(name):
    result = gemini_ai(name)
    if result:
        return result
    return fallback_ai(name)


# =========================
# 📡 TELEGRAM
# =========================
last_update = None


def get_updates():
    global last_update

    params = {"timeout": 100}
    if last_update:
        params["offset"] = last_update + 1

    return requests.get(TG_URL + "getUpdates", params=params).json().get("result", [])


def send(chat_id, text):
    requests.post(TG_URL + "sendMessage", data={
        "chat_id": chat_id,
        "text": text
    })


# =========================
# 🚀 BOT LOOP
# =========================
print("🚀 Stable AI Marketplace Bot Running...")

while True:
    try:
        updates = get_updates()

        for u in updates:
            last_update = u["update_id"]

            if "message" not in u:
                continue

            msg = u["message"]
            chat_id = msg["chat"]["id"]
            text = msg.get("text", "")

            if text == "/start":
                send(chat_id, "Send username like @alex or @crypto")

            else:
                name = text.replace("@", "").strip()

                if not name:
                    send(chat_id, "Invalid input")
                    continue

                data = analyze(name)

                reply = f"""👤 @{name}

⭐ Score: {data['score']}/10
💰 Value: ${data['value']}
🏷️ Category: {data['category']}

🤖 AI Reason:
{data['reason']}
"""

                send(chat_id, reply)

        time.sleep(1)

    except Exception as e:
        print("Error:", e)
        time.sleep(2)