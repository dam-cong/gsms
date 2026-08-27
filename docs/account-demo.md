# Tài khoản demo GSMS theo role

> **Cập nhật:** 2026-08-12 — tạo trên DB dev `gsms-dev` (docker stack trong
> `docker/`). Đã verify đăng nhập + scope `ir.rule` cho từng tài khoản.

## 1. Môi trường

| Thông tin | Giá trị |
|---|---|
| DB | `gsms-dev` (PostgreSQL `odoo/odoo19`, port host `5438`) |
| Odoo Web Client (Admin) | http://localhost:8021/web |
| Portal (Website, sau `/web/login`) | http://localhost:8021/gsms |
| Công ty (giáo xứ/trường) demo | `My Company` (id 1) |
| Năm học demo | `2026 - 2027` (is_current, 2 học kỳ) |
| Dữ liệu demo | 6 lớp (Khai Tâm 1, Rước Lễ 1, Bao Đồng 1, Nghĩa sỹ 2, Thêm Sức 1, Vào Đời 1), 26 học sinh, 5 giáo lý viên, buổi học/điểm danh seed tay |

**Mật khẩu mặc định:** các tài khoản demo dùng chung mật khẩu
`demo12345` (riêng `admin` giữ mặc định Odoo là `admin`).

## 2. Tài khoản Admin (vào thẳng Odoo Web Client `/web`)

| Login | Mật khẩu | Role | Ghi chú |
|---|---|---|---|
| `admin` | `admin` | Super Admin | Toàn quyền, thấy mọi company |
| `admin_school` | `demo12345` | School Admin | Quản trị trường (company `My Company`) |
| `cha_xu` | `demo12345` | Parish Priest (Cha xứ) | |
| `truong_xu_doan` | `demo12345` | Youth Group Leader (Trưởng xứ đoàn) | |

## 3. Tài khoản Teacher (Portal)

| Login | Mật khẩu | Giáo lý viên | Lớp phụ trách (chủ nhiệm) |
|---|---|---|---|
| `giaovien` | `demo12345` | Đàm Công Hiến | Thêm Sức 1 (+ Nghĩa sỹ 2) |
| `giaovien_khaitam` | `demo12345` | Trần Thị Lan | Khai Tâm 1 |
| `giaovien_ruocle` | `demo12345` | Nguyễn Văn Hùng | Rước Lễ 1 |
| `giaovien_baodong` | `demo12345` | Lê Thị Hồng | Bao Đồng 1 |
| `giaovien_vaodoi` | `demo12345` | Phạm Văn Khánh | Vào Đời 1 |

## 4. Tài khoản Student (Portal)

| Login | Mật khẩu | Học sinh | Lớp |
|---|---|---|---|
| `hocsinh_an` | `demo12345` | Nguyễn Văn An (MSHS 000002) | Khai Tâm 1 |
| `hocsinh_mai` | `demo12345` | Nguyễn Thị Mai (MSHS 000007) | Rước Lễ 1 |

## 5. Tài khoản Parent (Portal)

| Login | Mật khẩu | Người giám hộ | Con (liên kết qua `guardian_ids`) |
|---|---|---|---|
| `phuhuynh_an` | `demo12345` | Nguyễn Văn Hòa (father) | Nguyễn Văn An — Khai Tâm 1 |
| `phuhuynh_mai` | `demo12345` | Nguyễn Thị Hà (mother) | Nguyễn Thị Mai — Rước Lễ 1 |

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

Script seed idempotent: `_seed_demo_accounts.py` (tạo guardian `res.partner`
type=parent, tạo/set mật khẩu tài khoản theo role, liên kết
`teacher.user_id`/`user.student_id`/`guardian_ids`). Dữ liệu nghiệp vụ
(lớp/học sinh) seed từ `_seed_demo.py` + seed tay.

```bash
docker compose -f docker/docker-compose.yml stop gsms-odoo
docker compose -f docker/docker-compose.yml run --rm gsms-odoo odoo \
  shell -d gsms-dev --db_host=db --db_port=5432 --db_user=odoo --db_password=odoo19 \
  < gsms-erp/_seed_demo_accounts.py
docker rm -f gsms-odoo; docker compose -f docker/docker-compose.yml up -d gsms-odoo
```

> **Cảnh báo:** đây là tài khoản demo cho môi trường dev — không dùng cho
> production; trước khi dùng môi trường khác phải đổi mật khẩu.
