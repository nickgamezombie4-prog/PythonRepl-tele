# main.py
# Binance Booster/Web3 alert -> Telegram
# Auto runs every 5 minutes and stays alive on Replit using Flask + UptimeRobot

import json
import time
import urllib.request
import urllib.parse
from flask import Flask
from threading import Thread

# ----------------- CONFIG -----------------
BOT_TOKEN = "8384076804:AAFE96LQg3MEyk8xiecFTJvWll_jzQF7CPk"
CHAT_ID = "8461717010"
# ------------------------------------------

KEYWORDS = [
    "booster", "wallet", "reward", "mission", "quest",
    "launchpool", "launchpad", "token reward", "wallet reward", "booster program"
]

CMS_URLS = [
    "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?category=listing",
    "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?category=launchpad",
    "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?category=launchpool",
    "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?category=earn",
]

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible)"}
SENT_FILE = "sent_events.json"
SLEEP_SECONDS = 300  # 5 minutes

# ----------------- KEEP ALIVE (Flask) -----------------
app = Flask('')

@app.route('/')
def home():
    return "✅ Binance Alert Bot is alive!"

def run():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.start()
# ------------------------------------------------------

def send_telegram(text):
    """Send text to your Telegram via bot API (uses urllib only)."""
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {
        "chat_id": CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": False
    }
    encoded = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(url, data=encoded, headers=HEADERS, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = resp.read().decode("utf-8")
            if '"ok":true' in body:
                print("Telegram: sent successfully.")
                return True
            else:
                print("Telegram response:", body[:300])
                return False
    except Exception as e:
        print("Error sending telegram:", e)
        return False

def fetch_json(url):
    """GET JSON from url, return python object or None."""
    try:
        req = urllib.request.Request(url, headers=HEADERS, method="GET")
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read()
            try:
                return json.loads(raw.decode("utf-8"))
            except Exception:
                return None
    except Exception as e:
        print("Fetch error for", url, ":", e)
        return None

def parse_articles_from_cms(resp_json):
    """Return list of dicts {title, link, id} from Binance CMS JSON"""
    out = []
    if not resp_json:
        return out
    data = resp_json.get("data") or {}
    articles = data.get("articles") or []
    for a in articles:
        title = a.get("title") or a.get("name") or ""
        code = a.get("code") or a.get("id") or ""
        link = "https://www.binance.com/en/support/announcement/" + str(code) if code else a.get("url") or ""
        out.append({"title": title.strip(), "link": link.strip(), "id": str(code) or (title.strip()[:200])})
    return out

def is_booster_like(title):
    t = (title or "").lower()
    return any(k in t for k in KEYWORDS)

def load_sent():
    try:
        with open(SENT_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def save_sent(sent_list):
    try:
        with open(SENT_FILE, "w", encoding="utf-8") as f:
            json.dump(sent_list, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print("Save error:", e)

def html_escape(s):
    return s.replace("&", "&amp;").replace("<","&lt;").replace(">","&gt;")

def check_once():
    """Fetch CMS urls, find new booster-like events, send Telegram."""
    sent = load_sent()
    new_found = []
    for url in CMS_URLS:
        resp = fetch_json(url)
        arts = parse_articles_from_cms(resp)
        for a in arts:
            title = a.get("title") or ""
            link = a.get("link") or ""
            uid = (a.get("id") or (title + "|" + link))[:800]
            if not title:
                continue
            if is_booster_like(title) and uid not in sent:
                msg = f"🚀 <b>Binance Event Detected</b>\n<b>{html_escape(title)}</b>\n{link}"
                ok = send_telegram(msg)
                if ok:
                    sent.append(uid)
                    new_found.append(title)
                    time.sleep(1)
    save_sent(sent)
    return new_found

if __name__ == "__main__":
    keep_alive()  # <---- CHẠY FLASK ĐỂ UPTIMEROBOT GIỮ SỐNG
    print("Binance Booster/Web3 alert started. Checking every", SLEEP_SECONDS, "seconds.")
    try:
        found = check_once()
        if found:
            print("Initial found:", found)
        else:
            print("No initial new events.")
        while True:
            time.sleep(SLEEP_SECONDS)
            print("Checking again...")
            found = check_once()
            if found:
                print("New events:", found)
            else:
                print("No new events this check.")
    except KeyboardInterrupt:
        print("Stopped by user.")
    except Exception as e:
        print("Fatal error:", e)