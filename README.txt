BOT TELEGRAM BÁO LƯU LƯỢNG INTERNET TRÊN UBUNTU
===============================================

Bot gửi: lưu lượng hôm nay, tháng này, tổng cộng (tải xuống / tải lên / tổng).
- Gõ /traffic trong Telegram để xem ngay.
- Tự gửi báo cáo mỗi ngày lúc 23:59 (giờ Việt Nam).
- Dùng vnstat nên số liệu giữ qua reboot. Lưu ý: vnstat chỉ tính từ lúc
  nó bắt đầu ghi, không lấy lại được lưu lượng trước khi cài.

CÀI ĐẶT (3 bước)
----------------
1. Tạo bot: mở Telegram, nhắn @BotFather -> /newbot -> đặt tên ->
   BotFather đưa BOT_TOKEN. Không gửi token này cho ai, kể cả qua chat.
2. Copy gói này lên Ubuntu, giải nén rồi chạy:
       tar -xzf vu-telegram-traffic-bot.tar.gz
       cd vu-telegram-traffic-bot
       sudo bash install.sh
   Script tự cài python3 + vnstat, hỏi BOT_TOKEN (dán vào, Enter),
   rồi chạy bot nền bằng systemd, tự khởi động cùng máy.
3. Mở Telegram nhắn cho bot: /start
   Người đầu tiên nhắn sẽ là chủ bot, người lạ nhắn bot không trả lời.

ĐỔI GIỜ BÁO CÁO / CARD MẠNG
---------------------------
Sửa file /etc/vu-traffic-bot.env:
  DAILY_HOUR=23, DAILY_MINUTE=59   giờ gửi báo cáo hằng ngày
  INTERFACE=auto                    tự lấy card mạng chính,
                                    hoặc ghi thẳng tên card, vd eth0, ens18
Xong chạy: sudo systemctl restart vu-traffic-bot

LỆNH QUẢN LÝ
------------
  sudo systemctl status vu-traffic-bot     xem bot đang chạy không
  sudo journalctl -u vu-traffic-bot -f     xem log
  sudo systemctl restart vu-traffic-bot    khởi động lại bot
  vnstat                                    xem lưu lượng ngay trên terminal
  python3 /opt/vu-traffic-bot/bot.py --dry-run   in báo cáo thử, không gửi Telegram

GỠ BỎ
-----
  sudo systemctl disable --now vu-traffic-bot
  sudo rm /etc/systemd/system/vu-traffic-bot.service /etc/vu-traffic-bot.env
  sudo rm -rf /opt/vu-traffic-bot /var/lib/vu-traffic-bot
  sudo systemctl daemon-reload
