# Giai đoạn 0 — Spike xác thực

> **Trạng thái:** Đã triển khai — **Go** (2026-08-11)

Tài liệu tham khảo: [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) mục 5–7
(kiến trúc, công nghệ, quy trình), `CLAUDE.md` mục 3.1 (bảng tận dụng
Odoo base).

## 1. Context

Trước khi đầu tư công vào Giai đoạn 1', cần trả lời dứt điểm các câu hỏi
kỹ thuật rủi ro cao của hướng "Odoo trần + Admin dùng UI Odoo gốc +
Portal vẫn React custom" (xem `PROJECT_OVERVIEW.md` mục 5.1), tránh
thiết kế dựa trên giả định sai. Ước lượng: 2-3 ngày.

**Không đụng code cũ**: `backend/`, `apps/admin/`, `apps/portal/`,
`packages/` (nếu tồn tại ở nơi khác) giữ nguyên trong lúc làm Giai đoạn
0 — nếu Giai đoạn 0 không đạt, dừng ở đây, không mất gì ngoài thời gian
spike.

## 2. Checklist

| # | Việc cần làm | Kết quả cần có |
|---|---|---|
| 0.1 | **[DONE]** Dựng Odoo 19 CE qua Docker (`odoo:19`) + Postgres riêng (thư mục `docker/`), không chung container/DB với hạ tầng cũ | Odoo chạy được, truy cập được Web Client — chi tiết mục 3 |
| 0.2 | **[DONE]** Tạo `gsms_core/` tối giản: `__manifest__.py` (depends `base`, version `19.0.1.0.0`), model demo `gsms.student` (name, `company_id`), 2 `res.groups` demo (`group_super_admin`, `group_teacher`, category riêng "Galilee"), 2 `ir.rule` (teacher theo company + super_admin bỏ qua lọc company), view list/form + menu demo, `ir.model.access.csv`, `tests/` (TransactionCase CRUD) | Module cài được (`-i gsms_core`), lên menu; test chạy pass và chốt lệnh chạy test vào `CLAUDE.md` mục 7 — chi tiết mục 3 |
| 0.3 | **[DONE]** Verify UI list/form/export Excel **tự sinh không code thêm** | Chi tiết mục 3 (Phase C) |
| 0.4 | **[DONE]** Verify wizard import Excel chuẩn (`base_import`) báo lỗi đúng dòng/cột trên model demo | Chi tiết mục 3 (Phase C) |
| 0.5 | **[DONE]** Verify `ir.rule` multi-company chặn đúng: user group A (company 1) không thấy record company 2, kể cả trên model **tự tạo** (không phải model gốc Odoo) | `TransactionCase` `test_ir_rule_company.py`: 4 test pass — chi tiết mục 3 |
| 0.6 | **[DONE]** Verify **thật** khả năng REST/JSON API của Odoo 19 (không suy đoán) | Odoo 19 có sẵn `auth='bearer'` + `res.users.apikeys` → bỏ JWT, dùng API key native — chi tiết mục 3 (Phase B) |
| 0.7 | **[DONE]** Viết thử 1 controller auth tối giản dùng API key native: `POST /api/auth/login` + `GET /api/auth/me` | Đo thời gian thực tế, so với ước lượng — chi tiết mục 3 (Phase B) |
| 0.8 | **[DONE]** Đánh giá nhanh `calendar.recurrence`/`calendar.event` có khớp mô hình "buổi học hằng tuần → buổi thực tế theo ngày" không | **Đã chốt: tự viết `gsms.session` + `gsms.session.instance`** — chi tiết mục 3 (Phase D) |
| 0.9 | **[DONE]** Xin quyết định go/no-go từ người dùng trước khi sang Giai đoạn 1' | **Go** — 2026-08-11, xem mục 3 (Phase E) |

**DoD**: tất cả mục 0.3–0.8 có kết quả đo được thật (không phải "chắc là
được"), và người dùng đã xác nhận go/no-go. ✅ Hoàn tất.

## 3. Kết quả

### Phase A — Môi trường (2026-08-09)

Quyết định đã chốt với người dùng: dùng **Docker riêng** (cả Odoo &
Postgres trong container), DB mới `gsms-dev` — thay cho hướng "dựng trên
instance Windows có sẵn".

| Việc | Kết quả thực tế |
|---|---|
| Docker stack | `docker/docker-compose.yml` + `docker/Dockerfile` (`FROM odoo:19`). Image `odoo:19` + `postgres:17`. |
| Mount module | `gsms-erp/` mount vào `/mnt/extra-addons`; `addons_path` của container gồm `/mnt/extra-addons` (xác nhận từ log startup). |
| DB | `gsms-dev` tạo trong container Postgres (port host 5438→5432), init xong với module `base` (14 modules, không lỗi). |
| Web Client | `http://localhost:8021/web` → HTTP 200; đăng nhập `admin/admin` OK (303). |
| Nhận diện module | `home_theme`, `web_window_title` được Odoo liệt kê (`state=uninstalled` trong `ir_module_module`) → pipeline nhận module từ mount hoạt động. |
| Module scaffold (0.2) | `gsms_core` (version `19.0.1.0.0`) cài thành công: model `gsms.student`, 2 group `Super Admin`/`Teacher` (privilege "Galilee Access"), 2 `ir.rule` (teacher theo `company_id`, super_admin toàn bộ), view list/form + menu, `ir.model.access.csv`. |
| ir.rule multi-company (0.5) | `gsms_core/tests/test_ir_rule_company.py` — 4 test pass trên model tự tạo `gsms.student`: (1) teacher (chỉ company A) **không thấy** student company B khi `search`; (2) teacher `read`/`write` student company B → `AccessError`; (3) super_admin (cả 2 company) **thấy hết**. Cơ chế kết hợp rule: `AND(global + OR(rules theo group user))` (`ir_rule._compute_domain`) — không có rule tự động nào cho model tự tạo, phải khai báo tay. |

**Odoo 19 gotchas phát hiện khi làm 0.2** (quan trọng cho toàn bộ giai
đoạn sau, đã ghi vào `CLAUDE.md` mục 7):
- `res.groups` **không còn field `category_id`** → dùng `privilege_id`
  (Many2one `res.groups.privilege`); phân cấp
  `ir.module.category` → `res.groups.privilege` → `res.groups`. Pattern mẫu
  có sẵn ở `vinc-odoo/vinc_academy/security/res_groups.xml`.
- Field thành viên đổi từ `users` → `user_ids` (trực tiếp) và
  `all_user_ids` (kể cả implied).
- `res.users.groups_id` → `group_ids` (trực tiếp) và `all_group_ids`
  (kể cả implied).
- Cột `name` của `res.groups`/`res.groups.privilege` giờ là **JSONB
  translate** — query SQL trực tiếp phải dùng `name->>'en_US'`.

### Phase B — Auth Portal qua API key native (2026-08-09)

| Việc | Kết quả thực tế |
|---|---|
| 0.6 — Verify REST/JSON + auth | **Đã xác nhận từ source** (`odoo/http.py`, `base/models/res_users.py`): Odoo 19 có `auth='bearer'` + `res.users.apikeys` (`_check_credentials`, `_generate`), **bỏ JWT/PyJWT**. Route khai báo `auth='bearer'` → client gửi header `Authorization: Bearer <key>`; triển khai ở `_auth_method_bearer` (`base/models/ir_http.py`): **stateless** (`request.session.can_save = False`), chống CSRF, trả `401` nếu key sai. Key sinh bởi `res.users.apikeys._generate(scope, name, expiration_date)`, có thời hạn, user revoke được qua UI (Settings → User → API Keys); độ dài tối đa giới hạn bởi `res.groups.api_key_duration`. Đo thời gian: ~0.5h cho cả 0.6+0.7 (đúng ước lượng). |
| 0.7 — Controller auth | Viết `POST /api/auth/login` (`auth='public'`, verify qua `res.users.authenticate`, sinh API key `res.users.apikeys._generate` thời hạn 30 ngày) + `GET /api/auth/me` (`auth='bearer'`). Gotcha: `request.env(user=uid)` trả **Environment** (không có `.sudo()`) → phải dùng `request.env['res.users.apikeys'].with_user(uid).sudo()._generate(...)`. |
| Test (0.7) | 5 test HttpCase pass: login sinh key, Bearer `me`, thiếu Bearer → 401, sai password → 401, thiếu field → 400. |

> **Vị trí hiện tại (2026-08-11)**: controller auth và test ở trên viết
> ban đầu trong `gsms_core`, sau đó tách sang module `gsms_portal`
> (`gsms_portal/controllers/auth.py`, `gsms_portal/tests/test_auth_api.py`)
> khi tách Portal API ra module riêng.
>
> **Đổi hướng (chốt 2026-08-11, xem
> [giai-doan-2-auth-portal-diem-danh.md](giai-doan-2-auth-portal-diem-danh.md)
> mục 1–2)**: hướng API key/Bearer ở Phase B **đã bỏ hẳn** — Portal
> Teacher chuyển sang dùng **Website Odoo** (session web chuẩn
> `/web/login`, `auth='user'`), không cần auth bridge riêng.
> `gsms_portal/controllers/auth.py` + `tests/test_auth_api.py` đã
> **xóa**, thay bằng website controller (`gsms_website.py`). Kết quả
> verify ở Phase B này (auth='bearer' + res.users.apikeys hoạt động
> đúng) vẫn đúng về mặt kỹ thuật — chỉ là hướng kiến trúc cuối cùng
> không dùng tới, giữ lại đoạn trên làm lịch sử quyết định.

### Phase C — UI list/form + export/import Excel (2026-08-09)

**0.3 — UI list/form + export xlsx tự sinh:**

| Việc | Kết quả thực tế |
|---|---|
| List/form view | `get_views` trên `gsms.student` trả về đủ `list` + `form` cho web client render (view XML tối giản, không cần JS/controller). |
| Export xlsx | Test qua đúng endpoint web `POST /web/export/xlsx` (`data` = JSON params): trả file xlsx hợp lệ, header = label cột, đủ 2 record `Nguyen Van A`/`Tran Thi B`. Endpoint này **cần `auth='user'` + CSRF** (`csrf_token` field) và group `base.group_allow_export` — nếu thiếu báo "You don't have the rights to export data". |

**0.4 — Wizard import Excel chuẩn (`base_import`):**

| Việc | Kết quả thực tế |
|---|---|
| Flow wizard | Dựng file xlsx (openpyxl) → tạo `base_import.import` (`res_model='gsms.student'`) → `POST /base_import/set_file` (multipart) → `parse_preview` → `execute_import` qua `/web/dataset/call_kw`. Đủ 4 bước đúng như web client gọi. |
| Gợi ý mapping | `parse_preview` tự gợi ý mapping theo header: `{'0': ['name'], '1': ['company_id']}` (key dict là string sau JSON), `headers` trả đúng. |
| Báo lỗi đúng dòng/cột | File có dòng thiếu `name` bắt buộc (file row 3): `execute_import` trả message error **`rows: {from: 1, to: 1}`, `field: 'name'`**, text "Missing required value for the field". Chỉ số dòng là **0-based trong ma trận dữ liệu sau header** (file row = index + 2 nếu có header). |
| Hành vi rollback | **1 dòng lỗi → toàn bộ batch bị rollback** (`result['ids']` = `False`, không tạo record nào); wizard hiển thị lỗi, message đầu là **lỗi cấp batch** (trỏ dòng đầu), các message per-row sau đó trỏ chính xác từng dòng. |

**Gotcha khi làm 0.3/0.4:**
- `base_import` phải nằm trong `depends` của manifest (`gsms_core`:
  `['base', 'base_import']`) — nếu không, khi `-u gsms_core
  --test-enable`, test chạy ngay sau khi load `gsms_core` mà model
  `base_import.import` chưa được đăng ký trong registry → `KeyError`.
- Test HttpCase gọi endpoint `auth='user'` + POST form: phải dùng
  `self.authenticate(login, pass)` (không phải `/web/session/authenticate`
  thủ công) rồi gửi `csrf_token` (`http.Request.csrf_token(self)`) trong
  form data — pattern chuẩn Odoo (`web/tests/test_pivot_export.py`).
- `call_kw` trên method thường: **`args[0]` là record ids**, args còn
  lại là tham số method (vd `[imp.id, options]` cho `parse_preview`).

### Phase D — Đánh giá calendar.recurrence/calendar.event cho điểm danh (2026-08-09)

**Kết quả:** Không dùng `calendar.event`/`calendar.recurrence`, **chốt
tự viết `gsms.session` + `gsms.session.instance`**. Lý do từ nguồn Odoo
19 (`/usr/lib/python3/dist-packages/odoo/addons/calendar/models/`):

| Phát hiện | Chi tiết |
|---|---|
| Recurrence **materialize** từng buổi thành DB row | `_apply_recurrence` tạo `calendar.event` thật cho từng occurrence (concrete `start`/`stop`, gắn `recurrence_id`) → điểm danh trỏ theo ngày là khả thi về mặt dữ liệu. |
| Lịch "forever" đẻ **~780 dòng** | `_get_rrule` giới hạn `calendar.max_recurrence_years` (mặc định **15 năm**): weekly forever ≈ 15×52 ≈ 780 event được tạo **ngay khi lưu** (calendar_recurrence.py `_get_rrule`). Lớp "Chúa Nhật hằng tuần" không có ngày kết thúc sẽ materialize tương lai 15 năm. |
| Model **nặng ký, kéo cơ chế không dùng** | `calendar.event` có attendees, alarms, invitation email, videocall, privacy, `mail.thread` — tự gửi mail/notify không mong muốn; exception (sửa 1 buổi, sửa "future events") chạy qua `_rewrite_recurrence`/`_update_future_events`/`_break_recurrence` (calendar_event.py `write`). |
| Đúng thứ cần | Buổi thực tế theo ngày + ghi đè giờ/ngoại lệ nghỉ lễ → khớp mô hình `gsms.session` (lịch tuần) + `gsms.session.instance` (buổi thực), sinh theo từng học kỳ có `end_date` cụ thể — nhẹ, kiểm soát field/phép sinh, không kéo theo mail/attendee. |

Không cần cài module `calendar` vào `gsms-dev`. Chi tiết thiết kế model:
xem [giai-doan-2-auth-portal-diem-danh.md](giai-doan-2-auth-portal-diem-danh.md).

### Phase E — Go/No-go (2026-08-11)

Người dùng đã xác nhận **Go** dựa trên toàn bộ kết quả Phase A–D ở trên
— không có điều kiện/thay đổi bổ sung. Cho phép bắt đầu Giai đoạn 1'.

**Lưu ý hạ tầng**: sau thời điểm xác nhận go, Docker stack đã được dựng
lại nhiều lần (vd. khi tách `gsms_portal` — xem `gsms_portal/README.md`)
— trước khi làm việc, luôn `docker compose -f docker/docker-compose.yml
ps` để biết trạng thái hiện tại, không giả định stack đang chạy.

## 4. Câu hỏi mở đã chốt

- **Bản `role-system-plan.md` cũ** → Đã hỏi: **không còn / thất lạc**;
  permission catalog sẽ thiết kế lại từ đầu ở Giai đoạn 1' (dựa trên
  `PROJECT_OVERVIEW.md` mục 4 & 6).
- **Code Portal React cũ** → Đã hỏi: nằm tại `D:\sourcecode\vinc-academy\gsms`
  (chứa `apps/`, `backend/`, `packages/`, `infra/`) — tham khảo ở Giai
  đoạn 2'.
- **Hạ tầng Odoo** → Đã chốt: **Docker riêng** (`odoo:19` + `postgres:17`,
  DB `gsms-dev`), không dùng instance Windows có sẵn. Xem Phase A.
- **Auth Portal** → Đã chốt ở Phase B: **API key + Bearer token native
  của Odoo 19** (`auth='bearer'`, `res.users.apikeys`), **bỏ JWT/PyJWT**
  — đã verify source (`odoo/http.py`, `base/models/ir_http.py`,
  `base/models/res_users.py`). Thời hạn key giới hạn bởi
  `res.groups.api_key_duration` (mặc định 1 ngày; cấu hình group để kéo
  dài). **Đổi hướng tiếp ở Giai đoạn 2' (chốt 2026-08-11)**: bỏ hẳn API
  key/Bearer, Portal chuyển sang Website Odoo + session web chuẩn
  (`/web/login`) — xem ghi chú Phase B ở trên và
  [giai-doan-2-auth-portal-diem-danh.md](giai-doan-2-auth-portal-diem-danh.md).
