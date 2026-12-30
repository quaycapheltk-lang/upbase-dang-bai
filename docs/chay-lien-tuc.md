# Chạy liên tục trên máy Linux

Ứng dụng chỉ đăng bài khi đang mở. Để chạy cả tháng, cho máy tự mở ứng dụng và mở lại khi nó tắt.

Tạo file `~/.config/systemd/user/upbase-dang-bai.service`, thay đường dẫn bằng thư mục của bạn:

```ini
[Unit]
Description=Upbase Đăng Bài

[Service]
WorkingDirectory=%h/upbase-dang-bai
ExecStart=/usr/bin/env python3 app.py
Restart=always
RestartSec=5

[Install]
WantedBy=default.target
```

Bật lên:

```bash
systemctl --user daemon-reload
systemctl --user enable --now upbase-dang-bai
loginctl enable-linger "$USER"
```

- Dòng cuối cho ứng dụng chạy ngay khi máy bật, kể cả chưa đăng nhập.
- Xem ứng dụng nói gì: `journalctl --user -u upbase-dang-bai -n 50`
- Máy ngủ thì không đăng được. Cắm sạc và tắt chế độ tự ngủ.
- Đổi mật khẩu Facebook hoặc gỡ quyền thì khóa Trang mất hiệu lực, phải lấy khóa mới.
