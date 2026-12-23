#!/usr/bin/env bash
# Cài bot Telegram báo lưu lượng Internet trên Ubuntu.
# Chạy: sudo bash install.sh
set -e

if [ "$(id -u)" -ne 0 ]; then
  echo "Chạy lại bằng: sudo bash install.sh"
  exit 1
fi

DIR="$(cd "$(dirname "$0")" && pwd)"

echo "==> Cài python3 + vnstat ..."
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3 vnstat iproute2

IFACE="$(ip route show default 2>/dev/null | awk '/dev/ {for(i=1;i<=NF;i++) if($i=="dev") print $(i+1)}' | head -n1)"
echo "==> Card mạng chính: ${IFACE:-không rõ}"
if [ -n "$IFACE" ]; then
  vnstat --add -i "$IFACE" 2>/dev/null || true
fi
systemctl enable --now vnstat

echo "==> Cài bot vào /opt/vu-traffic-bot ..."
mkdir -p /opt/vu-traffic-bot /var/lib/vu-traffic-bot
cp "$DIR/bot.py" /opt/vu-traffic-bot/bot.py
chmod +x /opt/vu-traffic-bot/bot.py

if [ -f /etc/vu-traffic-bot.env ]; then
  echo "==> Đã có /etc/vu-traffic-bot.env, giữ nguyên token cũ."
else
  while true; do
    echo ""
    echo "Dán BOT_TOKEN lấy từ @BotFather rồi bấm Enter (chữ hiện rõ để kiểm tra):"
    read -r -p "BOT_TOKEN: " TOKEN
    TOKEN="$(printf '%s' "$TOKEN" | tr -d '[:space:]')"
    if [ -z "$TOKEN" ]; then
      echo "Chưa nhập token, thử lại."
      continue
    fi
    if ! printf '%s' "$TOKEN" | grep -Eq '^[0-9]+:[A-Za-z0-9_-]+$'; then
      echo "Token sai định dạng (đúng phải dạng 123456789:AAE...), dán lại nhé."
      continue
    fi
    echo "Bạn vừa nhập (${#TOKEN} ký tự): $TOKEN"
    read -r -p "Đúng token chưa? Enter = đúng, gõ n rồi Enter = nhập lại: " OK
    case "$OK" in
      n|N) continue ;;
      *) break ;;
    esac
  done
  cat > /etc/vu-traffic-bot.env <<EOF
BOT_TOKEN=$TOKEN
INTERFACE=auto
DAILY_HOUR=23
DAILY_MINUTE=59
SEND_ON_START=true
EOF
  chmod 600 /etc/vu-traffic-bot.env
fi

cat > /etc/systemd/system/vu-traffic-bot.service <<'EOF'
[Unit]
Description=Bot Telegram bao luu luong Internet
After=network-online.target vnstat.service
Wants=network-online.target

[Service]
EnvironmentFile=/etc/vu-traffic-bot.env
Environment=TZ=Asia/Ho_Chi_Minh
Environment=STATE_DIR=/var/lib/vu-traffic-bot
ExecStart=/usr/bin/python3 /opt/vu-traffic-bot/bot.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now vu-traffic-bot
sleep 2
systemctl --no-pager --lines=5 status vu-traffic-bot || true

echo ""
echo "=================================================="
echo "XONG. Mở Telegram, nhắn cho bot của bạn: /start"
echo "Người đầu tiên nhắn sẽ được đăng ký nhận báo cáo."
echo "Sau đó gõ /traffic bất cứ lúc nào để xem lưu lượng."
echo "Bot tự gửi báo cáo mỗi ngày lúc 23:59."
echo "=================================================="
