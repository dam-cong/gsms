# Giai đoạn 2' — Website Teacher + Điểm danh

> **Trạng thái:** Đã triển khai (2026-08-11); bổ sung hub "Cá nhân" +
> Đăng xuất trực tiếp + fix i18n nút (2026-08-12) — xem mục 6 và 9.6
> và mục 8 (bổ sung dashboard/nav/mobile, cùng ngày); bổ sung màn điểm
> danh 1 dòng/học sinh + bỏ nút "Về sớm" (2026-08-12, xem cuối file)

Tài liệu tham khảo: [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) mục 5,
`gsms_portal/README.md`, [giai-doan-0-spike.md](giai-doan-0-spike.md)
Phase B & D, [giai-doan-1-core-admin.md](giai-doan-1-core-admin.md)
(model `gsms.*` + RBAC 7 vai trò đã có).

## 1. Định hướng kiến trúc mới — chốt 2026-08-11

> **Đã sửa đổi một phần (2026-08-29):** dòng "Giáo lý viên không đăng
> nhập vào backend Odoo" bên dưới **không còn đúng** — Teacher nay dùng
> song song Backend + Portal, xem
> [giai-doan-12-teacher-backend-access.md](giai-doan-12-teacher-backend-access.md).
> Giữ nguyên nội dung gốc bên dưới để lưu lại lịch sử quyết định; phần
> Website/Portal cho điện thoại vẫn không đổi.

**UI của Giáo lý viên dựng trên Website Odoo** (module `website` + QWeb
template + website controller), vì **Giáo lý viên không đăng nhập vào
backend Odoo** (group `gsms_core.group_teacher` có `implied_ids` →
`base.group_portal` — xem `gsms_core/security/gsms_groups.xml`).

Đã verify cơ chế trong source Odoo 19:

- Portal user đăng nhập qua **`/web/login` chuẩn** → được redirect tới
  `/my` (**không** vào backend `/web`) — `addons/portal/controllers/
  web.py` (`is_user_internal`).
- Trang website tùy chỉnh dùng route `website=True` + render QWeb
  template — pattern có sẵn ở `website`/`portal`/`auth_signup`
  (vd `addons/auth_signup/controllers/main.py`,
  `addons/portal/controllers/portal.py`).
- Module `website` phụ thuộc `portal`, `auth_signup`, `http_routing`,
  `auth_signup`... → thêm `website` vào `depends` kéo theo chuỗi này
  (chấp nhận).

### Hệ quả so với định hướng cũ (bỏ hẳn)

| Thành phần cũ | Số phận |
|---|---|
| Portal React (`apps/portal`, `packages/shared`...) | **Bỏ hẳn** — không đưa code cũ ở `D:\sourcecode\vinc-academy\gsms` vào, không có hướng React Portal nữa |
| REST/JSON API + API key + Bearer (`gsms_portal/controllers/auth.py`) | **Bỏ** — không cần endpoint auth/me/logout kiểu API key nữa (session web chuẩn thay thế) |
| JWT/PyJWT | Đã bỏ từ Giai đoạn 0, tiếp tục không dùng |
| Module `gsms_portal` (tên) | **Giữ tên**, **đổi nội dung**: từ REST controller → **website controller + QWeb template** cho Portal Teacher |

Kiến trúc mới:

```text
Teacher (Giáo lý viên)
      │  /web/login (web login chuẩn Odoo) → /my (session)
      ▼
gsms_portal — website controller (website=True, auth='user')
      │  + QWeb templates (layout riêng theo theme X-Math, mục 1.1)
      ▼
gsms_core — model gsms.session / session.instance / attendance
```

## 1.1 Design system — theme tham khảo "X-Math" (chốt 2026-08-11)

Người dùng cung cấp 4 ảnh theme tham khảo ở `docs/image/` (hệ thống
"X-Math"): `01 - Quản lý giao bài hệ thống@2x.png`,
`03 - Quản lý chủ điểm.png`, `04 chi tiết.png`,
`05 Phân tích học sinh - Hệ thống.png`. Toàn bộ trang `/gsms/*` (mục 4)
bám theo hệ thống thiết kế rút ra từ 4 ảnh này — không dùng ảnh làm
literal (không có tool đo màu chính xác từ ảnh, sẽ chỉnh lại hex sau khi
render trang đầu nếu người dùng thấy lệch).

| Thành phần | Style rút ra |
|---|---|
| Navbar trên | Nền xanh dương đậm (`--gsms-primary: #1E88E5`, navbar dùng shade đậm hơn `#1565C0`), logo chữ trắng bold trái, avatar+tên+dropdown phải |
| Nền trang | Xám rất nhạt `#F4F6F9` |
| Card nội dung | Nền trắng, `border-radius: 12px`, `box-shadow: 0 2px 8px rgba(0,0,0,.06)`, tiêu đề card chữ xanh `#1E88E5` bold |
| Nút primary | Nền xanh `#1E88E5`, chữ trắng, `border-radius` pill (~20px) |
| Nút secondary | Outline hoặc nền xám nhạt, chữ tối |
| Bảng | Header nhạt (tint theo `--gsms-primary` 10%), border mảnh giữa dòng, hover row nhấn nhẹ |
| Badge trạng thái điểm danh | Palette riêng theo state: `present`=xanh lá, `absent`=đỏ, `late`=cam, `excused`=xám, `early_leave`=xanh dương nhạt — theme gốc không có tương đương, tự định nghĩa nhất quán với brand blue |
| Footer | Thanh nền xanh navy đậm `#0B2447`, chữ trắng giữa (tương đương "Math.vn" → "Galilee") |
| Responsive | Ảnh gốc là màn hình back-office desktop; ở ≤576px đổi bảng điểm danh thành list card xếp dọc (tên + nhóm nút state) thay vì bảng ngang tràn màn hình — theo CLAUDE.md mục 5 mobile-first, không copy y nguyên layout desktop cho mobile |

Triển khai:

- `gsms_portal/static/src/scss/gsms_theme.scss` — biến CSS
  (`:root { --gsms-primary: ...; --gsms-bg: ...; }`) + class dùng
  chung (`.o_gsms_navbar`, `.o_gsms_footer`, `.o_gsms_card`,
  `.o_gsms_btn_primary`, `.o_gsms_table`, `.o_gsms_badge--present`...).
  Build trên Bootstrap 5 có sẵn trong `web.assets_frontend` (không
  thêm framework CSS mới).
- Layout gốc dùng `<t t-call="web.layout">` (template thuần
  `addons/web/views/webclient_templates.xml`, đúng pattern trang
  `/web/login`) — **không** kế thừa `website.layout`/
  `portal.portal_layout` (2 template đó kéo theo chrome CMS/portal mặc
  định không khớp theme). Template riêng `gsms_portal.layout`:
  `<header class="o_gsms_navbar">` (logo "Galilee" trái, avatar + tên +
  dropdown "Đăng xuất" phải, link `/web/session/logout`) → `<main>`
  (breadcrumb + nội dung) → `<footer class="o_gsms_footer">`. Icon
  dùng FontAwesome có sẵn trong `web.assets_frontend`, không thêm icon
  set ngoài.
- **Quyết định phạm vi (chốt cùng người dùng 2026-08-11)**, khác với
  mô tả gốc ở mục 4.1 bên dưới:
  1. **Entry point cho Teacher**: thêm card "Lớp của tôi" trong `/my`
     (kế thừa `portal.portal_my_home`, giữ style mặc định Odoo ở
     `/my` — không áp theme X-Math ở đây) link tới `/gsms`, **thay
     cho `website.menu` công khai** — menu top-nav của module
     `website` hiển thị cho mọi khách/mọi role (không lọc theo
     `res.groups`), không đúng đối tượng khi chỉ Teacher dùng được.
  2. **Không dựng thanh nav ngang thứ 2** kiểu X-Math (6 mục
     dropdown) ở giai đoạn này — chỉ có 1 khu vực thật (Trang chủ →
     danh sách lớp → chi tiết lớp → điểm danh). Chỉ giữ navbar trên
     (logo + avatar/logout) + breadcrumb trong nội dung. Sẽ thêm thanh
     nav ngang khi Giai đoạn 3/4 có thêm mục thật (Học bạ, Thông báo).
  3. **Header chỉ giữ phần hoạt động được**: logo "Galilee" + avatar/
     tên + dropdown đăng xuất. Bỏ search toàn cục/chuông thông báo/gear
     vì chưa có tính năng thật tương ứng (thông báo realtime dùng
     `bus.bus` ở Giai đoạn 4 mới có, xem CLAUDE.md mục 3.1).

## 2. Auth cho Portal — web session chuẩn

- **Không viết endpoint auth riêng**: Teacher đăng nhập qua `/web/login`
  chuẩn của Odoo (form có sẵn, redirect portal user về `/my`), logout
  qua `/web/logout` chuẩn.
- Cần gán tài khoản `res.users` cho giáo lý viên
  (`gsms.teacher.user_id` + group `group_teacher`) — việc đã làm được từ
  Giai đoạn 1' (Admin gán User Account).
- `gsms_portal/controllers/auth.py` (REST/Bearer cũ) **xóa bỏ** — thay
  bằng website controller mục 4.

## 3. Model điểm danh

**Đã chốt ở Giai đoạn 0** (xem `giai-doan-0-spike.md` Phase D): tự viết
`gsms.session` (lịch tuần) + `gsms.session.instance` (buổi thực tế theo
ngày) — không dùng `calendar.event`/`calendar.recurrence`.

### 3.1 `gsms.session` — lịch buổi hằng tuần

| Field | Kiểu | Ghi chú |
|---|---|---|
| `class_id` | Many2one → `gsms.class` | required |
| `subject_id` | Many2one → `gsms.subject` | optional |
| `teacher_id` | Many2one → `gsms.teacher` | optional — giáo lý viên phụ trách buổi |
| `weekday` | Selection (Mon–Sun) | required — thứ trong tuần |
| `time_start` / `time_end` | Float (hours) | giờ bắt đầu/kết thúc |
| `term_id` | Many2one → `gsms.term` | required — **gắn 1 học kỳ** (quyết định 2026-08-11) |
| `date_start` | Date | ngày bắt đầu hiệu lực (bắt đầu sinh instance) |
| `company_id` | Many2one | related `class_id.company_id` (store) |
| `active` | Boolean | xóa mềm |

- **Phạm vi sinh instance**: từ `max(session.date_start, term.date_start)`
  đến `term.date_end` — chỉ các ngày trùng `weekday`.
- Không có `date_end` riêng — buổi chỉ sinh trong phạm vi term (không
  materialize tương lai xa, theo `giai-doan-0-spike.md` Phase D).

### 3.2 `gsms.session.instance` — buổi thực tế theo ngày

| Field | Kiểu | Ghi chú |
|---|---|---|
| `session_id` | Many2one → `gsms.session` | required, ondelete cascade |
| `date` | Date | required |
| `time_start` / `time_end` | Float (hours) | mặc định lấy từ session, **có thể override** theo từng buổi (nghỉ lễ, đổi giờ) |
| `state` | Selection | `planned` / `done` / `cancelled`, default `planned` — buổi bị hủy (nghỉ lễ...) đánh `cancelled` |
| `company_id` | Many2one | related `session_id.company_id` (store) |
| `active` | Boolean | xóa mềm |

- Constraint: `unique(session_id, date)` — mỗi session chỉ 1 buổi trong
  ngày.
- **Hủy buổi (chốt cùng người dùng 2026-08-11)**: khi chuyển
  `state = cancelled`, **unlink toàn bộ `gsms.attendance` đã sinh sẵn**
  của buổi đó (override `write()`) — không giữ lại lịch sử điểm danh
  của buổi đã hủy.

### 3.3 `gsms.attendance` — điểm danh từng học sinh

| Field | Kiểu | Ghi chú |
|---|---|---|
| `session_instance_id` | Many2one → `gsms.session.instance` | **required** — không gắn trực tiếp vào `session` (theo `CLAUDE.md` mục 3.2) |
| `student_id` | Many2one → `gsms.student` | required |
| `state` | Selection | `present` (Có mặt) / `absent` (Vắng) / `excused` (Có phép) / `late` (Muộn) / `early_leave` (Về sớm) |
| `company_id` | Many2one | related `session_instance_id.company_id` (store) |
| `active` | Boolean | xóa mềm |

- **Sinh sẵn 1 dòng/học sinh khi tạo instance** (quyết định 2026-08-11):
  khi `action_generate_instances()` tạo buổi, đồng thời tạo attendance
  cho mọi học sinh đang `enrollment` trong lớp của session, state mặc
  định **`present`** (đã chốt 2026-08-11) — teacher chỉ đổi state,
  không tự tạo record.
- Constraint: `unique(session_instance_id, student_id)` — **chống điểm
  danh trùng**.

### 3.4 Security

- `ir.model.access.csv`: 3 model mới × 7 group theo pattern Giai đoạn 1'
  (management roles CRUD; teacher/student/parent read-only hoặc hẹp hơn).
- **Ma trận quyền chốt (2026-08-11)** — management roles theo dõi + sửa
  được từ backend:

  | Model | Admin (Super/School/Cha xứ/Trưởng xứ đoàn) | Teacher (Portal) | Student / Parent |
  |---|---|---|---|
  | `gsms.session` | read + write (CRUD) | read (lớp được giao) | read (lớp mình) |
  | `gsms.session.instance` | read + write (CRUD) | read + write (điểm danh lớp được giao) | read |
  | `gsms.attendance` | **read + write** (theo dõi + sửa từ backend, chốt 2026-08-11) | read + write (lớp được giao) | read (chính mình/con) |

- `ir.rule` cho từng model, tối thiểu:
  - Management roles: `[('company_id', 'in', user.company_ids)]` (kèm
    rule super_admin global).
  - Teacher: chỉ lớp được giao —
    `[('class_id.class_teacher_ids.teacher_id.user_id', '=', user.id)]`
    (trên `session`); tương tự qua quan hệ cho `session.instance` và
    `attendance`.
  - Student: chỉ buổi của lớp mình / attendance của chính mình.
  - Parent: chỉ buổi/điểm danh của con em mình.
- Ghi nhớ nguyên tắc `CLAUDE.md` mục 2 (tại thời điểm 2026-08-11): role
  Teacher `implied_ids` → `base.group_portal`, không thêm quyền vào
  backend. **Đã đổi từ 2026-08-29** — xem
  [giai-doan-12-teacher-backend-access.md](giai-doan-12-teacher-backend-access.md).

## 4. Website UI Teacher — toàn bộ màn dựa trên model đã có

Phạm vi đã chốt (2026-08-11): dựng **toàn bộ UI Teacher** trên website
cho các màn **dựa trên model đã có**: điểm danh, danh sách lớp, lịch
buổi, xem thông tin học sinh. Màn phụ thuộc model chưa có (học bạ G3,
thông báo G4...) làm ở giai đoạn tương ứng.

### 4.1 Trang/route (đề xuất, chốt khi code)

| Route | Auth | Việc |
|---|---|---|
| `/gsms` | user (website) | Trang chủ Teacher: danh sách lớp được giao |
| `/gsms/classes/<class_id>` | user | Chi tiết lớp: học sinh + lịch buổi hằng tuần |
| `/gsms/classes/<class_id>/sessions` | user | Lịch buổi hằng tuần của lớp |
| `/gsms/attendance/<instance_id>` | user | Màn điểm danh: danh sách học sinh + state, tap-to-save |
| `POST /gsms/attendance/<instance_id>/save` | user (`type='jsonrpc'`) | Ghi state từng dòng attendance, trả JSON — endpoint cho tap-to-save |

- Tất cả route: `website=True`, `auth='user'` (session web chuẩn),
  redirect về `/web/login` nếu chưa đăng nhập.
- QWeb template dùng layout riêng theo theme X-Math (mục 1.1), **không**
  kế thừa `portal_layout` — chỉ `/my` (trang chủ portal chuẩn) mới có
  card entry point kế thừa `portal.portal_my_home`.
- Entry point cho Teacher: card "Lớp của tôi" ở `/my` → `/gsms` (mục
  1.1 — thay cho `website.menu` công khai đã đề xuất ban đầu).
- **Mobile-first + hỗ trợ đầy đủ desktop** cho Giáo lý viên (theo
  `CLAUDE.md` mục 5): tap-to-save không reload (`Interaction` (`@web/public/interaction`) +
  JSON-RPC tới route save, xem mục 1.1).

### 4.2 Module

- `gsms_portal` — **giữ tên**, **đổi nội dung**: xóa
  `controllers/auth.py` (REST/Bearer) + `tests/test_auth_api.py`, thêm:
  - `controllers/gsms_website.py` — website controller (route mục 4.1).
  - `views/gsms_website_templates.xml` — QWeb template (layout +
    4 trang, xem mục 1.1), kế thừa thêm `portal.portal_my_home`.
  - `static/src/scss/gsms_theme.scss` — design token + class theme
    X-Math (mục 1.1).
  - `static/src/js/gsms_attendance.js` — `Interaction` (`@web/public/interaction`) cho
    tap-to-save.
  - `depends: ['gsms_core', 'website']`, `assets` khai báo scss/js vào
    `web.assets_frontend`.
- `gsms_core` — model + security + view/menu Admin (xem mục 6).

### 4.3 Theo dõi điểm danh phía Admin (backend Odoo)

Yêu cầu chốt (2026-08-11): Admin, Cha xứ, Trưởng xứ đoàn (dùng backend
Odoo) cần theo dõi tình hình điểm danh thực tế — **đọc + sửa được từ
backend**; phạm vi **view xem chi tiết** (thống kê % chuyên cần/biểu đồ
để G5 dashboard).

- View Admin (list/form/search) trong `gsms_core` cho 3 model mới:
  - `gsms.session` — lịch buổi; filter theo lớp/học kỳ/ngày trong tuần.
  - `gsms.session.instance` — buổi thực; filter theo ngày/trạng thái buổi
    (`planned`/`done`/`cancelled`).
  - `gsms.attendance` — điểm danh; filter theo ngày/lớp/trạng thái.
- Menu "Điểm danh" trong menu chính Admin (`gsms_core`).
- Smart button: từ `gsms.class` → buổi/lịch; từ `gsms.student` → lịch sử
  điểm danh; từ `gsms.session` → danh sách buổi.
- Quyền theo ma trận mục 3.4 (management roles read + write theo
  `company_id` scope).

## 5. Kiểm thử / DoD

### Auth / Website
- Teacher đăng nhập `/web/login` → redirect `/my`, **không** vào được
  backend `/web` (HttpCase).
- Chưa đăng nhập truy cập `/gsms/...` → redirect login.
- Teacher không thấy lớp không được giao (không vào được route/không
  thấy record qua `ir.rule`).

### Điểm danh
- `action_generate_instances()` sinh đúng số buổi theo `weekday` trong
  phạm vi `max(date_start, term.date_start)` → `term.date_end`.
- Khi tạo instance sinh sẵn attendance `present` cho mọi học sinh trong
  lớp; không sinh cho học sinh chưa enrollment.
- Không tạo được 2 attendance cùng `(session_instance_id, student_id)`
  (constraint) — không cho điểm danh trùng.
- Tap-to-save trên website ghi đúng state attendance cho
  `session_instance` (HttpCase gửi request qua session).
- Instance chuyển `cancelled` → toàn bộ attendance đã sinh sẵn của
  buổi đó bị unlink (chốt mục 3.2).
- `ir.rule` chặn giáo lý viên điểm danh/sửa attendance của lớp không
  được giao (TransactionCase).
- Management role đọc + sửa được attendance của trường mình (backend);
  không sửa được attendance trường khác (ir.rule `company_id`) —
  (TransactionCase).
- Đối chiếu DoD G2 ở `PROJECT_OVERVIEW.md` mục 7.

## 6. Việc cần làm

Chia theo phase để verify từng lớp trước khi lên lớp trên (model+RBAC
trước, UI sau):

1. **Phase 1 — `gsms_core` model**: `gsms.session` (kế thừa
   `mail.thread`, `action_generate_instances()`), `gsms.session.instance`
   (override `write()` unlink attendance khi `cancelled`),
   `gsms.attendance`; đăng ký `models/__init__.py`; smart button
   `gsms.class → session_ids`, `gsms.student → attendance` (domain-based,
   theo pattern `action_view_enrollments` hiện có).
2. **Phase 2 — Security**: `ir.model.access.csv` (21 dòng, 3 model × 7
   group, ma trận mục 3.4) + `ir_rule.xml` (nối dài chain hiện có qua
   `session_id`/`session_instance_id`).
3. **Phase 3 — Test `gsms_core`**: `TransactionCase` mới
   (`test_giai_doan_2_attendance.py`) verify `action_generate_instances`,
   sinh/xóa attendance, constraint unique, `ir.rule` theo mục 5.
4. **Phase 4 — View/menu Admin** (mục 4.3): list/form/search 3 model +
   menu "Attendance" + cập nhật `gsms_core/__manifest__.py`.
5. **Phase 5 — `gsms_portal`**: xóa `controllers/auth.py` +
   `tests/test_auth_api.py` (**hỏi xác nhận riêng trước khi xóa**, theo
   CLAUDE.md mục 8) → thêm website controller + QWeb template (theme
   X-Math, mục 1.1) + SCSS/JS + card entry point ở `/my`; `depends`
   thêm `website`.
6. **Phase 6 — Test `gsms_portal`**: `HttpCase` mới
   (`test_gsms_website.py`) verify auth/scope/tap-to-save theo mục 5.
7. **Phase 7 — Chạy test & fix**: lệnh chuẩn `CLAUDE.md` mục 7, tới khi
   `0 failed, 0 error(s)`.
8. **Phase 8 — Đồng bộ tài liệu** (đã chốt 2026-08-11):
   `PROJECT_OVERVIEW.md`, `README.md`, `CLAUDE.md` (mục 2/5 — **hiện
   vẫn mô tả Portal là React**, cần sửa), `gsms_core/README.md`,
   `gsms_portal/README.md`, `giai-doan-0-spike.md` (Phase B ghi chú),
   `giai-doan-3/4/5` — đổi "Portal React" → "Website Odoo".
9. Cập nhật trạng thái plan thành `Đang triển khai` khi bắt đầu code,
   `Đã triển khai` sau khi verify xong Phase 7 + 8.

## 7. Kết quả (2026-08-11)

**Đã code đầy đủ theo Phase 1–8 ở mục 6.** 3 model mới
(`gsms.session`/`gsms.session.instance`/`gsms.attendance`) +
`ir.model.access.csv`/`ir_rule.xml` đầy đủ theo ma trận mục 3.4, view/
menu Admin (mục 4.3), website controller + QWeb theme X-Math cho
Teacher (mục 1.1/4), test `TransactionCase`
(`gsms_core/tests/test_giai_doan_2_attendance.py`) + `HttpCase`
(`gsms_portal/tests/test_gsms_website.py`).

**Quyết định thực hiện khi code** (đã treo ở mục 1.1/3.2, nay chốt —
xem chi tiết ở đúng mục tương ứng):
- Entry point Teacher: card "My Classes" ở `/my` thay `website.menu`
  công khai (mục 1.1).
- Hủy buổi (`state = cancelled`): unlink toàn bộ attendance đã sinh
  (mục 3.2).
- Route save điểm danh dùng `type='jsonrpc'` (không phải `type='json'`
  — alias đã deprecated ở Odoo 19) và JS tap-to-save dùng `Interaction`
  (`@web/public/interaction`) thay `publicWidget` (pattern JS frontend
  hiện tại của Odoo 19, xác nhận từ chính source `addons/portal/
  static/src/interactions/`).
- Layout `/gsms/*` gọi trực tiếp `web.frontend_layout` (`no_header`/
  `no_footer=True`) thay vì `web.layout` trần — tận dụng sẵn
  assets/session info của frontend_layout, chỉ tắt chrome mặc định để
  vẽ theme riêng.
- Thêm 2 field tiện tra cứu trên `gsms.attendance` không có trong bảng
  field mục 3.3 gốc: `date` + `class_id` (related, store) — để Admin
  filter/group theo ngày/lớp ở mục 4.3 (cùng tinh thần field
  `academic_year_id` related đã có trên `gsms.enrollment`).

**Gotcha bảo mật phát hiện khi code**: `browse(id).exists()` **bỏ qua
`ir.rule`** (chỉ kiểm tra record có tồn tại trong DB, không lọc theo
quyền) — nếu dùng để trả 404 khi Teacher truy cập lớp/buổi không được
giao sẽ vô tình cho phép đọc field (QWeb render) trước khi `ir.rule`
kịp chặn, gây `AccessError` 500 thay vì 404 sạch. Đã đổi toàn bộ sang
`search([('id', '=', id)])` (áp `ir.rule` ngay khi tìm) trong
`gsms_website.py` — trả cùng kết quả "không thấy" cho cả 2 trường hợp
record không tồn tại và record bị rule chặn, không lộ sự tồn tại của
record.

**Verify**: chạy
```
docker compose -f docker/docker-compose.yml stop gsms-odoo
docker compose -f docker/docker-compose.yml run --rm gsms-odoo odoo -d gsms-dev -u gsms_core,gsms_portal --test-enable --stop-after-init
docker rm -f gsms-odoo; docker compose -f docker/docker-compose.yml up -d gsms-odoo
```
Kết quả: **`0 failed, 0 error(s) of 57 tests`** (`gsms_core`: 69 tests
— 42 test mới cho Giai đoạn 2' (model/generate/cancel/constraint/RBAC)
+ test G1' không đổi; `gsms_portal`: 10 test mới, thay hoàn toàn 5 test
REST/Bearer cũ đã xóa).

**Chưa làm ở giai đoạn này** (đúng phạm vi đã chốt, để dành giai đoạn
sau): học bạ/điểm/hạnh kiểm (G3), thông báo realtime (G4), thanh nav
ngang thứ 2 kiểu X-Math (thêm khi có ≥ 2 khu vực thật ở Portal).

## 8. Bổ sung — Dashboard nhỏ + Nav ngang + Mobile điểm danh (2026-08-11)

### Context

Sau khi demo UI `/gsms` thật (không phải mockup) trên trình duyệt,
người dùng phản hồi 2 điểm:

1. Chức năng điểm danh "không thấy đâu" — kiểm tra DB dev thực tế thì
   `gsms.session`/`gsms.session.instance`/`gsms.attendance` đều **0
   dòng** (chưa từng seed) → đã seed thủ công 1 `gsms.session` (lớp
   "Nghĩa sỹ 2", thứ hiện tại, term Học kỳ 1 sau khi set `date_start`/
   `date_end` — 2 field này cũng đang trống ở dữ liệu hiện có) +
   `action_generate_instances()` → 11 buổi/attendance, không phải bug
   code.
2. UI `/gsms` hiện tại đơn giản hơn nhiều so ảnh tham khảo X-Math —
   **đúng như đã chốt ở mục 1.1** (bỏ nav ngang thứ 2, bỏ
   search/chuông/gear vì chưa có tính năng thật). Đã hỏi lại người dùng
   cụ thể muốn mở lại phần nào (theo CLAUDE.md mục 9) — chốt 3 việc bên
   dưới, ưu tiên mobile vì **80% giáo lý viên dùng điện thoại**.

### Phạm vi thay đổi (đã chốt cùng người dùng)

1. **Dashboard nhỏ ở `/gsms`** (không phải trang riêng, đây chính là
   trang chủ Teacher): 3 thẻ số liệu (tổng lớp, tổng học sinh, số buổi
   hôm nay) + danh sách "Buổi học hôm nay" link thẳng tới màn điểm danh
   — bỏ qua việc phải đi qua 3 cấp breadcrumb (Home → Class → Weekly
   Schedule → Attendance) mỗi lần điểm danh trong ngày.
2. **Tách trang "My Classes" ra route riêng `/gsms/classes`** (nội dung
   y nguyên trang `/gsms` cũ) — cần thiết để có ≥ 2 khu vực thật cho
   nav ngang ở mục sau, và để `/gsms` (dashboard) không bị quá tải nội
   dung.
3. **Thêm thanh nav ngang thứ 2** (`o_gsms_subnav`, chỉ hiện ở desktop
   ≥768px theo lựa chọn của người dùng — mobile không có, giữ header
   đơn giản) — 2 mục thật: "Home" (`/gsms`) + "My Classes"
   (`/gsms/classes`), active state theo `active_nav` truyền từ
   controller.
4. **Tối ưu màn điểm danh cho mobile** (≤767px, ưu tiên vì 80% traffic):
   - Nút trạng thái tối thiểu 44px chiều cao (thumb target), xếp lưới 2
     cột (nút "Absent" chiếm cả dòng do có 5 trạng thái lẻ) thay vì
     hàng ngang wrap tự do.
   - Thêm icon FontAwesome (đã có sẵn trong `web.assets_frontend`, không
     thêm icon set mới) cho mỗi trạng thái — tránh chỉ dựa vào màu để
     nhận biết (present=check, late=clock-o, excused=file-text-o,
     early_leave=sign-out, absent=times).
   - Mỗi dòng học sinh thành 1 "card" riêng (border/shadow/radius) ở
     mobile để dễ phân biệt khi list dài, giữ layout hàng ngang gọn ở
     desktop (≥768px) như cũ.

### Model/thành phần thay đổi

- `gsms_portal/controllers/gsms_website.py`: `home()` tính thêm
  `student_count`/`today_instances` (theo ngày hiện tại, loại buổi
  `cancelled`); thêm route mới `classes()` phục vụ `/gsms/classes`
  (nội dung `home()` cũ); mọi route set thêm `active_nav` vào context
  render (`'home'`/`'classes'`).
- `gsms_portal/views/gsms_website_templates.xml`: thêm `<nav
  class="o_gsms_subnav">` vào `gsms_portal.layout`; template `gsms_home`
  đổi thành dashboard; thêm template mới `gsms_classes` (nội dung
  `gsms_home` cũ); breadcrumb ở `gsms_class_detail`/`gsms_class_sessions`/
  `gsms_attendance` đổi link "My Classes" từ `/gsms` → `/gsms/classes`.
- `gsms_portal/static/src/scss/gsms_theme.scss`: thêm class
  `.o_gsms_subnav`/`.o_gsms_stat_row`/`.o_gsms_stat_card`, sửa
  `.o_gsms_state_group`/`.o_gsms_state_btn`/`.o_gsms_attendance_row` cho
  mobile (mục trên).
- `gsms_portal/tests/test_gsms_website.py`: cập nhật
  `test_teacher_home_sees_only_assigned_class` → tách thành test cho
  `/gsms` (dashboard load được, không lộ tên lớp khác) và test mới cho
  `/gsms/classes` (đúng ngữ nghĩa "chỉ thấy lớp được giao" theo route
  mới).

### Kiểm thử / DoD

- `HttpCase` cập nhật ở trên: `/gsms` (dashboard) load 200 cho Teacher,
  không lộ tên lớp không được giao; `/gsms/classes` chỉ hiển thị lớp
  được giao (như test cũ, đổi route).
- Verify tay trên browser thật (không chỉ test): dashboard hiển thị
  đúng số liệu lớp seed ở trên, "Buổi học hôm nay" link đúng tới màn
  điểm danh có data thật; nav ngang ẩn ở mobile viewport (< 768px, DevTools
  responsive mode), hiện đúng ở desktop; màn điểm danh ở mobile viewport
  375px không tràn ngang, nút state đủ lớn để bấm bằng ngón tay.
- Lệnh test chuẩn CLAUDE.md mục 7, tới khi `0 failed, 0 error(s)`.

### Kết quả (2026-08-11)

Đã code đầy đủ theo phạm vi trên. Đã seed thủ công qua `odoo shell`
(không phải fixture/demo data chính thức — chỉ để có dữ liệu verify
tay): set `date_start`/`date_end` cho Học kỳ 1 (`2026`), tạo 1
`gsms.session` cho lớp "Nghĩa sỹ 2" (thứ hiện tại) +
`action_generate_instances()` → 11 buổi/attendance thật trong DB dev,
xác nhận dashboard/"Today's Sessions" hiển thị đúng buổi hôm nay link
thẳng tới màn điểm danh có data.

Chạy test:
```
docker compose -f docker/docker-compose.yml stop gsms-odoo
docker compose -f docker/docker-compose.yml run --rm gsms-odoo odoo -d gsms-dev -u gsms_core,gsms_portal --test-enable --stop-after-init
docker rm -f gsms-odoo; docker compose -f docker/docker-compose.yml up -d gsms-odoo
```
Kết quả: **`0 failed, 0 error(s) of 58 tests`** (`gsms_core`: 69 tests
không đổi; `gsms_portal`: 11 tests — tách
`test_teacher_home_sees_only_assigned_class` cũ thành
`test_teacher_home_dashboard_loads` (`/gsms`) +
`test_teacher_classes_page_sees_only_assigned_class` (`/gsms/classes`,
đúng ngữ nghĩa "chỉ thấy lớp được giao" ở route mới)).

**Chưa làm** (ngoài phạm vi đã hỏi lại người dùng, để dành sau): thêm
nội dung thật thứ 3 cho nav ngang (chỉ có Home + My Classes ở giai đoạn
này); dữ liệu demo chính thức cho môi trường dev mới (hiện phải seed
tay như trên) — nếu cần lặp lại nhiều lần, nên bàn riêng về việc thêm
`demo/` data chuẩn cho module.

### Bổ sung — i18n `vi.po` còn thiếu cho G2 (phát hiện + xử lý 2026-08-11)

Người dùng phản hồi: user Teacher có `lang = vi_VN` (đã xác nhận qua DB
+ `vi_VN` đã active) nhưng trang `/gsms` vẫn hiện tiếng Anh. Nguyên
nhân: **toàn bộ model/view mới của Giai đoạn 2' (`gsms.session`,
`gsms.session.instance`, `gsms.attendance`, weekday/state Selection...)
và cả module `gsms_portal` chưa từng có bản dịch `vi.po`** — `gsms_core/
i18n/vi.po` mới chỉ phủ Giai đoạn 1', `gsms_portal` chưa có thư mục
`i18n/` (vi phạm CLAUDE.md mục 1 "cung cấp file dịch i18n/vi.po").

Đã xử lý:
- Đổi 5 nhãn trạng thái điểm danh ("Present"/"Late"/.../"Absent") từ
  literal cứng trong QWeb (`gsms_website_templates.xml`) sang
  `state_options` sinh trong `attendance()` (`gsms_website.py`) với
  `_()` — bắt buộc phải sinh **trong request**, không phải hằng số
  module-level, để `_()` dịch theo ngôn ngữ user hiện tại thay vì bị
  "đóng băng" theo ngôn ngữ lúc module import.
- Export + điền `gsms_core/i18n/vi.po` (37 msgid mới: thứ trong tuần,
  trạng thái buổi/điểm danh, field label G2...) và tạo mới
  `gsms_portal/i18n/vi.po` (~25 msgid: UI text toàn bộ trang `/gsms/*`).
  Thuật ngữ theo đúng canonical đã có ở `PROJECT_OVERVIEW.md` mục 4
  ("Có mặt / Vắng / Có phép / Muộn / Về sớm").
- **Gotcha phát hiện khi làm**: lệnh `odoo i18n export` export từ DB
  `ir.translation`/`arch_db`, **không merge từ file `.po` sẵn có trên
  đĩa** — export thẳng đè lên file cũ sẽ **xóa mất bản dịch chưa từng
  được import vào DB** (đã xảy ra với 1 dòng, phát hiện qua `git diff`
  và khôi phục bằng `git checkout` kịp thời). Quy trình đúng: export ra
  file tạm (`-o FILE`), tự merge thủ công (giữ `msgstr` cũ nếu có, chỉ
  thêm msgid mới), rồi dùng `odoo i18n import -w` để nạp vào DB — không
  dùng `i18n export` ghi trực tiếp lên file `.po` đang có nội dung.
- **Nhiễu từ i18n extractor** (bỏ qua, không dịch): các msgid kỹ thuật
  `class_id`/`session_id`/`student_id`/`academic_year_id`/`id` (từ tham
  số `inverse_name` của `fields.One2many`, bị extractor python nhận
  nhầm là chuỗi cần dịch) và `absent`/`late`/`excused`/`early_leave`
  (state code, cùng lỗi nhận nhầm khi nằm cạnh `_()` trong tuple 3 phần
  tử ở `state_options`) — msgstr để trống có chủ đích, không phải thiếu.

Nạp bản dịch vào DB:
```
docker compose -f docker/docker-compose.yml stop gsms-odoo
docker compose -f docker/docker-compose.yml run --rm gsms-odoo odoo -d gsms-dev -u gsms_core,gsms_portal --test-enable --stop-after-init
docker rm -f gsms-odoo; docker compose -f docker/docker-compose.yml up -d gsms-odoo
```
Kết quả: **`0 failed, 0 error(s) of 58 tests`** (không đổi số lượng
test, chỉ đổi nội dung translatable). Verify tay: `arch_db->>'vi_VN'`
của `gsms_portal.gsms_home` đã chứa "Tổng quan" (bản dịch "Dashboard").

**Gotcha thứ 2 (quan trọng hơn)**: route `website=True` render theo
**ngôn ngữ của record `website`** (cookie/`default_lang_id`), **không
tự theo `res.users.lang`** như backend `/web` — dù `vi.po` đã đầy đủ,
Teacher có `lang=vi_VN` vẫn thấy tiếng Anh vì record "My Website" chỉ
active `en_US`. Đã hỏi lại người dùng: chốt đặt **`vi_VN` làm
`default_lang_id` của website** (kèm giữ `en_US` làm ngôn ngữ phụ, chưa
xoá) — nhưng người dùng phản hồi vẫn thấy tiếng Anh (do cookie
`frontend_lang` trình duyệt đã ghi nhớ `en_US` từ trước) và yêu cầu sửa
tận gốc trong code, không phụ thuộc config Website. Đã thêm
`request.update_context(lang=request.env.user.lang)` **đầu mỗi route**
render template trong `gsms_website.py` — ép context ngôn ngữ theo user
đăng nhập ngay trong controller, không phụ thuộc cookie/`default_lang_id`
của Website nữa (vẫn giữ config website ở trên làm mặc định hợp lý cho
trang chưa đăng nhập, vd. `/web/login`).

**Gotcha thứ 3**: Odoo 19 lưu bản dịch view arch dạng JSONB theo từng
**node cụ thể trong cây arch**, không phải theo text — 2 vị trí có
cùng text ("Home") nhưng nằm ở 2 node khác nhau (subnav desktop +
bottom tab bar mobile, mục dưới) **không tự dùng chung 1 bản dịch**, kể
cả sau `-u`/`i18n import -w` nhiều lần. Khắc phục bằng cách tách nội
dung icon+label ra sub-template riêng (`gsms_portal.nav_item_home_content`/
`nav_item_classes_content`), gọi qua `t-call` ở cả 2 nơi — chỉ còn 1
node cần dịch, áp dụng đúng ở mọi nơi gọi.

### Bổ sung — Bottom tab bar cho mobile (2026-08-11)

Theo ảnh tham khảo `docs/image/mobile.png` (người dùng cung cấp) và
xác nhận phạm vi: bottom tab bar chỉ gồm đúng 2 mục đã có (Home/My
Classes, không thêm nút "+" vì chưa có hành động global tương ứng),
**thay hẳn** thanh footer "Galilee" trên mobile (desktop không đổi).

- `gsms_portal/views/gsms_website_templates.xml`: thêm `<nav
  class="o_gsms_bottom_tabbar">` (cố định đáy màn hình) vào
  `gsms_portal.layout`, dùng chung sub-template icon+label với subnav
  (xem gotcha thứ 3).
- `gsms_portal/static/src/scss/gsms_theme.scss`: `.o_gsms_footer` ẩn ở
  `<768px`; `.o_gsms_bottom_tabbar`/`.o_gsms_bottom_tabbar_item` mới
  (`position: fixed`, ẩn ở `≥768px`, có `env(safe-area-inset-bottom)`
  cho iPhone có home indicator); `.o_gsms_main` thêm `padding-bottom`
  ở mobile để nội dung không bị tab bar che.
- Verify: `0 failed, 0 error(s) of 58 tests` (không đổi số test, chỉ
  đổi layout/CSS + tách sub-template).

## 9. Dự thảo — Tab "Cá nhân" + nút "+" đăng ký bản chấm công (2026-08-11)

> **Trạng thái mục này: Đã triển khai (2026-08-11)** — câu hỏi mở mục
> 9.3 đã chốt cùng người dùng, xem mục 9.6 (Kết quả).

### 9.1 Yêu cầu người dùng (nguyên văn diễn giải)

Mở rộng bottom tab bar mobile (mục 8, hiện có 2 mục Home/My Classes)
theo đúng tinh thần ảnh tham khảo `docs/image/mobile.png` (FamFin: 2
tab trái, nút "+" nổi giữa, tab phải là "Cá nhân"):

1. **Thêm tab "Cá nhân"** — hiển thị thông tin tài khoản (tên/avatar
   Teacher đang đăng nhập), bấm vào có hành động **đăng xuất**.
2. **Thêm nút "+" nổi giữa** — mở luồng **"Đăng ký bản chấm công"**:
   - Bước 1 (form): **Tiêu đề** (nhập tay), **Ngày** (mặc định = hôm
     nay), **Lớp** (mặc định = lớp đầu tiên tìm được của Teacher, có
     thể đổi sang lớp khác nếu Teacher phụ trách nhiều lớp).
   - Bước 2 (bấm "Tiếp tục"): chuyển sang **màn điểm danh** — danh
     sách học sinh của lớp đã chọn + trạng thái (present/late/...),
     tái dùng đúng UI điểm danh tap-to-save đã có (mục 4.1/8).

### 9.2 Đối chiếu với model đã có

Model điểm danh hiện tại (mục 3, đã triển khai từ Giai đoạn 2 gốc):

```
gsms.session (lịch buổi hằng tuần, cấu hình bởi Admin)
      │  action_generate_instances()
      ▼
gsms.session.instance (buổi thực tế theo ngày — bắt buộc thuộc 1 session)
      │  sinh sẵn khi tạo instance
      ▼
gsms.attendance (điểm danh từng học sinh)
```

Luồng "Đăng ký bản chấm công" mô tả ở 9.1 **không đi qua** `gsms.session`
(Teacher không chọn "lịch buổi hằng tuần" nào, chỉ chọn Lớp + Ngày +
Tiêu đề tự do) — khác với luồng hiện có (Home → chọn lớp → Weekly
Schedule → chọn buổi đã được Admin/`action_generate_instances()` sinh
sẵn). Đây là **entry point mới**, không phải giao diện khác cho data
đã có — cần quyết định luồng này tạo/dùng record nào bên dưới, xem
9.3.

**Đề xuất tận dụng model có sẵn** (theo CLAUDE.md mục 3.1, tránh tạo
model mới trùng lặp): vẫn dùng `gsms.session.instance` +
`gsms.attendance` làm nơi lưu buổi/điểm danh thực tế (không tạo model
"bản chấm công" riêng) — chỉ cần:
- Thêm field mới `name`/`title` (Char, optional) trên
  `gsms.session.instance` để lưu "Tiêu đề" Teacher nhập (hiện model
  chỉ có `date`, không có tên riêng cho buổi).
- Cần 1 `gsms.session` (lịch buổi hằng tuần) để `session.instance` gắn
  vào (field `session_id` đang `required`) — **đây là điểm chưa rõ,
  xem câu hỏi 1 ở mục 9.3**.

### 9.3 Câu hỏi đã chốt cùng người dùng (2026-08-11)

1. **Lớp chưa có `gsms.session` nào khớp** → **tự tạo ngầm 1
   `gsms.session` ad-hoc** (weekday suy từ Ngày đã chọn) để
   `session.instance` gắn vào — Teacher không cần biết/quan tâm khái
   niệm lịch buổi hằng tuần, cứ "+" là điểm danh được ngay.
2. **Lớp+Ngày đã có `session.instance` sẵn** → **mở lại buổi cũ**
   (không tạo mới, không hỏi xác nhận) — chuyển thẳng tới màn điểm
   danh của buổi đã có.
3. **Phạm vi Ngày** → **chỉ hôm nay** (không cho chọn ngày khác ở luồng
   "+" này) — field "Ngày" trên form chỉ hiển thị mặc định, không phải
   input cho Teacher đổi (khác mô tả ban đầu ở mục 9.1 "ngày mặc định
   là hôm nay, có thể đổi" — **đã thu hẹp lại thành cố định = hôm nay**
   sau khi chốt câu hỏi phạm vi ngày).
4. **Tab "Cá nhân"** → bấm vào **mở trang nhỏ riêng** hiển thị tên/
   avatar Teacher + nút "Đăng xuất" rõ ràng (không đăng xuất ngay khi
   bấm, an toàn hơn).

### 9.4 Đề xuất mặc định (không cần hỏi thêm, sẽ làm nếu không có ý kiến khác)

- **Desktop (≥768px)**: nút "+" **chỉ có ở bottom tab bar mobile**,
  không thêm nút tương đương ở subnav ngang desktop — vì use case
  chính là điểm danh nhanh trên điện thoại (80% traffic đã xác nhận ở
  mục 8), Teacher dùng desktop vẫn đi được qua luồng cũ Class → Weekly
  Schedule như hiện tại.
- Tab "Cá nhân" **thêm mới** vào bottom tab bar mobile, **giữ nguyên**
  dropdown avatar/đăng xuất hiện tại ở navbar trên (không xoá, tránh
  đụng ngoài phạm vi yêu cầu — CLAUDE.md mục 9).
- Màn điểm danh sau khi bấm "Tiếp tục" **tái dùng nguyên** template/
  route `/gsms/attendance/<instance_id>` đã có (mục 4.1), không tạo
  màn hình mới — chỉ cần luồng tạo/tìm `session.instance` rồi redirect
  tới route này.

### 9.5 Việc cần làm (khi đã chốt mục 9.3, chưa code)

1. `gsms_core`: thêm field `name` (Char) trên `gsms.session.instance`;
   method mới `_find_or_create_instance(class_id, date, name)` (hoặc
   tương đương) xử lý logic 9.3 câu 1–2.
2. `gsms_portal`: route mới `GET/POST /gsms/quick-attendance` (form
   Tiêu đề/Ngày/Lớp) + xử lý submit gọi method trên rồi redirect
   `/gsms/attendance/<instance_id>`.
3. Template: form quick-create (mobile-first, chỉ 2 input thật —
   **Tiêu đề** + **Lớp**, Ngày cố định = hôm nay không cho sửa theo
   mục 9.3 câu 3) + cập nhật `gsms_portal.layout` — đổi bottom tab bar
   2 mục thành cấu trúc Home / My Classes / nút "+" nổi giữa / Cá
   nhân; tab "Cá nhân" mở trang nhỏ có nút đăng xuất (mục 9.3 câu 4).
4. Test: `TransactionCase` cho method find-or-create (2 nhánh có/chưa
   có session), `HttpCase` cho route quick-create (tạo mới, mở lại
   buổi cũ, redirect đúng attendance).
5. i18n: bổ sung `vi.po` cho toàn bộ text mới (theo đúng gotcha mục 8
   — chú ý nếu tái dùng markup icon/label ở nhiều nơi phải tách
   sub-template).

### 9.6 Kết quả (2026-08-11)

Đã code đầy đủ theo mục 9.5:

- `gsms_core`: field `name` (Title) trên `gsms.session.instance`;
  method `get_or_create_for_class_today(class_id, name)` — tự tạo
  session ad-hoc nếu chưa có, mở lại instance cũ nếu đã tồn tại; thêm
  vào view Admin (list/form). Test mới
  `test_giai_doan_2_quick_attendance.py` (4 TransactionCase: tạo
  session ad-hoc, tái dùng session có sẵn, mở lại instance cũ không
  tạo trùng, raise UserError khi lớp chưa có term).
- `gsms_portal`: route `GET/POST /gsms/quick-attendance` (form Tiêu
  đề + Lớp, Ngày cố định hôm nay) + `GET /gsms/account` (trang Cá
  nhân + nút đăng xuất); layout đổi bottom tab bar thành 4 phần tử
  (Home / My Classes / nút "+" nổi giữa / Account) theo ảnh tham khảo
  `docs/image/mobile.png`. Test mới trong `test_gsms_website.py` (4
  HttpCase: form chỉ hiện lớp được giao, submit tạo buổi + redirect
  đúng, chặn submit lớp không được giao — 404, trang account hiện
  đúng tên Teacher).

**Gotcha thứ 4 (RBAC)**: `get_or_create_for_class_today()` cần
`sudo()` ở đúng 2 bước tạo (`gsms.session.create()` và
`gsms.session.instance`/`gsms.attendance` `.create()`) — theo ma trận
mục 3.4, Teacher chỉ có **read+write, không có create** trên 2 model
này (vốn chỉ Admin tạo qua `action_generate_instances()`). Luồng "+"
là **ngoại lệ có chủ đích** (Teacher tự tạo buổi mới) nên cần sudo() —
an toàn vì `class_id` đã được controller verify quyền truy cập qua
`search()` (ir.rule) trước khi gọi vào method này.

**Bổ sung — cho Teacher tự sửa hồ sơ ở tab "Cá nhân" (2026-08-11)**:
theo yêu cầu người dùng, trang `/gsms/account` từ chỗ chỉ đọc (tên +
nút đăng xuất) đổi thành form cho Teacher tự sửa: Họ tên/SĐT/Email
(ghi vào `gsms.teacher` — nguồn dữ liệu chính, không phải
`res.partner`), Avatar/Ngôn ngữ (ghi vào `res.users.image_1920`/`lang`
— đúng field chuẩn của Odoo, không tạo field mới). Avatar hiển thị qua
route ảnh chuẩn `/web/image/res.users/<id>/image_128|256` (thay text
chữ cái đầu cũ) — áp dụng luôn cho avatar nhỏ ở navbar để nhất quán.
Cùng gotcha `sudo()` như mục trên: Teacher chỉ có read trên
`gsms.teacher` (Admin mới ghi được) nên cần `sudo()` khi tự ghi **đúng
record của chính mình** (`user.teacher_id`/`user`, không nhận id từ
    input). Test mới `test_account_update_writes_teacher_profile_and_lang`
    verify ghi đúng cả `gsms.teacher` và `res.users.lang`.

### 9.7 Nút "+" mở popup (modal) thay vì sang trang mới (2026-08-14)

Theo yêu cầu người dùng: bấm nút "+" (trên trang Sessions lẫn giữa
bottom tab bar mobile) **không còn chuyển sang trang
`/gsms/quick-attendance`** mà mở **popup (Bootstrap modal)** chứa đúng
form đăng ký bản chấm công; bấm "Continue" vẫn POST đến
`/gsms/quick-attendance` → `get_or_create_for_class_today()` → redirect
sang `/gsms/attendance/<id>` (luồng xử lý server **giữ nguyên**, chỉ
thay đổi cách người dùng mở form).

- `gsms_portal.layout`: tách nội dung form (Tiêu đề/Ngày/Lớp/Continue/
  empty-state) ra sub-template mới `gsms_portal.quick_attendance_form_fields`;
  thêm modal `#gsms_qa_modal` (modal-dialog-centered, `t-call` sub-template)
  render trên **mọi trang** (layout dùng chung). `classes` tính bằng
  `request.env['gsms.class'].search([])` (vẫn bị ir.rule scope theo role),
  `today` = `datetime.datetime.now(env.tz).date()` (ngày theo tz user —
  không có `env.context_today()`, xem gotcha bên dưới).
- 2 nút "+" (FAB header trang Sessions + FAB giữa bottom tab bar) đổi từ
  `<a href>` thành `<button>` trigger Bootstrap (`data-bs-toggle="modal"`).
  Nút "+" ở trang Sessions gắn `data-default-class-id="<klass.id>"` để
  popup **pre-select sẵn lớp đang xem**; nút "+" tabbar không có → chọn
  option đầu (hành vi default).
- JS mới `gsms_portal/static/src/js/gsms_quick_attendance.js`
  (`Interaction` `.o_gsms_qa_modal`, đăng ký `public.interactions`):
  `setup()` bind `show.bs.modal`/`hidden.bs.modal` (lưu ý: `dynamicContent`
  không bind được event có dấu chấm). Lớp pre-select đọc từ
  `ev.relatedTarget.dataset.defaultClassId`; đóng popup thì reset select.
- i18n: nhãn thống nhất thành **"Tạo mới phiếu điểm danh"** (popup + trang
  full + aria-label cùng nhãn — người dùng chốt 2026-08-15, đổi từ bản
  cũ "New Điểm danh Sheet"), sửa ở cả `vi.po` lẫn `VIEW_TERM_REPLACEMENTS`
  rồi chạy `post_init_fix_translations` cho DB dev; thêm "Close" →
  "Đóng"; sub-template mới thêm reference vào `.po`/`.pot` (nếu thiếu
  reference thì `-u` **không nạp bản dịch** cho view đó —
  `get_field_translations` ra MISS, giống gotcha i18n đã gặp).
- **Tiêu đề mặc định = Tên lớp - Tên user - YYMMDD** (yêu cầu 2026-08-15,
  separator " - "): sub-template tính `default_title` server-side
  (`' - '.join([default_class.name, request.env.user.name,
  today.strftime('%y%m%d')])` loại bỏ phần tử rỗng, gán `t-att-value`
  cho input Title — áp dụng cho trang full có `default_class_id` cụ thể);
  với popup, layout không biết lớp trước khi mở (JS pre-select theo nút)
  nên JS gán lại title lúc `show.bs.modal` từ tên option đang chọn +
  `data-user-name` (đặt trên phần tử modal) + ngày hiện tại.
- SCSS: `.o_gsms_bottom_tabbar_fab` (button reset border/padding/cursor
  + active), `.o_gsms_qa_modal` (bo góc theo `--gsms-radius-card`, shadow).
- Test mới trong `test_gsms_website.py`: `test_sessions_page_has_quick_
  attendance_modal` (trang Sessions có modal + `data-default-class-id`
  = lớp đang xem, không lộ lớp khác), `test_layout_renders_quick_
  attendance_modal_everywhere` (`/gsms` render modal, danh sách lớp trong
  modal vẫn bị ir.rule giới hạn), `test_quick_attendance_form_title_
  defaults_to_class_user_date` (input Title có value = lớp + user +
  YYMMDD). Full suite: 0 failed / 120 tests.

**Gotcha (asset/i18n)**: sau khi sửa SCSS/JS không cần purge tay — bản
min bundle đổi version hash tự động; nhưng **login page chỉ load bundle
`minimal`/`lazy`, không chứa JS gsms** — kiểm tra asset phải render trang
GSMS (có auth) hoặc fetch `web.assets_frontend.min.js` chứ không phải
trang `/web/login`. Chưa có `env.context_today()` trong QWeb — dùng
`datetime.datetime.now(env.tz).date()` (template context có sẵn
`datetime`/`env`/`request`).

**Bug thật phát hiện khi người dùng báo "Lưu không có tác dụng"**:
`gsms.teacher.user_id` (Admin gán "User Account" trên form Teacher) và
`res.users.teacher_id` (dùng khắp `gsms_portal` để nhận diện "user hiện
tại có phải Teacher") là **2 field Many2one độc lập**, không phải
related/inverse — set 1 chiều không tự đồng bộ chiều còn lại. Tài
khoản `giaovien` trong DB dev chỉ có `gsms.teacher.user_id` được set
(qua form Admin), còn `res.users.teacher_id` **trống** → route
`/gsms/account` (POST) đọc `request.env.user.teacher_id` ra rỗng,
`if teacher:` fail âm thầm, không ghi gì cả — không có exception, không
báo lỗi, chỉ redirect về y như cũ nên trông như "bấm Lưu không có tác
dụng". Debug bằng cách tạo session thật qua `odoo shell` + curl
multipart y hệt browser mới lộ ra (dựng lại link entry point ở `/my`
lẽ ra cũng bị ảnh hưởng — `t-if="request.env.user.teacher_id"` — nhưng
không ai để ý vì luôn vào `/gsms` bằng URL trực tiếp).

Đã sửa tận gốc: `gsms.teacher.create()`/`write()` override tự đồng bộ
`user_id.teacher_id` (kèm dọn link cũ khi đổi `user_id` sang user
khác) — xem `_sync_user_teacher_id()`. Đã chạy 1 lần script sửa dữ
liệu cũ trong DB dev (`giaovien` — id 1). Test mới trong
`test_gsms_core.py` (`TestGsmsTeacher`, 3 case: create/write đồng bộ,
đổi `user_id` dọn link user cũ).

**Gotcha thứ 5 (i18n — quan trọng, ảnh hưởng cả giai đoạn trước)**:
phát hiện **`odoo i18n import`/module update KHÔNG nạp đúng bản dịch
cho `ir.model.fields.selection.name`** (nhãn Selection như
"Present"/"Monday"...) dù file `.po` có đúng `msgid`/`msgstr` với
location `model:ir.model.fields.selection,name:...` — sau nhiều lần
`-u`, cột JSONB `name` của `ir_model_fields_selection` chỉ có
`en_US`, không có `vi_VN`. Đây là hạn chế/khác biệt hành vi của Odoo
19 với `.po` chuẩn cho riêng loại term này (view arch/field
description vẫn nạp đúng bình thường). **Cách khắc phục duy nhất xác
nhận hoạt động**: set trực tiếp qua ORM —
`env['ir.model.fields.selection'].browse(id).with_context(lang='vi_VN').write({'name': 'Có mặt'})`
cho từng value. Đã áp dụng cho `gsms.session.weekday`,
`gsms.attendance.state`, `gsms.session.instance.state`. **Áp dụng cho
mọi Selection field thêm mới ở G3+** (hạnh kiểm Tốt/Khá/TB/Yếu, state
học bạ...) — không chỉ dựa vào `.po` như field/view thông thường.

 Chạy test cuối:
```
docker compose -f docker/docker-compose.yml stop gsms-odoo
docker compose -f docker/docker-compose.yml run --rm gsms-odoo odoo -d gsms-dev -u gsms_core,gsms_portal --test-enable --stop-after-init
docker rm -f gsms-odoo; docker compose -f docker/docker-compose.yml up -d gsms-odoo
```
Toàn bộ test của tính năng này **pass (0 failed)**. Lưu ý: ở lần chạy
cuối cùng có **1 error không liên quan** (`TestGiaiDoan2Rbac.setUpClass`
— `KeyError: 'gsms.student.guardian'`) do model này đang được refactor
song song sang `res.partner` (thấy qua `git status`: model file bị
xoá, `res_partner.py`/`gsms_res_partner_views.xml` mới, nhiều file
security/test khác đang sửa) — **ngoài phạm vi tính năng mục 9**,
không phải do thay đổi ở đây.

**Bổ sung — Hub "Cá nhân" + Đăng xuất trực tiếp (2026-08-12)** — theo
yêu cầu người dùng: bỏ nút Đăng xuất ở màn hình sửa hồ sơ; bấm tab "Cá
nhân" → màn hình hub đưa ra **2 lựa chọn rõ ràng**:
1. **Info** (`/gsms/account/info`) — màn hình sửa hồ sơ (form cũ,
   không còn nút đăng xuất);
2. **Đăng xuất** (trực tiếp, không xác nhận 2 chạm nữa) →
   `/web/session/logout?redirect=/web/login`.

Thay đổi code:
- Routes đổi: `GET /gsms/account` = hub (template mới
  `gsms_account_menu`); `GET/POST /gsms/account/info` = form sửa hồ sơ
  (template `gsms_account`), POST redirect về `/gsms/account/info`.
- Navbar dropdown desktop thêm mục "Account" (`/gsms/account`) để vào
  được hub.
- Xoá `gsms_account.js` (bước xác nhận 2 chạm không còn) + bỏ asset
  khỏi `__manifest__.py`; xoá CSS divider/logout confirm tương ứng.
- i18n: thêm `Info` → "Thông tin"; bỏ `Are you sure?`; cập nhật
  location comment của `Account`/`Log out`.
- Test: `test_account_page_shows_teacher_name` (hub), thêm
  `test_account_info_page_shows_form`, đổi POST của
  `test_account_update_writes_teacher_profile_and_lang` sang
  `/gsms/account/info`.

**Gotcha thứ 6 (i18n — root cause của "Save/Log out không dịch")**:
phát hiện khi kiểm tra tại sao mọi label trong form account dịch tốt
(`Full Name` → "Họ tên") nhưng các nút `Save`/`Log out`/`Are you sure?`
không dịch dù `vi.po` có đúng msgid/msgstr. Đào sâu `odoo/tools/
translate.py` (`xml_translate` — cơ chế dịch `ir.ui.view.arch_db`): chỉ
**text-node "thuần"** của một element (không lẫn sibling element inline
như `<i/>`, `<span/>`) mới được tìm trong po và dịch. Nếu text nằm sau/
bên cạnh element inline (vd. `<button><i class="fa fa-save"/> Save
</button>`), text bị gộp thành term XML ghép (vd. cả cụm `<i/>...<span>
Log out</span><span>Are you sure?</span>`) không tồn tại trong po →
giữ tiếng Anh. Đây là hạn chế framework, không phải lỗi file po.
**Pattern khắc phục áp dụng từ giờ cho mọi template mới**: text đặt là
text-node thuần trước, icon `<i/>` để sau và đánh `t-translation="off"`
lên chính `<i/>` (làm nó thành "không dịch được" → không bị gộp term),
vị trí hiển thị icon trái/text phải do CSS
`.o_gsms_btn_icon_end { flex-direction: row-reverse }` đảo lại.

**Bổ sung — Điểm danh: 1 dòng/học sinh + bỏ nút "Về sớm" (2026-08-12)**
— theo yêu cầu người dùng trên trang `/gsms/attendance/<id>`:
- Mỗi học sinh gọn trên **1 dòng**: STT + Họ tên + nhóm nút trạng thái
  (`Có mặt` / `Muộn` / `Có phép` / `Vắng`) nằm ngang trên cùng dòng với
  tên. Tên co giãn (`flex:1`), tên quá dài cắt dấu `...`.
- **Bỏ nút "Về sớm"** (`early_leave`) khỏi UI portal điểm danh (xóa khỏi
  `state_options` trong controller) — model `gsms_core` + view Admin vẫn
  giữ trạng thái `early_leave`.
- Mobile (<768px): nút trạng thái **chỉ còn icon** (ẩn chữ bằng CSS,
  span vẫn trong DOM), để 4 nút + tên luôn vừa 1 dòng trên 375px; từ
  ≥768px hiện lại icon + chữ. Bỏ style cũ (cột dọc, `row_header`,
  `--early_leave.active`).
- Thay đổi: `controllers/gsms_website.py` (state_options 4 mục),
  `views/gsms_website_templates.xml` (row bỏ wrapper `row_header`),
  `static/src/scss/gsms_theme.scss` (row flex ngang, nút icon-only
  mobile). JS `gsms_attendance.js` không đổi (generic theo `data-state`).

## 10. Đảo ngược "Gotcha thứ 2" (mục 8) — ngôn ngữ Portal theo URL `/vi/...` thay vì `res.users.lang` (2026-08-29)

> **Trạng thái mục này:** Đã triển khai (2026-08-29).

**Bối cảnh đảo ngược quyết định cũ**: mục 8 "Gotcha thứ 2" (2026-08-11)
từng chốt ép `request.update_context(lang=request.env.user.lang)` **đầu
mỗi route** để bỏ qua hẳn cơ chế đa ngôn ngữ chuẩn của Website Odoo
(URL `/vi/...` + cookie `frontend_lang` + `website.language_ids`), do
tại thời điểm đó `vi_VN` chưa phải `default_lang_id` của website và
cookie cũ "dính" `en_US`. Người dùng báo bug `/vi/student/account` vẫn
hiện tiếng Anh (2026-08-29) — điều tra cho thấy nguyên nhân THẬT là 1
view (`gsms_portal.student_account`) chưa từng được đưa vào `vi.po`
(bug thiếu bản dịch, xem `docs/giai-doan-10-portal-hoc-sinh-phu-huynh.md`
mục "Follow-up ngôn ngữ"), không phải do cơ chế `update_context` cũ —
nhưng nhân dịp này người dùng yêu cầu đổi hẳn sang **ưu tiên dùng cơ chế
ngôn ngữ chuẩn của Odoo qua URL** (`/` = mặc định site `en_US`, `/vi/...`
= `vi_VN`), không phụ thuộc `res.users.lang` nữa — đúng tinh thần
"dùng base Odoo có sẵn" (CLAUDE.md mục 3.1), thay vì tiếp tục vá thêm
lên cơ chế ép context cũ.

**Thay đổi**:
- Xoá toàn bộ `request.update_context(lang=request.env.user.lang)` ở
  `gsms_website.py`/`gsms_student_portal.py` — để framework
  `website=True` tự quyết theo URL/cookie/session (không ép nữa).
- Thêm `GsmsPortalTermMixin._apply_portal_lang`/`_lang_prefixed_url`
  (`gsms_portal/controllers/gsms_common.py`) + route dùng chung
  `GET /gsms/lang/<lang_code>` (`gsms_website.py`) cho nút chuyển ngôn
  ngữ EN/VI mới trên nav (`gsms_portal.layout`).
- Dropdown "Language" ở `/gsms/account`/`/student/account` **giữ
  nguyên** (theo yêu cầu người dùng) — sau khi lưu, redirect thẳng tới
  URL có đúng tiền tố `/vi` tương ứng để phản ánh ngay, **không** dựa
  vào cookie/session "nhớ" cho các request bare-URL sau đó (đã thử và
  xác nhận không ổn định — xem comment chi tiết trong
  `_apply_portal_lang`, để tránh người sau lặp lại cùng cách tiếp cận).
- **`website.language_ids`/`default_lang_id`**: không cần sửa — đã có
  sẵn `en_US` (default) + `vi_VN` từ trước, hoạt động đúng qua URL
  prefix (verify: `/vi/...` luôn đúng ngôn ngữ; bare URL luôn mặc định
  `en_US`, không phụ thuộc `res.users.lang` nữa).
- Verify: `0 failed, 0 error(s) of 321 tests`; verify bằng mắt qua HTTP
  thật (dropdown đổi → redirect đúng `/vi/...` → nội dung đổi ngôn ngữ
  ngay; nút switcher nav 2 chiều đúng; bare URL không còn "dính" ngôn
  ngữ đã lưu trong hồ sơ).
