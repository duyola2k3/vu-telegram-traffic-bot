#!/usr/bin/env python3
"""Bot Telegram báo tổng lưu lượng Internet trên Ubuntu.

Dùng vnstat để có số liệu hôm nay / tháng này / tổng cộng (lưu qua reboot).
Nếu vnstat chưa có dữ liệu thì lấy tạm số liệu từ /proc/net/dev (từ lúc khởi động).
Chỉ dùng thư viện chuẩn của Python, không cần pip install.
"""
import json
import os
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHAT_ID_ENV = os.environ.get("CHAT_ID", "").strip()
INTERFACE = os.environ.get("INTERFACE", "auto").strip() or "auto"
DAILY_HOUR = int(os.environ.get("DAILY_HOUR", "23"))
DAILY_MINUTE = int(os.environ.get("DAILY_MINUTE", "59"))
SEND_ON_START = os.environ.get("SEND_ON_START", "true").lower() in ("1", "true", "yes")
STATE_DIR = os.environ.get("STATE_DIR", "/var/lib/vu-traffic-bot")
CHAT_ID_FILE = os.path.join(STATE_DIR, "chat_id.txt")
LAST_DAILY_FILE = os.path.join(STATE_DIR, "last_daily.txt")
# Chỉ dùng khi test: đọc JSON vnstat từ file thay vì chạy lệnh vnstat.
VNSTAT_JSON_FILE = os.environ.get("VNSTAT_JSON_FILE", "").strip()


def fmt(nbytes):
    n = float(nbytes or 0)
    for unit in ("B", "KB", "MB", "GB", "TB", "PB"):
        if n < 1024 or unit == "PB":
            if unit == "B":
                return f"{int(n)} B"
            return f"{n:.2f} {unit}"
        n /= 1024
    return f"{n:.2f} PB"


def default_interface():
    try:
        out = subprocess.run(
            ["ip", "route", "show", "default"],
            capture_output=True, text=True, timeout=5,
        ).stdout.split()
        if "dev" in out:
            return out[out.index("dev") + 1]
    except Exception:
        pass
    return None


def vnstat_data():
    """Trả về dict interface của vnstat, hoặc None nếu chưa có dữ liệu."""
    try:
        if VNSTAT_JSON_FILE:
            with open(VNSTAT_JSON_FILE, encoding="utf-8") as f:
                data = json.load(f)
        else:
            out = subprocess.run(
                ["vnstat", "--json"], capture_output=True, text=True, timeout=10,
            )
            if out.returncode != 0 or not out.stdout.strip():
                return None
            data = json.loads(out.stdout)
    except Exception:
        return None

    interfaces = [i for i in data.get("interfaces", []) if i.get("name") != "lo"]
    if not interfaces:
        return None
    want = INTERFACE if INTERFACE != "auto" else default_interface()
    for iface in interfaces:
        if want and iface.get("name") == want:
            return iface
    return interfaces[0]


def proc_net_dev(iface_name):
    """Số liệu từ lúc khởi động máy, đọc /proc/net/dev."""
    try:
        with open("/proc/net/dev", encoding="utf-8") as f:
            lines = f.readlines()[2:]
    except Exception:
        return None
    best = None
    for line in lines:
        if ":" not in line:
            continue
        name, rest = line.split(":", 1)
        name = name.strip()
        if name == "lo":
            continue
        fields = rest.split()
        rx, tx = int(fields[0]), int(fields[8])
        if iface_name and name == iface_name:
            return name, rx, tx
        if best is None or rx + tx > best[1] + best[2]:
            best = (name, rx, tx)
    return best


def section(title, rx, tx):
    return (
        f"{title}\n"
        f"  ⬇ Tải xuống: {fmt(rx)}\n"
        f"  ⬆ Tải lên:   {fmt(tx)}\n"
        f"  Σ Tổng:      {fmt(rx + tx)}"
    )


def build_report():
    now = datetime.now().strftime("%H:%M %d/%m/%Y")
    iface = vnstat_data()
    lines = [f"📊 Lưu lượng Internet — {now}"]

    if iface:
        traffic = iface.get("traffic", {})
        lines.append(f"Card mạng: {iface.get('name')}")
        lines.append("")
        day = traffic.get("day") or []
        month = traffic.get("month") or []
        total = traffic.get("total") or {}
        if day:
            lines.append(section("📅 Hôm nay:", day[-1].get("rx", 0), day[-1].get("tx", 0)))
            lines.append("")
        if month:
            lines.append(section("🗓 Tháng này:", month[-1].get("rx", 0), month[-1].get("tx", 0)))
            lines.append("")
        lines.append(section("🏁 Tổng cộng (từ khi vnstat bắt đầu ghi):",
                             total.get("rx", 0), total.get("tx", 0)))
        if not day and not month:
            lines.append("")
            lines.append("ℹ️ vnstat mới cài nên chưa có số liệu ngày/tháng, "
                         "số liệu sẽ tích luỹ từ bây giờ.")
    else:
        want = INTERFACE if INTERFACE != "auto" else default_interface()
        got = proc_net_dev(want)
        if not got:
            return "❌ Không đọc được lưu lượng. Kiểm tra vnstat: systemctl status vnstat"
        name, rx, tx = got
        lines.append(f"Card mạng: {name}")
        lines.append("")
        lines.append(section("🏁 Từ lúc khởi động máy:", rx, tx))
        lines.append("")
        lines.append("ℹ️ Chưa có dữ liệu vnstat nên chỉ có số từ lúc khởi động. "
                     "vnstat sẽ ghi số liệu ngày/tháng/tổng từ bây giờ.")

    return "\n".join(lines)


# ---------- Telegram ----------

def api(method, params=None, timeout=35):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    data = urllib.parse.urlencode(params or {}).encode()
    req = urllib.request.Request(url, data=data)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def send(chat_id, text):
    try:
        api("sendMessage", {"chat_id": chat_id, "text": text}, timeout=15)
    except Exception as e:
        print(f"sendMessage lỗi: {e}", file=sys.stderr, flush=True)


def load_chat_id():
    if CHAT_ID_ENV:
        return CHAT_ID_ENV
    try:
        with open(CHAT_ID_FILE, encoding="utf-8") as f:
            return f.read().strip() or None
    except Exception:
        return None


def save_chat_id(chat_id):
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(CHAT_ID_FILE, "w", encoding="utf-8") as f:
        f.write(str(chat_id))


def daily_loop():
    while True:
        try:
            now = datetime.now()
            if now.hour == DAILY_HOUR and now.minute == DAILY_MINUTE:
                today = now.strftime("%Y-%m-%d")
                last = ""
                try:
                    with open(LAST_DAILY_FILE, encoding="utf-8") as f:
                        last = f.read().strip()
                except Exception:
                    pass
                chat_id = load_chat_id()
                if chat_id and last != today:
                    send(chat_id, "🌙 Báo cáo cuối ngày\n\n" + build_report())
                    os.makedirs(STATE_DIR, exist_ok=True)
                    with open(LAST_DAILY_FILE, "w", encoding="utf-8") as f:
                        f.write(today)
        except Exception as e:
            print(f"daily_loop lỗi: {e}", file=sys.stderr, flush=True)
        time.sleep(30)


HELP = (
    "🤖 Bot báo lưu lượng Internet\n\n"
    "/traffic — xem lưu lượng hôm nay, tháng này, tổng cộng\n"
    "/help — hướng dẫn\n\n"
    f"Bot tự gửi báo cáo mỗi ngày lúc {DAILY_HOUR:02d}:{DAILY_MINUTE:02d}."
)


def main():
    if "--dry-run" in sys.argv:
        print(build_report())
        return
    if not BOT_TOKEN:
        print("Thiếu BOT_TOKEN trong /etc/vu-traffic-bot.env", file=sys.stderr)
        sys.exit(2)

    threading.Thread(target=daily_loop, daemon=True).start()

    chat_id = load_chat_id()
    if SEND_ON_START and chat_id:
        send(chat_id, "✅ Bot lưu lượng đã khởi động\n\n" + build_report())

    offset = None
    print("Bot đang chạy, chờ lệnh /traffic ...", flush=True)
    while True:
        try:
            params = {"timeout": 25}
            if offset is not None:
                params["offset"] = offset
            result = api("getUpdates", params, timeout=35)
            for update in result.get("result", []):
                offset = update["update_id"] + 1
                msg = update.get("message") or {}
                text = (msg.get("text") or "").strip()
                from_chat = str((msg.get("chat") or {}).get("id", ""))
                if not from_chat or not text:
                    continue

                owner = load_chat_id()
                if owner is None:
                    # Người đầu tiên nhắn bot sau khi cài sẽ là chủ bot.
                    save_chat_id(from_chat)
                    owner = from_chat
                    send(from_chat, "✅ Đã đăng ký nhận báo cáo lưu lượng.\n\n" + build_report())
                    continue
                if from_chat != str(owner):
                    continue  # không trả lời người lạ

                cmd = text.split()[0].split("@")[0].lower()
                if cmd in ("/traffic", "/luuluong", "/start"):
                    send(from_chat, build_report())
                elif cmd == "/help":
                    send(from_chat, HELP)
        except Exception as e:
            print(f"getUpdates lỗi: {e}", file=sys.stderr, flush=True)
            time.sleep(5)


if __name__ == "__main__":
    main()
