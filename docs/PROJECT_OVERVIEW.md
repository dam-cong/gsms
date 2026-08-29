# Galilee – Hệ thống Quản lý Trường Giáo lý (GSMS)

> **Tên đầy đủ:** Galilee – Hệ thống Quản lý Trường Giáo lý
> **Tên tiếng Anh:** Galilee – Catechism School Management System (GSMS)
> **Slogan:** *Galilee – Nơi bắt đầu tìm hiểu và lớn lên trong đức tin.*
> **Nền tảng kỹ thuật:** Odoo 19 Community (2 module `gsms_core` +
> `gsms_portal`) — xem mục 5.

Tài liệu này là **tổng quan duy nhất** của dự án: nghiệp vụ (mục tiêu,
đối tượng, phạm vi chức năng), kiến trúc/công nghệ, và quy trình triển
khai theo giai đoạn. Chi tiết kỹ thuật của **từng giai đoạn** nằm ở file
riêng `docs/giai-doan-*.md` (xem mục 7); chi tiết riêng của **từng
module** nằm ngay trong module đó (`gsms_core/README.md`,
`gsms_portal/README.md`).

---

## 1. Giới thiệu

Galilee là nền tảng quản lý dành riêng cho **các trường Giáo lý trong giáo xứ**:

- Quản lý học sinh, giáo lý viên, lớp học theo **khối trình độ** (Rước lễ lần đầu, Thêm sức, ...).
- Theo dõi **điểm danh theo buổi học hằng tuần** (Chúa Nhật / Thứ Bảy).
- Nhập điểm, hạnh kiểm, nhận xét và **tổng hợp học bạ** cuối năm.
- Thông báo, báo cáo, thống kê cho ban điều hành giáo xứ.

Hệ thống được thiết kế **multi-tenant ngay từ đầu**: một backend phục vụ nhiều giáo xứ/trường, dữ liệu được cô lập theo từng trường, sẵn sàng triển khai theo mô hình SaaS.

---

## 2. Mục tiêu

| # | Mục tiêu |
|---|----------|
| 1 | Số hóa toàn bộ nghiệp vụ trường Giáo lý trên **một backend dùng chung** + **2 frontend** (Admin Portal; Portal Giáo lý viên và Portal thiếu nhi–phụ huynh). |
| 2 | Điểm danh nhanh trên điện thoại: **chạm một lần là lưu**, không reload. |
| 3 | Phân quyền chi tiết: **Permission** (làm gì) + **Scope** (trên dữ liệu nào) — giáo lý viên chỉ thấy lớp được giao. |
| 4 | Ngôn ngữ **English là chính**, kèm bản dịch tiếng Việt. |
| 5 | Hỗ trợ nhập dữ liệu hàng loạt bằng Excel (giáo xứ có thể có 1.000–5.000 học sinh). |
| 6 | Sẵn sàng cho hướng mở rộng SaaS: nhiều trường, nhiều vai trò, các module mới. |

---

## 3. Đối tượng sử dụng

### Admin (Odoo Web Client)
- **Super Admin** – quản trị nền tảng (nhiều trường).
- **School Admin** – quản trị trường: cấu hình, người dùng, dữ liệu.
- **Cha xứ** – giám sát toàn trường, ký duyệt học bạ, thông báo.
- **Trưởng xứ đoàn** – điều hành: quản lý giáo lý viên, học sinh, lớp, duyệt học bạ.

### Giáo lý viên (Odoo Web Client + Portal — Website Odoo)
- **Giáo lý viên** – dùng song song 2 kênh (từ 2026-08-29, xem
  `docs/giai-doan-12-teacher-backend-access.md`): **Odoo Web Client**
  trên máy tính (menu giới hạn theo đúng phạm vi nghiệp vụ — nhập điểm/
  điểm danh hàng loạt, báo cáo lọc/nhóm/export có sẵn của Odoo, sửa một
  số thông tin hồ sơ thiếu nhi/liên hệ phụ huynh trong phạm vi lớp phụ
  trách) và **Portal (Website Odoo)** trên điện thoại (điểm danh
  tap-to-save nhanh, tra cứu học bạ và kết quả học tập các năm, nhận
  thông báo từ Xứ Đoàn).

### Cổng thiếu nhi – phụ huynh (Portal — Website Odoo)
- **Thiếu nhi (Học sinh)** – hồ sơ, điểm, học bạ, lịch sử điểm danh, lịch
  học, nhận thông báo từ Xứ Đoàn.
- **Phụ huynh** – xem thông tin/kết quả học tập của con em; dùng chung
  cổng với thiếu nhi (**đã đưa vào phạm vi triển khai chính**, không còn
  là mở rộng — xác nhận 2026-08-11).

---

## 4. Phạm vi chức năng

| Module | Chức năng chính |
|--------|-----------------|
| **Dashboard** | Tổng học sinh/giáo lý viên/lớp; điểm danh hôm nay; biểu đồ theo khối, học lực, hạnh kiểm; học sinh nghỉ nhiều; top lớp chuyên cần. |
| **Quản lý trường** | Thông tin trường, cấu hình hệ thống, ngôn ngữ mặc định. |
| **Khối & Lớp** | Khối trình độ (nhóm lớp), lớp học, lịch buổi học hằng tuần, giáo lý viên chủ nhiệm. |
| **Giáo lý viên** | Hồ sơ, phân lớp dạy/chủ nhiệm, trạng thái. |
| **Học sinh** | Hồ sơ, mã học sinh (MSHS), nhập lớp theo năm học, import/export Excel. |
| **Môn học** | Môn theo khối, áp dụng cho lớp. |
| **Năm học / Học kỳ** | Năm học 9→6, 2 học kỳ, năm đang áp dụng, chốt & lên lớp cuối năm. |
| **Điểm danh** | Theo buổi học hằng tuần, tap-to-save trên mobile; trạng thái: Có mặt / Vắng / Có phép / Muộn / Về sớm. |
| **Học bạ** | Điểm môn, hạnh kiểm (Tốt/Khá/TB/Yếu), nhận xét giáo lý viên, kết luận Lên lớp / Xét lại / Ở lại; quy trình nhập → duyệt. |
| **Tài khoản** | Học sinh tự đăng ký (SĐT + mật khẩu) rồi join lớp bằng **mã mời = MSHS**; admin cấp tài khoản sẵn; đổi mật khẩu. |
| **Thông báo** | Thông báo theo đối tượng (toàn trường/khối/lớp), push realtime. |
| **Báo cáo** | Xuất Excel/PDF: danh sách, điểm, học bạ, chuyên cần. |
| **Phân quyền** | Quản lý vai trò, quyền, gán vai trò cho người dùng. |

---

## 5. Kiến trúc & công nghệ

### 5.1 Vì sao Odoo 19 Community

Dự án khởi đầu theo hướng 1 backend FastAPI + 2 frontend React tự viết.
Sau khi cân nhắc chi phí xây CRUD/Admin UI/RBAC thủ công, đã phân tích 4
hướng (custom thuần / Odoo + OpenEduCat / Frappe + Education / **Odoo
trần tự code**) theo 3 tiêu chí (chi phí-thời gian, rủi ro kỹ thuật,
vận hành-đào tạo). Kết luận: **Odoo trần + Admin dùng UI Odoo gốc +
Portal vẫn React custom** là hướng hợp lý nhất — tận dụng đúng điểm mạnh
của Odoo (UI CRUD tự sinh cho Admin) mà không phải chống lại schema có
sẵn của app trường học bên thứ 3 (OpenEduCat). Quyết định này đã qua
**Giai đoạn 0 — spike xác thực** để verify bằng số liệu thật trước khi
cam kết (kết quả: [giai-doan-0-spike.md](giai-doan-0-spike.md), **Go —
2026-08-11**).

> **Cập nhật hướng Portal (chốt 2026-08-11, xem
> [giai-doan-2-auth-portal-diem-danh.md](giai-doan-2-auth-portal-diem-danh.md)
> mục 1)**: hướng "Portal vẫn React custom" ở trên đã **đổi hẳn sang
> Website Odoo** (QWeb + website controller, cùng 1 codebase/1 lần
> deploy với Admin) — vì Giáo lý viên/Thiếu nhi/Phụ huynh không đăng
> nhập backend Odoo (`base.group_portal`), Website Odoo đáp ứng đủ nhu
> cầu mobile-first mà không cần duy trì frontend React + REST API riêng.

### 5.2 Sơ đồ kiến trúc

> **Cập nhật (2026-08-29, xem
> [giai-doan-12-teacher-backend-access.md](giai-doan-12-teacher-backend-access.md)):**
> Giáo lý viên không còn thuần "Portal-only" như sơ đồ gốc bên dưới —
> nay dùng song song Admin (Odoo Web Client, máy tính) + Portal (điện
> thoại). Thiếu nhi/Phụ huynh không đổi, vẫn thuần Portal.

```text
                    Admin (Odoo Web Client gốc)
      Super Admin, School Admin, Cha xứ, Trưởng xứ đoàn, Giáo lý viên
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

- **Admin**: dùng thẳng giao diện quản trị Odoo (menu/list/form tự sinh
  từ model) — không code React riêng cho Admin. Từ 2026-08-29, Giáo lý
  viên cũng vào được kênh này (menu giới hạn theo phạm vi nghiệp vụ).
- **Portal**: dựng trên Website Odoo (QWeb + website controller,
  mobile-first, mở rộng desktop cho Giáo lý viên) — cùng 1 codebase/1
  lần deploy với Admin, không còn frontend/API riêng (chốt 2026-08-11,
  xem [giai-doan-2-auth-portal-diem-danh.md](giai-doan-2-auth-portal-diem-danh.md)).
  Giáo lý viên vẫn dùng kênh này trên điện thoại song song với Admin.
- **2 module Odoo** (`gsms_core` — data model + Admin; `gsms_portal` —
  website controller + QWeb cho Portal, `depends: ['gsms_core',
  'website']`): lý do và cấu trúc chi tiết xem
  `gsms_core/README.md`/`gsms_portal/README.md`.

Nguyên tắc kỹ thuật cốt lõi (quy tắc đầy đủ ở `CLAUDE.md` mục 2–3):

- **Multi-tenant qua `res.company`**: mỗi giáo xứ/trường = 1 company,
  Odoo tự thêm `company_id` + `ir.rule` mặc định lọc dữ liệu — không tự
  tạo model `school`/field `school_id` thủ công.
- **RBAC qua `res.groups` + `ir.model.access.csv` + `ir.rule`**: 7 vai
  trò (super_admin, school_admin, cha_xu, truong_xu_doan, teacher,
  student, parent) ánh xạ sang group Odoo. Permission CRUD map thẳng
  sang access right theo model; permission hành động đặc biệt (vd.
  `report_card.approve`) vẫn phải code tay kiểm tra `has_group()`.
- **Buổi học, không phải tiết học**: điểm danh gắn với
  `gsms.session.instance` (buổi thực tế theo ngày), không gắn trực tiếp
  vào `gsms.session` (lịch tuần lặp lại) — quyết định sau khi đánh giá
  `calendar.event`/`calendar.recurrence` không phù hợp (chi tiết
  [giai-doan-0-spike.md](giai-doan-0-spike.md) Phase D).
- **Auth Portal**: session web chuẩn của Odoo 19 (`/web/login`,
  `auth='user'`) — không dùng API key/Bearer/JWT (hướng ban đầu đã đổi,
  verify source + chi tiết ở
  [giai-doan-2-auth-portal-diem-danh.md](giai-doan-2-auth-portal-diem-danh.md)
  mục 1–2).

### 5.3 Công nghệ

| Thành phần | Công nghệ |
|---|---|
| Backend | Odoo 19 Community (Python, PostgreSQL), module `gsms_core` + `gsms_portal` |
| Database | PostgreSQL 17 (container riêng, không chung hạ tầng cũ) |
| Authentication (Portal) | Session web chuẩn Odoo 19 (`/web/login`, `auth='user'`) |
| Realtime | `bus.bus` (Odoo native) — thay Redis + WebSocket tự dựng |
| Frontend Portal | Website Odoo (QWeb template + website controller) |
| UI Portal | Theme riêng (`gsms_portal/static/src/scss/`) trên Bootstrap 5 có sẵn (`web.assets_frontend`) |
| Tương tác không reload (Portal) | `Interaction` (`@web/public/interaction`, pattern JS frontend Odoo 19) |
| i18n | `.po` chuẩn Odoo (Admin + Portal) — English chính + tiếng Việt |
| Lưu trữ file | `ir.attachment` (Odoo native) |
| Triển khai | Docker (`odoo:19` + `postgres:17`), Nginx |

---

## 6. Tổ chức & phân quyền

```
Super Admin ─────────── quản lý nền tảng (mọi trường)
School Admin ────────── quản lý trường: cấu hình, người dùng, dữ liệu
Cha xứ ──────────────── giám sát toàn trường, duyệt học bạ, thông báo
Trưởng xứ đoàn ──────── điều hành toàn trường, duyệt học bạ, quản lý nhân sự
Giáo lý viên ────────── chỉ các lớp được giao dạy/chủ nhiệm
Học sinh (Thiếu nhi) ── chỉ hồ sơ và lớp của mình
Phụ huynh ───────────── chỉ hồ sơ/kết quả học tập của con em mình
```

> **Ghi chú:** theo định hướng hiện tại, **không có Khoa/Bộ môn**. "Khối/trình độ" chỉ là nhóm phân loại lớp phục vụ thống kê, không phải đơn vị tổ chức có trưởng khoa.
>
> **"Xứ Đoàn"** (nguồn gửi thông báo tới Cổng Giáo lý viên/Cổng thiếu
> nhi–phụ huynh) và **"Trường giáo lý"** (`res.company`) là **cùng một
> đơn vị** — chỉ là hai tên gọi nghiệp vụ khác nhau cho cùng một trường/
> giáo xứ, không cần model hay cấp tổ chức riêng (xác nhận 2026-08-11).

Thiết kế permission/group đầy đủ (danh mục ~50 permission slug cũ đã
thất lạc, thiết kế lại từ đầu): xem
[giai-doan-1-core-admin.md](giai-doan-1-core-admin.md) mục RBAC.

---

## 7. Quy trình triển khai

Theo quy trình **plan trước, verify sau** ở `CLAUDE.md` mục 6: mỗi giai
đoạn kỹ thuật có **1 file riêng** trong `docs/` (để dev triển khai độc
lập theo từng giai đoạn), bắt đầu bằng dòng trạng thái
(`Dự thảo`/`Đang triển khai`/`Đã triển khai`), gồm việc cần làm, Odoo
base tận dụng (theo `CLAUDE.md` mục 3.1), model/thành phần mới, và
kiểm thử/DoD.

| Giai đoạn | Nội dung | Giao diện chính | Trạng thái | File chi tiết |
|---|---|---|---|---|
| **G0** | Spike xác thực (Odoo 19 CE dùng được, RBAC/multi-company/auth Portal khả thi) | — | ✅ Đã triển khai — **Go** (2026-08-11) | [giai-doan-0-spike.md](giai-doan-0-spike.md) |
| **G1** | Dữ liệu trường: khối, lớp, môn, năm học, học sinh, giáo lý viên, RBAC, import Excel | Admin | ✅ Đã triển khai | [giai-doan-1-core-admin.md](giai-doan-1-core-admin.md) |
| **G2** | Website Teacher (session web) + điểm danh buổi học | Portal | ✅ Đã triển khai | [giai-doan-2-auth-portal-diem-danh.md](giai-doan-2-auth-portal-diem-danh.md) |
| **G3** | Điểm, hạnh kiểm, học bạ + duyệt | Portal + Admin | ✅ Đã triển khai | [giai-doan-3-diem-hoc-ba.md](giai-doan-3-diem-hoc-ba.md) |
| **G4** | Thông báo + realtime | Cả hai | 🔵 Đang triển khai (chốt phạm vi 2026-08-15) | [giai-doan-4-thong-bao.md](giai-doan-4-thong-bao.md) |
| **G5** | Báo cáo + dashboard nâng cao | Admin + Portal | 🟡 Đợt 1/2 cốt lõi đã triển khai (2026-08-17, 185 tests); riêng dashboard mẫu cho Cha xứ/Trưởng xứ đoàn (mục 5.2 cũ) **chưa dựng**, đã đổi hướng sang Dashboard code thật (mục 13, Dự thảo 2026-08-18) | [giai-doan-5-bao-cao-dashboard.md](giai-doan-5-bao-cao-dashboard.md) |
| **G6** | Portal "Về chúng tôi" + "Bản quyền" + Backend config wizard (multi-lang, `gsms.website.config`) | Portal + Admin (Super Admin wizard) | ✅ Đã triển khai (2026-08-17) | [giai-doan-6-ve-chung-toi-ban-quyen.md](giai-doan-6-ve-chung-toi-ban-quyen.md) |
| **G7** | Góp ý / khiếu nại từ người dùng thật (`gsms.feedback`) | Admin + Portal | 🟡 Đã code, test pass (2026-08-28) — chờ verify mobile bằng mắt | [giai-doan-7-gop-y-phan-anh.md](giai-doan-7-gop-y-phan-anh.md) |
| **G8** | Nhắn tin (Chat) Portal 1:1 + Nhóm, tận dụng Discuss | Portal | 🟡 Đã code, test pass (2026-08-28) — chờ verify mobile bằng mắt | [giai-doan-8-nhan-tin.md](giai-doan-8-nhan-tin.md) |
| **G9** | Bổ sung Kanban (Class/Student/Teacher) + Calendar (Session Instance) cho Admin | Admin | ✅ Đã triển khai (2026-08-28) | [giai-doan-9-kanban-calendar-admin.md](giai-doan-9-kanban-calendar-admin.md) |
| **G10+** | OTP/SMS, kênh học online (Level, trắc nghiệm), QR điểm danh, AI nhận xét, học phí... | Mở rộng | Ngoài phạm vi hiện tại | xem mục 9 |

**Việc với code cũ (FastAPI/React)**: `backend/`, `apps/admin/`,
`apps/portal/`, `packages/` (nếu tồn tại ở nơi khác) **giữ nguyên, không
xóa/sửa** trừ khi được yêu cầu rõ ràng. Nếu về sau quyết định archive,
phải hỏi lại người dùng cụ thể trước (theo `CLAUDE.md` mục 8).

### Rủi ro & mitigation (tổng hợp)

| Rủi ro | Mitigation |
|---|---|
| Permission dạng "action" (`report_card.approve`) không tự động qua `ir.model.access.csv` | Đã ghi rõ ở mục 6 và `CLAUDE.md` mục 3.2 — code tay `has_group()`, không giả định tự động |
| Learning curve Odoo (model/view/security/manifest) cho dev mới | Time-box mỗi giai đoạn; nếu vượt quá nhiều so với ước lượng → báo sớm, không im lặng kéo dài |
| 2 codebase/2 cách deploy (Odoo + React Portal) | **Đã hết rủi ro** (2026-08-11): Portal đổi sang Website Odoo, cùng 1 codebase/1 lần deploy với Admin — xem mục 5.1 |
| Vị trí code Portal React cũ chưa rõ khi bắt đầu Giai đoạn 2' | Đã xác nhận ở Giai đoạn 0: `D:\sourcecode\vinc-academy\gsms` — xem [giai-doan-0-spike.md](giai-doan-0-spike.md) |

---

## 8. Câu hỏi mở đã chốt (toàn dự án)

- **Đổi tên module `gsms_core` → `vinc_core`?** → Đã hỏi lại, **hủy**:
  giữ nguyên `gsms_core`/tiền tố model `gsms.*` (2026-08-11).
- **Tách module Portal riêng?** → Đã chốt: `gsms_portal`
  (`depends: ['gsms_core']`), 1 module chung cho cả 3 vai trò Portal
  (Giáo lý viên/Thiếu nhi/Phụ huynh) — xem `gsms_portal/README.md`.
- Các câu hỏi mở riêng của Giai đoạn 0 (hạ tầng Odoo, vị trí code Portal
  cũ, `role-system-plan.md` cũ, auth Portal): xem
  [giai-doan-0-spike.md](giai-doan-0-spike.md) mục Câu hỏi mở.

---

## 9. Hướng mở rộng (đã lên kế hoạch, chưa triển khai)

- Xác thực SĐT bằng **OTP/SMS** (tích hợp nhà mạng Việt Nam).
- **Kênh học online** cho thiếu nhi (bài học theo Level trình độ, bài
  trắc nghiệm chấm điểm tự động) — xác nhận 2026-08-11: ghi nhận yêu
  cầu, chưa lập kế hoạch chi tiết, chưa xác định kiến trúc/data model.
- **QR điểm danh** tại lớp.
- **AI nhận xét** học sinh tự động.
- Nhận diện khuôn mặt, học phí, thư viện, ký túc xá, xe đưa đón, báo cáo nâng cao.
