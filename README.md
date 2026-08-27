# Galilee – Hệ thống Quản lý Trường Giáo lý (GSMS)

> **Tên đầy đủ:** Galilee – Hệ thống Quản lý Trường Giáo lý
> **Tên tiếng Anh:** Galilee – Catechism School Management System (GSMS)
> **Nền tảng kỹ thuật:** Odoo 19 Community
> **Slogan:** *Galilee – Nơi bắt đầu tìm hiểu và lớn lên trong đức tin.*

---

## 1. Giới thiệu

Galilee là nền tảng quản lý dành riêng cho **các trường Giáo lý trong giáo
xứ**: quản lý học sinh/giáo lý viên/lớp theo khối trình độ, điểm danh theo
buổi học hằng tuần, nhập điểm – hạnh kiểm – học bạ, thông báo và báo cáo
cho ban điều hành giáo xứ. Hệ thống multi-tenant ngay từ đầu — một hệ
thống phục vụ nhiều giáo xứ/trường, dữ liệu cô lập theo từng trường.

Mô tả nghiệp vụ đầy đủ (mục tiêu, đối tượng sử dụng, phạm vi chức năng,
kiến trúc, quy trình triển khai theo giai đoạn): xem
[docs/PROJECT_OVERVIEW.md](docs/PROJECT_OVERVIEW.md).

## 2. Trạng thái dự án hiện tại

> **Trạng thái:** Giai đoạn 1' (model nghiệp vụ core + RBAC + Admin),
> Giai đoạn 2' (Website Teacher + điểm danh) và Giai đoạn 3' (điểm,
> hạnh kiểm, học bạ + duyệt) **đã triển khai**. Giai đoạn 4' (thông báo
> + realtime) **đang triển khai** (chốt phạm vi 2026-08-15) — xem
> [docs/giai-doan-4-thong-bao.md](docs/giai-doan-4-thong-bao.md).

Dự án ban đầu được thiết kế theo hướng **1 backend FastAPI + 2 frontend
React**. Sau khi cân nhắc lại chi phí xây CRUD/Admin UI/RBAC thủ công,
hướng kỹ thuật hiện tại đã chuyển sang **xây trực tiếp trên nền Odoo 19
Community**, cụ thể:

- **Admin** dùng thẳng giao diện quản trị Odoo gốc (menu/list/form tự
  sinh từ model) — không code React riêng cho Admin nữa.
- **Portal** (Giáo lý viên, Thiếu nhi, Phụ huynh) dựng trên **Website
  Odoo** (chốt 2026-08-11, thay hẳn hướng Portal React/REST ban đầu):
  website controller + QWeb template riêng trong module `gsms_portal`,
  đăng nhập qua session web chuẩn của Odoo (`/web/login`).
- Nghiệp vụ (yêu cầu chức năng, phân quyền, quy tắc multi-tenant...)
  **giữ nguyên không đổi** — chỉ đổi nền tảng kỹ thuật hiện thực.

Chi tiết phân tích hướng đi, kiến trúc, công nghệ:
[docs/PROJECT_OVERVIEW.md](docs/PROJECT_OVERVIEW.md) mục 5. Kết quả
spike kỹ thuật (Giai đoạn 0):
[docs/giai-doan-0-spike.md](docs/giai-doan-0-spike.md).

## 3. Kiến trúc

```text
                    Admin (Odoo Web Client gốc)
        Super Admin, School Admin, Cha xứ, Trưởng xứ đoàn
                              │
                    Odoo ORM + ir.rule + res.groups
                              ▼
                   ┌───────────────────────────┐
                   │   Odoo 19 Community       │
                   │   gsms_core (model/RBAC)  │
                   │   gsms_portal (Website)   │
                   │   (PostgreSQL riêng)      │
                    └───────────────────────────┘
                              ▲
                              │  /web/login (session web chuẩn) → /my
                              │  website controller (gsms_portal/controllers/)
                    Portal (Website Odoo, mobile-first)
           Giáo lý viên, Thiếu nhi, Phụ huynh
```

Nguyên tắc cốt lõi (chi tiết ở `docs/PROJECT_OVERVIEW.md` mục 5):

- **Multi-tenant qua `res.company`**: mỗi giáo xứ/trường = 1 company gốc
  của Odoo, tận dụng cơ chế lọc dữ liệu (`ir.rule`) có sẵn thay vì tự viết
  `school_id`/`get_current_school()` thủ công.
- **RBAC qua `res.groups` + `ir.model.access.csv` + `ir.rule`**: 7 vai trò
  (super_admin, school_admin, cha_xu, truong_xu_doan, teacher, student,
  parent) ánh xạ sang group Odoo. Permission dạng CRUD map thẳng sang
  access right theo model; permission dạng hành động đặc biệt (vd.
  `report_card.approve`) vẫn phải code tay kiểm tra `has_group()`.
- **Buổi học, không phải tiết học**: điểm danh gắn với
  `gsms.session.instance` (buổi thực tế theo ngày), không gắn trực tiếp
  vào `gsms.session` (lịch tuần lặp lại).

## 4. Cấu trúc thư mục

Thư mục `gsms-erp/` này là **repo chứa** (tên có dấu gạch ngang nên không
thể tự nó là technical name của module Odoo — Odoo import tên thư mục
module như một Python package). Module Odoo thật nằm ở 2 thư mục con
`gsms_core/` và `gsms_portal/` (gạch dưới), theo đúng pattern đã dùng cho
các addon khác trong `addons_custom/` (`edi-pos/edi_base`,
`vinc-odoo/vinc_academy`...). Lý do tách 2 module: `gsms_core` là data
model/Admin (Odoo Web Client dùng session native), còn `gsms_portal` chỉ
chứa website controller + QWeb template riêng cho Portal Teacher — xem
[gsms_portal/README.md](gsms_portal/README.md).

```text
gsms-erp/                      (repo chứa — chưa phải module)
├── README.md                   file này
├── CLAUDE.md                   quy tắc làm việc cho AI agent trong repo
├── docs/
│   ├── PROJECT_OVERVIEW.md     tổng quan: nghiệp vụ + kiến trúc + quy trình
│   └── giai-doan-*.md          kế hoạch/kết quả chi tiết từng giai đoạn (G0→G5')
├── gsms_core/                   module Odoo — data model + Admin
│   ├── README.md                mô tả riêng module này
│   ├── __init__.py
│   ├── __manifest__.py
│   ├── models/
│   ├── security/                (ir.model.access.csv, gsms_groups.xml, ir.rule)
│   ├── views/
│   └── tests/
└── gsms_portal/                 module Odoo — Website UI cho Portal Teacher
    ├── README.md                mô tả riêng module này
    ├── __init__.py
    ├── __manifest__.py          depends: ['gsms_core', 'website']
    ├── controllers/             (website controller: /gsms/...)
    ├── views/                   (QWeb template)
    ├── static/src/{scss,js}/    (theme + tap-to-save)
    └── tests/
```

## 5. Tài liệu liên quan

| Tài liệu | Nội dung |
|---|---|
| [docs/PROJECT_OVERVIEW.md](docs/PROJECT_OVERVIEW.md) | Tổng quan duy nhất: nghiệp vụ, kiến trúc, công nghệ, quy trình triển khai + danh sách giai đoạn |
| `docs/giai-doan-0-spike.md` → `giai-doan-5-bao-cao-dashboard.md` | Kế hoạch/kết quả chi tiết **từng giai đoạn riêng 1 file** — dev triển khai độc lập theo giai đoạn |
| [gsms_core/README.md](gsms_core/README.md), [gsms_portal/README.md](gsms_portal/README.md) | Mô tả riêng từng module (phạm vi, phụ thuộc, cách chạy test) |
| [CLAUDE.md](CLAUDE.md) | Quy tắc làm việc cho Claude Code / AI agent trong repo này |

## 6. Bắt đầu phát triển

Giai đoạn 0 đã xong (Odoo 19 CE dựng qua Docker, RBAC/multi-company/auth
Portal đã verify — xem `docs/giai-doan-0-spike.md`). Bước tiếp theo:
**Giai đoạn 1'** theo checklist chi tiết ở
[docs/giai-doan-1-core-admin.md](docs/giai-doan-1-core-admin.md) — model
nghiệp vụ đầy đủ (`gsms.level/class/subject/...`), RBAC 7 vai trò, import
Excel học sinh.

Dựng lại môi trường Docker (nếu chưa chạy):

```
docker compose -f docker/docker-compose.yml up -d
```

## 7. Quy tắc làm việc

Xem [CLAUDE.md](CLAUDE.md) — ngôn ngữ giao tiếp/tài liệu, quy trình plan
trước khi code, kiểm thử bắt buộc, và quy tắc xin phép trước khi
git/xóa file.
