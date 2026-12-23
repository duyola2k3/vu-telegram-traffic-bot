# Bot Telegram báo lưu lượng Internet trên Ubuntu

Bot gửi lưu lượng **hôm nay, tháng này, tổng cộng** (tải xuống / tải lên / tổng) qua Telegram.
Dùng `vnstat` nên số liệu giữ qua reboot. Chỉ dùng thư viện chuẩn Python, không cần `pip install`.

- Gõ `/traffic` trong Telegram để xem ngay.
- Tự gửi báo cáo mỗi ngày lúc **23:59** giờ Việt Nam.
- Người đầu tiên nhắn `/start` sau khi cài là chủ bot, người lạ nhắn bot không trả lời.

Lưu ý: vnstat chỉ tính từ lúc nó bắt đầu ghi, không lấy lại được lưu lượng trước khi cài.

## Cài đặt

1. Tạo bot: mở Telegram, nhắn [@BotFather](https://t.me/BotFather) → `/newbot` → đặt tên → nhận `BOT_TOKEN`. Không gửi token này cho ai.
2. Trên Ubuntu chạy:

```bash
git clone https://github.com/duyola2k3/vu-telegram-traffic-bot.git
cd vu-telegram-traffic-bot
sudo bash install.sh
```

Script tự cài `python3` + `vnstat`, hỏi `BOT_TOKEN` (dán vào rồi Enter, chữ hiện rõ để kiểm tra, script in lại token và hỏi xác nhận), rồi chạy bot nền bằng systemd, tự khởi động cùng máy.

3. Mở Telegram nhắn cho bot: `/start`

## Đổi giờ báo cáo / card mạng

Sửa `/etc/vu-traffic-bot.env`:

```ini
DAILY_HOUR=23
DAILY_MINUTE=59
INTERFACE=auto
```

`INTERFACE=auto` tự lấy card mạng chính, hoặc ghi thẳng tên card như `eth0`, `ens18`.
Xong chạy: `sudo systemctl restart vu-traffic-bot`

## Quản lý

```bash
sudo systemctl status vu-traffic-bot    # bot đang chạy không
sudo journalctl -u vu-traffic-bot -f    # xem log
sudo systemctl restart vu-traffic-bot   # khởi động lại
vnstat                                  # xem lưu lượng trên terminal
python3 /opt/vu-traffic-bot/bot.py --dry-run   # in báo cáo thử, không gửi Telegram
```

## Gỡ bỏ

```bash
sudo systemctl disable --now vu-traffic-bot
sudo rm /etc/systemd/system/vu-traffic-bot.service /etc/vu-traffic-bot.env
sudo rm -rf /opt/vu-traffic-bot /var/lib/vu-traffic-bot
sudo systemctl daemon-reload
```
