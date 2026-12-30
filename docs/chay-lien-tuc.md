# Chạy liên tục trên máy Linux

Ứng dụng chỉ tự đăng khi máy thức và chương trình đang chạy. Chưa có bằng chứng chạy trọn 30 ngày. Người phụ trách máy nên thử bằng `DRY_RUN=true` trước và kiểm tra Trang, giờ hệ thống, mạng và nguồn điện.

Có thể nhờ người biết kỹ thuật thiết lập dịch vụ tự chạy. Tạo tệp `~/.config/systemd/user/upbase-dang-bai.service`, thay đường dẫn tới thư mục ứng dụng thực tế:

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

Chạy `systemctl --user daemon-reload`, sau đó `systemctl --user enable --now upbase-dang-bai`. Nếu cần chạy trước khi đăng nhập, người quản trị có thể bật `loginctl enable-linger "$USER"`. Xem nhật ký với `journalctl --user -u upbase-dang-bai -n 50`.

Cắm nguồn và tắt tự ngủ. Máy tắt hoặc mất điện vẫn không đăng. Khi mở lại, bài lẻ quá giờ có thể đăng bù; bài kế hoạch lỡ sang ngày khác chuyển lỗi và chờ chọn giờ, duyệt lại. Nếu đổi khóa Trang, kiểm tra kết nối và quyền. Thông tin cấu hình và giới hạn xem [đặc tả](dac-ta-he-thong.md).
