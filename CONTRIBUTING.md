# Hướng dẫn góp code cho người mới

Mỗi người nhận một việc, làm trên nhánh riêng, rồi mở PR (yêu cầu gộp code) để người khác xem trước khi gộp vào `main`.

## 1. Nhận việc

Chọn một phần trong [docs/chia-viec.md](docs/chia-viec.md) rồi báo nhóm để không ai làm trùng.

## 2. Tạo nhánh

Nhánh là bản làm riêng, không ảnh hưởng người khác.

```bash
git switch main
git pull
git switch -c phan-2-sua-loi-nhac
```

Đặt tên nhánh: `phan-<số>-<tên-ngắn-không-dấu>`.

## 3. Làm và thử

```bash
AI_WRITER_PROVIDER=gia_lap python3 app.py
python3 -m unittest discover -s tests
```

- Lệnh đầu mở ứng dụng với AI giả lập (Mac, Linux). Trên Windows PowerShell: `$env:AI_WRITER_PROVIDER="gia_lap"; python app.py`
- Lệnh sau chạy kiểm thử. Dòng cuối phải là `OK`.
- Chạy riêng một file: `python3 -m unittest discover -s tests -p "test_notion.py"`
- Sửa file Python thì tắt ứng dụng rồi mở lại. Sửa file trong `static/` thì chỉ cần tải lại trang.
- Muốn làm lại dữ liệu từ đầu: tắt ứng dụng rồi xoá thư mục `data/` trên máy mình.

Thêm chức năng thì thêm ít nhất một bài kiểm thử. `tests/ho_tro.py` có sẵn cơ sở dữ liệu tạm và máy chủ tạm để dùng lại.

## 4. Gửi PR

```bash
git status
git add <các-file-đã-sửa>
git commit -m "feat: sua loi nhac viet bai"
git push -u origin phan-2-sua-loi-nhac
```

Mở trang repo trên GitHub, bấm **Compare & pull request**. Trong PR ghi ba ý:

1. Đã làm gì, thuộc phần nào.
2. Đã thử thế nào, kết quả kiểm thử ra sao.
3. Phần nào chưa làm hoặc chưa chắc. Sửa giao diện thì kèm ảnh chụp.

Cần ít nhất một người khác xem và đồng ý rồi mới gộp. Được góp ý thì sửa trên đúng nhánh đó, commit và push tiếp, PR tự cập nhật.

## 5. Khi bị xung đột (conflict)

Xung đột là khi hai người sửa cùng một chỗ.

```bash
git switch main
git pull
git switch phan-2-sua-loi-nhac
git merge main
```

Mở file bị báo, giữ phần đúng, xoá các dòng `<<<<<<<`, `=======`, `>>>>>>>`, chạy lại kiểm thử, rồi `git add` và `git commit`. Không chắc thì hỏi người viết đoạn kia, đừng xoá code của bạn mình.

## Quy tắc bắt buộc

- **Không đăng thật.** Giữ `DRY_RUN=true`. Chỉ bật đăng thật khi người phụ trách phần đăng bài đồng ý.
- **Không đưa lên git:** `.env`, token, `data/`, `uploads/`. Lỡ đưa token lên thì báo ngay để thu hồi, xoá commit thôi là chưa đủ.
- **Không push thẳng vào `main`.** Luôn qua PR.
- **Chỉ sửa file trong phạm vi việc của mình.** Cần sửa file dùng chung thì báo nhóm trước, làm thành PR nhỏ riêng.
- **Chỉ dùng thư viện chuẩn của Python.** Cần thêm thư viện thì hỏi trước.
- Kiểm thử không được gọi Meta, Notion hay AI thật.

File dùng chung, cẩn thận khi sửa: `harness/runtime.py`, `harness/config.py`, `db_migrations.py`, `static/js/chung.js`, `static/css/chung.css`.
