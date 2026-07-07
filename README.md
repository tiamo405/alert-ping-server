# Alert Ping Server

Bot Python đơn giản để ping một server theo chu kỳ và gửi kết quả về Telegram.

## Biến môi trường

Tạo file `.env` ở thư mục gốc với nội dung như sau:

```env
IP_SERVER=192.86.86.208
KEY_TELE=your_telegram_bot_token
CHANNEL_CHAT_ID=-1004423005357
PING_INTERVAL_SECONDS=3600
HTTP_URL=http://192.86.86.208
TCP_PORT=80
```

Bot sẽ gửi thông báo vào channel qua `CHANNEL_CHAT_ID`. Nếu bạn chưa set biến này, code sẽ tạm dùng `ID_USER` cũ để tương thích ngược.

Bot sẽ thử theo thứ tự: ICMP, HTTP, rồi TCP. Nếu ICMP fail nhưng HTTP hoặc TCP thành công thì vẫn xem là server còn sống. Nếu cả 3 đều fail thì bot báo là không ping được.

## Chạy bằng Docker Compose

```bash
docker compose up --build -d
```

Xem log:

```bash
docker compose logs -f
```

## Ghi chú

- Bot sẽ gửi tin nhắn sau mỗi lần ping.
- Mặc định chu kỳ là 1 giờ.
- Nếu cần đổi chu kỳ, chỉnh `PING_INTERVAL_SECONDS` trong `.env`.
- Nếu server không mở HTTP, hãy bỏ `HTTP_URL` hoặc chỉnh sang endpoint thật.
- Nếu muốn kiểm tra TCP, đặt `TCP_PORT` đúng cổng dịch vụ cần theo dõi.