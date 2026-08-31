# Tài khoản demo GSMS theo role

> **Cập nhật:** 2026-08-29 — tạo trên DB dev `gsms-dev` (docker stack trong
> `docker/`). Đã verify đăng nhập + scope `ir.rule` cho từng tài khoản.
> Bổ sung cùng ngày: tài khoản `phuhuynh_2con` (phụ huynh có 2 con khác
> lớp) để verify child switcher Giai đoạn 10 bằng mắt (xem mục 5).
>
> **Cập nhật:** 2026-08-31 — DB `gsms-dev` chạy lại từ đầu (mới); đã seed
> lại toàn bộ data demo bằng `_seed_demo.py` → `_seed_demo_academic.py` →
> `_seed_demo_accounts.py`. Toàn bộ tài khoản demo gồm cả `admin` dùng mật
> khẩu **`8888`** — xem dữ liệu mới ở mục 1.

## 1. Môi trường

| Thông tin | Giá trị |
|---|---|
| DB | `gsms-dev` (PostgreSQL `odoo/odoo19`, port host `5438`) |
| Odoo Web Client (Admin) | http://localhost:8021/web |
| Portal (Website, sau `/web/login`) | http://localhost:8021/gsms |
| Công ty (giáo xứ/trường) demo | `My Company` (id 1) |
| Năm học demo | `2026 - 2027` (is_current, 2 học kỳ) |
| Dữ liệu demo | 6 lớp (Khai Tâm 1, Rước Lễ 1, Bao Đồng 1, Thêm Sức 1, Vào Đời 1, Khai Tâm 2), 28 học sinh, 6 giáo lý viên, buổi học/điểm danh seed từ `_seed_demo*.py` |

**Mật khẩu:** mọi tài khoản demo (kể cả `admin`) dùng chung mật khẩu
**`8888`**.

## 2. Tài khoản Admin (vào thẳng Odoo Web Client `/web`)

| Login | Mật khẩu | Role | Ghi chú |
|---|---|---|---|
| `admin` | `8888` | Super Admin | Toàn quyền, thấy mọi company |
| `admin_school` | `8888` | School Admin | Quản trị trường (company `My Company`) |
| `cha_xu` | `8888` | Parish Priest (Cha xứ) | |
| `truong_xu_doan` | `8888` | Youth Group Leader (Trưởng xứ đoàn) | |

## 3. Tài khoản Teacher (Portal)

| Login | Mật khẩu | Giáo lý viên | Lớp phụ trách (chủ nhiệm) |
|---|---|---|---|
| `giaovien` | `8888` | Đàm Công Hiến | Thêm Sức 1 (+ Nghĩa sỹ 2) |
| `giaovien_khaitam` | `8888` | Trần Thị Lan | Khai Tâm 1 |
| `giaovien_ruocle` | `8888` | Nguyễn Văn Hùng | Rước Lễ 1 |
| `giaovien_baodong` | `8888` | Lê Thị Hồng | Bao Đồng 1 |
| `giaovien_vaodoi` | `8888` | Phạm Văn Khánh | Vào Đời 1 |

## 4. Tài khoản Student (Portal)

| Login | Mật khẩu | Học sinh | Lớp |
|---|---|---|---|
| `hocsinh_an` | `8888` | Nguyễn Văn An (MSHS 000002) | Khai Tâm 1 |
| `hocsinh_mai` | `8888` | Nguyễn Thị Mai (MSHS 000007) | Rước Lễ 1 |

## 5. Tài khoản Parent (Portal)

| Login | Mật khẩu | Người giám hộ | Con (liên kết qua `guardian_ids`) |
|---|---|---|---|
| `phuhuynh_an` | `8888` | Nguyễn Văn Hòa (father) | Nguyễn Văn An — Khai Tâm 1 |
| `phuhuynh_mai` | `8888` | Nguyễn Thị Hà (mother) | Nguyễn Thị Mai — Rước Lễ 1 |
| `phuhuynh_2con` | `8888` | Trần Văn Bình (father) | Trần Minh Quân — Khai Tâm 1; Trần Ngọc Ánh — Rước Lễ 1 (2 con khác lớp, dùng verify child switcher) |

## 6. Lưu ý truy cập & phân quyền

- **Admin** (Super Admin / School Admin / Cha xứ / Trưởng xứ đoàn): đăng
  nhập qua `/web/login`, vào được Odoo Web Client `/web` (internal user).
- **Portal** (Teacher / Student / Parent): đăng nhập qua `/web/login`
  (session web), tự redirect `/my` và chỉ truy cập các trang Website
  `/gsms*` — **không** vào được backend `/web` (implied
  `base.group_portal`, không phải `base.group_user`).
- Scope `ir.rule` đã verify:
  - Admin: thấy toàn bộ dữ liệu company `My Company` (6 lớp).
  - Teacher: chỉ thấy lớp được phân công (`giaovien_khaitam` chỉ thấy
    Khai Tâm 1...).
  - Student: chỉ thấy lớp/hồ sơ của mình.
  - Parent: chỉ thấy con mình (Nguyễn Văn An / Nguyễn Thị Mai).

## 7. Chạy lại / tạo lại tài khoản

Các script seed gom trong thư mục `data_demo/` (chạy kiểu get-or-create,
**idempotent** — chạy lại nhiều lần không tạo trùng dữ liệu):

- `_seed_demo.py` — năm học/lớp/giáo lý viên/học sinh/ghi danh.
- `_seed_demo_academic.py` — môn học/buổi học/điểm danh/điểm/hạnh kiểm/
  học bạ/bí tích (chạy sau `_seed_demo.py`).
- `_seed_demo_accounts.py` — guardian `res.partner` + tài khoản `res.users`
  theo role (liên kết `teacher.user_id`/`user.student_id`/`guardian_ids`).

Chạy một lệnh duy nhất (tự dừng `gsms-odoo`, seed xong khởi động lại):

```bash
./data_demo/run_demo.sh
```

Điều kiện tiên quyết: DB `gsms-dev` đã cài `gsms_core` + `gsms_portal`
(xem `README.md` mục dev setup).

> **Cảnh báo:** đây là tài khoản demo cho môi trường dev — không dùng cho
> production; trước khi dùng môi trường khác phải đổi mật khẩu.
