# Mobile Portal — Giáo lý viên, Thiếu nhi/Phụ huynh & Quản trị

> **Trạng thái:** Tài liệu tham chiếu (living doc) — mô tả hiện trạng
> code, tách từ `docs/giai-doan-2-auth-portal-diem-danh.md` mục 1.1/8/9
> (2026-08-11 → 2026-08-12) để dễ tra cứu và làm nền trao đổi mở rộng
> yêu cầu. Xem file đó để biết đầy đủ log quyết định/gotcha kỹ thuật khi
> code — tài liệu này không lặp lại, chỉ mô tả **hiện đang hoạt động
> thế nào**. Mục 1–7 mô tả phần **đã code** (Giáo lý viên); mục 8–10 là
> **phân tích/quyết định mở rộng** — Quản trị (mục 8), route Thiếu
> nhi/Phụ huynh (mục 9), nav đối xứng + màn "đang phát triển" (mục 10)
> — **tất cả chưa code**, chốt hướng 2026-08-12.

## 1. Tổng quan

- **Nền tảng**: Website Odoo (QWeb + website controller), module
  `gsms_portal` (`depends: ['gsms_core', 'website']`) — không phải app
  native/React riêng, chạy trong trình duyệt mobile qua `/gsms/*`.
- **3 persona dự kiến cho Mobile Portal** (chốt hướng 2026-08-12):
  1. **Giáo lý viên** (Teacher) — **đã code đầy đủ**, xem mục 3. Đăng
     nhập qua `/web/login` chuẩn Odoo → `/my` → card "My Classes" →
     `/gsms`.
  2. **Thiếu nhi & Phụ huynh** — **đã xác nhận sẽ làm**, chưa code,
     chưa thiết kế route/UI cụ thể (xem mục 6 — Giới hạn hiện tại, mục
     7 — Câu hỏi mở).
  3. **Quản trị** (Admin/Cha xứ/Trưởng xứ đoàn, gộp 1 trải nghiệm
     Mobile) — **đã xác nhận sẽ làm**, chưa code, phân tích chi tiết ở
     mục 8 (mới).
- Thiết kế mobile-first theo theme riêng tham khảo hệ thống "X-Math"
  (`docs/image/`) và bottom tab bar theo `docs/image/mobile.png` —
  desktop vẫn dùng được đầy đủ (không phải mobile-only).

## 2. Kiến trúc kỹ thuật

| Thành phần | Vị trí | Ghi chú |
|---|---|---|
| Controller | `gsms_portal/controllers/gsms_website.py` | Tất cả route `website=True, auth='user'` |
| Template | `gsms_portal/views/gsms_website_templates.xml` | Layout riêng `gsms_portal.layout`, không kế thừa `website.layout`/`portal.portal_layout` |
| Style | `gsms_portal/static/src/scss/gsms_theme.scss` | Design token + class `.o_gsms_*`, build trên Bootstrap 5 có sẵn |
| Tương tác | `gsms_portal/static/src/js/gsms_attendance.js` | `Interaction` (`@web/public/interaction`) — tap-to-save điểm danh qua `rpc()` |
| Model điểm danh | `gsms_core/models/gsms_session.py`/`gsms_session_instance.py`/`gsms_attendance.py` | `gsms.session` (lịch tuần) → `gsms.session.instance` (buổi thực) → `gsms.attendance` (điểm danh) |
| Đồng bộ Teacher↔User | `gsms_core/models/gsms_teacher.py` (`_sync_user_teacher_id`) | `gsms.teacher.user_id` và `res.users.teacher_id` là 2 field độc lập, override `create`/`write` để tự đồng bộ |

**Bảo mật khi truy vấn record theo id trong URL**: mọi route dùng
`search([('id', '=', x)])` (không dùng `browse(id).exists()`) để `ir.rule`
áp dụng ngay — record không tồn tại và record bị rule chặn trả về cùng
1 kết quả (404), không lộ sự tồn tại của record thuộc lớp khác.

**`sudo()` có chủ đích** (2 nơi, đều đã giới hạn phạm vi ghi trước khi
gọi):
- `get_or_create_for_class_today()` (mục 3.5) — Teacher vốn chỉ có
  read+write, không có create trên `gsms.session`/`.instance`/
  `gsms.attendance`; `class_id` đã được controller verify quyền qua
  `search()` trước khi gọi vào method này.
- `POST /gsms/account/info` (mục 3.6) — ghi thẳng vào
  `user.teacher_id`/`request.env.user`, không nhận id từ input.

## 3. Chức năng hiện có

### 3.1 Entry point & đăng nhập

- Đăng nhập qua `/web/login` chuẩn Odoo (không có form riêng).
- Sau đăng nhập, Teacher redirect về `/my` (portal home mặc định) —
  thấy 1 card "My Classes" (chỉ hiện nếu `user.teacher_id` có giá trị)
  dẫn vào `/gsms`.
- Đăng xuất: `/web/session/logout` — có ở dropdown navbar (desktop) và
  tab "Cá nhân" (mobile, mục 3.6).

### 3.2 Dashboard (`GET /gsms`)

Trang chủ sau đăng nhập — không phải danh sách lớp đầy đủ (đã tách
sang `/gsms/classes`, mục 3.3):
- 3 thẻ số liệu: tổng số lớp, tổng số học sinh, số buổi học **hôm nay**
  (loại buổi `cancelled`).
- Danh sách "Today's Sessions" — mỗi dòng link thẳng tới màn điểm danh
  (`/gsms/attendance/<instance_id>`), tránh phải đi qua 3 cấp
  breadcrumb (Home → Class → Weekly Schedule → Attendance) mỗi lần
  điểm danh trong ngày.

### 3.3 Quản lý lớp

| Route | Nội dung |
|---|---|
| `GET /gsms/classes` | Danh sách lớp được giao (chỉ lớp Teacher phụ trách, qua `ir.rule`) |
| `GET /gsms/classes/<id>` | Chi tiết lớp: danh sách học sinh (MSHS + tên) + nút "Weekly Schedule" |
| `GET /gsms/classes/<id>/sessions` | Lịch buổi hằng tuần — theo từng `gsms.session` (weekday + môn), mỗi session hiển thị các buổi thực tế (`gsms.session.instance`) đã sinh, kèm badge trạng thái (`planned`/`done`/`cancelled`), click vào 1 buổi → màn điểm danh |

Truy cập lớp không được giao → **404** (không lộ tồn tại).

### 3.4 Điểm danh (`GET /gsms/attendance/<instance_id>`)

- Header căn giữa: ngày buổi học + số "Có mặt/Tổng" (cập nhật realtime
  bằng JS khi tap, không cần load lại số từ server) + trạng thái lưu
  ("Saving.../Saved/Save failed").
- Danh sách học sinh, mỗi dòng: số thứ tự + tên (rút gọn `...` nếu dài)
  + nhóm nút trạng thái.
- **4 trạng thái hiển thị trên Portal** (không phải 5 — `early_leave`
  đã ẩn khỏi UI Portal theo yêu cầu người dùng 2026-08-12, model/Admin
  vẫn giữ đủ 5): Present (✓ xanh lá), Late (🕐 cam), Excused (📄 xám),
  Absent (✕ đỏ).
- **Tap-to-save**: bấm 1 nút → gọi ngay `POST /gsms/attendance/<id>/save`
  (JSON-RPC qua `Interaction`), không reload trang, không có nút
  "Save" tổng.
- Buổi `cancelled` → hiện thông báo, không hiển thị danh sách điểm
  danh (đã bị xoá khi huỷ buổi, theo `gsms.session.instance.write()`).

### 3.5 Đăng ký nhanh bản chấm công — nút "+" (`/gsms/quick-attendance`)

Luồng tắt cho Teacher điểm danh **không cần** đã có lịch buổi hằng
tuần cấu hình sẵn (khác luồng 3.3/3.4 vốn đi qua `gsms.session` do
Admin tạo):

1. Bấm nút "+" nổi giữa bottom tab bar (chỉ có ở mobile).
2. Form: **Tiêu đề** (nhập tay, optional) + **Lớp** (chọn trong số lớp
   được giao) — **Ngày cố định = hôm nay**, không cho sửa.
3. Bấm "Continue" → server gọi
   `gsms.session.instance.get_or_create_for_class_today(class_id, name)`:
   - Lớp **chưa có** `gsms.session` khớp thứ hôm nay → tự tạo ngầm 1
     session ad-hoc (weekday suy từ hôm nay).
   - Lớp **đã có** buổi hôm nay (dù tạo qua luồng này hay qua
     `action_generate_instances()` của Admin) → mở lại buổi đó, không
     tạo trùng.
   - Sinh `gsms.attendance` (state `present`) cho học sinh đang
     enrollment nếu là buổi mới tạo.
4. Redirect thẳng tới màn điểm danh (mục 3.4) của buổi vừa tạo/mở lại.

Chọn lớp không được giao ở bước 2 (submit thủ công/giả mạo form) →
**404**.

### 3.6 Cá nhân (tab "Account")

| Route | Nội dung |
|---|---|
| `GET /gsms/account` | Hub: avatar + tên Teacher, 2 lựa chọn — "Info" (vào màn sửa hồ sơ) và "Log out" (đăng xuất ngay, không hỏi xác nhận) |
| `GET /gsms/account/info` | Form sửa hồ sơ: Họ tên/SĐT/Email (ghi vào `gsms.teacher`), Avatar/Ngôn ngữ (ghi vào `res.users.image_1920`/`lang`), Login (chỉ đọc) |
| `POST /gsms/account/info` | Xử lý submit form trên |

Avatar hiển thị qua route ảnh chuẩn Odoo
(`/web/image/res.users/<id>/image_128|256`) — dùng nhất quán ở cả
avatar nhỏ navbar và avatar lớn trang Account.

### 3.7 Điều hướng

| Khu vực | Desktop (≥768px) | Mobile (<768px) |
|---|---|---|
| Navbar trên | Logo trái, avatar+tên+dropdown (Account/Log out) phải | Chỉ logo, căn giữa (dropdown ẩn) |
| Nav ngang thứ 2 | Home / My Classes (2 mục, chưa có mục thứ 3) | Ẩn hẳn |
| Bottom tab bar | Không có | **Có**, cố định đáy màn hình: Home / My Classes / nút "+" nổi giữa (quick-attendance) / Account |
| Footer | Thanh "Galilee" | Ẩn (thay bằng bottom tab bar) |

Bottom tab bar dùng `env(safe-area-inset-bottom)` — không bị home
indicator iPhone che.

## 4. i18n

- Toàn bộ label nguồn tiếng Anh, dịch qua `gsms_core/i18n/vi.po` +
  `gsms_portal/i18n/vi.po` (mới tạo — trước đó `gsms_portal` thiếu hẳn
  thư mục `i18n/`).
- Route ép `request.update_context(lang=request.env.user.lang)` **đầu
  mỗi method** trong `gsms_website.py` — vì `website=True` mặc định
  render theo ngôn ngữ cấu hình Website/cookie, không tự theo
  `res.users.lang` như backend `/web`.
- Nhãn trạng thái điểm danh sinh **trong request** (`state_options` ở
  `attendance()`), không phải hằng số module-level, để `_()` dịch đúng
  theo user hiện tại.
- Selection field (`weekday`, `state`...) cần set thủ công qua ORM cho
  `vi_VN` (`ir.model.fields.selection`) — `.po` chuẩn không nạp đúng
  loại term này ở Odoo 19 (xem gotcha thứ 5,
  `giai-doan-2-auth-portal-diem-danh.md` mục 9.6).

## 5. Kiểm thử

| File | Loại | Phạm vi |
|---|---|---|
| `gsms_portal/tests/test_gsms_website.py` | `HttpCase` | Auth/redirect, dashboard, classes, class detail (404 lớp khác), điểm danh save (kể cả chặn lớp khác), quick-attendance (tạo mới/chặn lớp khác), account (hiện tên, hub + form, ghi đúng `gsms.teacher`/`lang`) |
| `gsms_core/tests/test_giai_doan_2_quick_attendance.py` | `TransactionCase` | `get_or_create_for_class_today()`: tạo session ad-hoc, tái dùng session có sẵn, mở lại instance cũ không tạo trùng, raise `UserError` khi lớp chưa có term |
| `gsms_core/tests/test_giai_doan_2_attendance.py` | `TransactionCase` | `action_generate_instances()`, constraint unique, huỷ buổi unlink attendance, `ir.rule` theo vai trò |
| `gsms_core/tests/test_gsms_core.py` (`TestGsmsTeacher`) | `TransactionCase` | Đồng bộ `gsms.teacher.user_id` ↔ `res.users.teacher_id` |

Lệnh chạy chuẩn (`CLAUDE.md` mục 7):
```
docker compose -f docker/docker-compose.yml stop gsms-odoo
docker compose -f docker/docker-compose.yml run --rm gsms-odoo odoo -d gsms-dev -u gsms_core,gsms_portal --test-enable --stop-after-init
docker rm -f gsms-odoo; docker compose -f docker/docker-compose.yml up -d gsms-odoo
```

## 6. Giới hạn hiện tại (chưa có / cần trao đổi tiếp)

- **Chưa có UI cho Thiếu nhi/Phụ huynh** — chưa có route/template
  riêng; nếu Student/Parent portal user vô tình vào `/gsms/...`,
  `ir.rule` cho họ *đọc* được lớp/buổi/điểm danh của chính mình/con em,
  nhưng toàn bộ UI (breadcrumb, form Account ghi `gsms.teacher`...) giả
  định người dùng là Teacher — **chưa test, chưa thiết kế cho vai trò
  này**. Đã xác nhận (2026-08-12) đây **sẽ được làm**, dùng **route
  riêng** (không dùng `/gsms/*`) — chi tiết ở mục 9 (mới).
- **Chưa có UI cho vai trò Quản trị** (Admin/Cha xứ/Trưởng xứ đoàn) —
  đã xác nhận (2026-08-12) **sẽ được làm**, phân tích chi tiết ở mục 8.
- **Touch target ở mobile là 36px, không phải 44px như tài liệu quyết
  định ban đầu nêu**: CSS hiện tại (`gsms_theme.scss`) đặt nút trạng
  thái `min-height/min-width: 2.25rem` (36px) ở mobile (<768px) và chỉ
  tăng lên 44px ở breakpoint desktop (≥768px) — ngược với mô tả ở
  `giai-doan-2-auth-portal-diem-danh.md` mục 8 ("Nút trạng thái tối
  thiểu 44px... thumb target"). **Đã xác nhận (2026-08-12): giữ nguyên
  như hiện tại** (không sửa) — chấp nhận đánh đổi icon-only 36px ở
  mobile để 4 nút vừa 1 dòng trên màn hẹp.
- **Nav ngang desktop chỉ có 2 mục** (Home/My Classes) — đã xác nhận
  (2026-08-12) sẽ mở rộng cho đối xứng, chi tiết ở mục 10 (mới).
- **Không có thông báo/push realtime** (`bus.bus`) — nằm ở phạm vi
  Giai đoạn 4.
- **Không có dữ liệu demo chính thức** cho môi trường dev mới — hiện
  phải seed tay qua `odoo shell` mỗi lần cần dữ liệu thật để verify.

## 7. Câu hỏi mở để trao đổi mở rộng

> Cập nhật 2026-08-12: câu 1–4 đã có quyết định (xem ghi chú dưới mỗi
> câu, chi tiết ở mục 9/10). Câu 5 vẫn mở.

1. ~~UI cho Thiếu nhi: dùng chung route `/gsms/*` hay tách riêng?~~ →
   **Đã chốt: tách route riêng**, dùng chung 1 route cho cả Thiếu nhi
   và Phụ huynh (mục 9). "Thiếu nhi cần xem gì cụ thể" (điểm danh của
   mình, học bạ khi có G3, lịch buổi...) **vẫn còn mở** — chưa thiết kế
   chi tiết nội dung từng trang.
2. ~~UI cho Phụ huynh: dùng chung với Thiếu nhi hay tách riêng?~~ →
   **Đã chốt: dùng chung với Thiếu nhi** (cùng route ở mục 9).
3. ~~Touch target 36px vs 44px ở mobile — giữ hay sửa?~~ → **Đã chốt:
   giữ nguyên** (mục 6).
4. ~~Có cần thêm mục thứ 3 cho nav ngang desktop không?~~ → **Đã chốt:
   mở rộng cho đối xứng**, thêm 2 mục mới (chưa có spec, hiện màn hình
   "đang phát triển") — chi tiết ở mục 10.
5. Phạm vi mở rộng tiếp theo cho Mobile Portal là gì — theo Giai đoạn
   3 (học bạ) hay có yêu cầu riêng ngoài lịch giai đoạn? **Vẫn mở** —
   2 mục mới ở mục 10 ("Trò chuyện"/"Thảo luận") gợi ý có thể có phạm
   vi ngoài lịch giai đoạn hiện tại, chưa xác nhận.

## 8. Mở rộng — Vai trò "Quản trị" (Admin/Cha xứ/Trưởng xứ đoàn) trên Mobile

> **Trạng thái mục này:** Phân tích (2026-08-12) — **chưa code**. Ghi
> lại để trao đổi tiếp trước khi lên kế hoạch triển khai.

### 8.1 Yêu cầu (diễn giải từ người dùng)

- Admin, Cha xứ và Trưởng xứ đoàn — hiện chỉ dùng Odoo Web Client
  backend (`base.group_user`, không có UI mobile) — cần thêm UI Mobile
  để xem/thao tác nhanh, **gộp chung 1 trải nghiệm "Quản trị"** (không
  cần 3 UI riêng cho 3 role).
- Phạm vi: xem **toàn bộ lớp** (không giới hạn "lớp được giao" như
  Teacher), xem **toàn bộ điểm danh**, **tạo điểm danh**, và nói chung
  **"full quyền thao tác"**.
- Thêm chức năng **chuyển đổi 2 chiều**: từ Mobile Portal bật "Chuyển
  sang Backend" để vào Odoo Web Client; từ Backend bật "Chuyển sang
  Mobile" để vào lại `/gsms`.

### 8.2 Đối chiếu với RBAC đã có — phần nào sẵn, phần nào cần code mới

**Tin tốt — phần lớn quyền dữ liệu đã có sẵn từ Giai đoạn 1'/2', không
cần sửa `ir.rule`/access csv**: `ir.rule` cho 3 model điểm danh
(`gsms.session`/`.instance`/`gsms.attendance`, xem
`giai-doan-2-auth-portal-diem-danh.md` mục 3.4) đã nhóm **School
Admin + Cha xứ + Trưởng xứ đoàn** thành 1 nhóm "management" dùng chung
1 domain `[('company_id', 'in', user.company_ids)]` — đúng nghĩa
"toàn bộ lớp/điểm danh trong trường". `ir.model.access.csv` cũng đã
cấp CRUD đầy đủ (1,1,1,1) cho 3 role này trên cả 3 model. Nghĩa là:
nếu 1 user School Admin/Cha xứ/Trưởng xứ đoàn mở đúng URL
`/gsms/classes` hôm nay, họ **đã** thấy toàn bộ lớp trong company của
mình (không phải chỉ lớp được giao) — không cần đổi gì ở tầng dữ liệu
cho phần "xem toàn bộ".

**Việc cần làm thật nằm ở tầng UI/route**, vì 3 chỗ hiện đang giả định
người dùng là Teacher:

1. **Entry point ở `/my`** chỉ hiện card khi `user.teacher_id` có giá
   trị — nhóm Quản trị không có `gsms.teacher` nên không thấy card.
   Nhưng vốn cũng **không áp dụng**: nhóm này có `base.group_user` nên
   `is_user_internal` đưa họ vào thẳng backend `/web` sau đăng nhập,
   không qua `/my` — cần cơ chế "Chuyển sang Mobile" riêng (mục 8.4),
   không dựa vào entry point `/my`.
2. **Trang "Cá nhân"** (`/gsms/account/info`) đọc/ghi
   `request.env.user.teacher_id` — nhóm Quản trị không có field này,
   form Info sẽ hiện trống (không crash, nhưng vô nghĩa).
3. **Nút "+" (quick-attendance)** dùng `get_or_create_for_class_today()`
   với `sudo()` có chủ đích — chỉ cần vì Teacher **không có** quyền
   `create()` trên `gsms.session`/`.instance`. Quản trị **đã có**
   quyền create() thật (không cần sudo) — dùng chung method vẫn chạy
   đúng (sudo không hại), nhưng nên phân biệt người gọi nếu sau này
   cần audit khác nhau theo role.

**Chưa có sẵn — cần trang/luồng mới thật sự:**

- **"Toàn bộ điểm danh"**: Mobile Portal hiện **không có** trang danh
  sách điểm danh dạng phẳng theo ngày/lớp — chỉ có đường xem theo cây
  Lớp → Lịch buổi → Buổi cụ thể (mục 3.3). Cần **1 trang mới**, tương
  đương view Admin backend `gsms_core/views/gsms_attendance_views.xml`
  nhưng render QWeb mobile-friendly, có filter ngày/lớp/trạng thái.
- **Tạo/sửa lịch buổi hằng tuần (`gsms.session`) trên mobile**: Teacher
  hiện chỉ có read (xem Weekly Schedule, mục 3.3), không có form
  tạo/sửa. Quản trị có quyền ghi thật — nếu "full quyền thao tác" gồm
  cả việc này thì cần thêm form tạo/sửa `gsms.session` (khác nút "+"
  quick-attendance — cái đó tạo session ẩn/ad-hoc, không phải lịch
  chính thức xem lại được).
- **Dashboard/nhãn đúng ngữ nghĩa**: dashboard hiện tại nói "My
  Classes"/"Students" theo ngữ cảnh Teacher — cần đổi nhãn (vd. "Toàn
  bộ lớp") khi user là Quản trị, dù số liệu tính ra đã đúng (company
  scope) nhờ `ir.rule` có sẵn.

### 8.3 Vấn đề cần chốt trước khi thiết kế route

- **"3 nhóm vào 1 role Quản trị"** — hiểu là: **không tạo `res.groups`
  mới**, chỉ coi 3 group hiện có (`group_school_admin`/`group_cha_xu`/
  `group_truong_xu_doan`) là 1 khối khi quyết định "user này có phải
  Quản trị Mobile không" (`has_group()` với cả 3 — đúng cách `ir.rule`
  "management" đã làm, khớp CLAUDE.md mục 3.1 tận dụng RBAC có sẵn).
  **Cần xác nhận lại đúng ý này trước khi code.**
- **Super Admin CÓ nằm trong "Quản trị Mobile"** (đã xác nhận
  2026-08-12). Super Admin có `ir.rule` riêng (`[(1,'=',1)]` — thấy MỌI
  company cùng lúc), khác hẳn "management" (theo `company_ids`, 1
  trường) — nếu không giới hạn thêm, "toàn bộ lớp" với Super Admin sẽ
  trộn lẫn lớp của **mọi trường** không phân biệt được. Giải pháp: màn
  "Cá nhân" có thêm **công cụ đổi Company** — xem mục 8.5.
- Tài khoản Quản trị dùng **cùng `res.users`** với backend (đã có
  `base.group_user`) — không cần tạo tài khoản/luồng đăng nhập riêng;
  route `/gsms/*` hiện tại (`auth='user'`) **không chặn** internal
  user, chỉ thiếu entry point + UI đúng ngữ nghĩa.

### 8.4 Chuyển đổi Backend ↔ Mobile

**Chiều Backend → Mobile**: cần 1 điểm bấm trong Odoo Web Client (menu
item hoặc systray icon) dẫn tới `/gsms`. Cần kiểm tra lúc code xem có
tận dụng được cơ chế preview/switch có sẵn của module `website` (built
sẵn khi cài `website`, dùng cho website builder) hay phải tự thêm 1
menu item trỏ `/gsms` trong `gsms_core` (cạnh menu "Attendance" hiện
có, xem `gsms_core/views/gsms_menu_views.xml`) — **chưa quyết định**,
để lúc lên kế hoạch triển khai mới chốt.

**Chiều Mobile → Backend**: thêm 1 link trong navbar dropdown hoặc hub
"Cá nhân" (`gsms_account_menu`) — **chỉ hiện cho user có
`base.group_user`** (check `request.env.user.has_group('base.group_user')`),
trỏ tới route backend chuẩn của Odoo 19. Teacher/Student/Parent (chỉ
`base.group_portal`) sẽ **không** thấy link này — đúng vì họ không có
quyền vào backend.

### 8.5 Đổi Company ở màn "Cá nhân" (cho Super Admin)

- **Vị trí**: thêm vào `/gsms/account` hoặc `/gsms/account/info` — 1
  danh sách/dropdown chọn company trong số `user.company_ids` (field
  chuẩn Odoo, đã có sẵn — không tạo field mới, đúng CLAUDE.md mục
  3.1). **Chỉ hiện khi `len(user.company_ids) > 1`** — School
  Admin/Cha xứ/Trưởng xứ đoàn thường chỉ thuộc 1 company nên sẽ không
  thấy control này, chỉ Super Admin (và tài khoản nào khác được cấp
  nhiều company) mới thấy.
- **Cơ chế**: chọn 1 company → ghi vào `res.users.company_id` (field
  "current company" chuẩn Odoo, ảnh hưởng `request.env.company` ở các
  request sau) — **giống hệt cơ chế company switcher góc phải trên
  backend Odoo gốc**, chỉ đổi vị trí đặt UI sang màn "Cá nhân" mobile
  thay vì góc trên navbar.
- **Vì sao cần code thêm ở tầng route (không chỉ UI)**: `ir.rule` của
  Super Admin là `[(1,'=',1)]` (thấy mọi company cùng lúc, không lọc
  theo `company_id`) — khác với 3 role "management" kia (nơi `ir.rule`
  tự lọc đúng theo `company_ids` của họ, thường chỉ 1 trường). Vì vậy
  các route Mobile hiện có (dashboard/`/gsms/classes`/trang "Toàn bộ
  điểm danh" mục 8.2) cần **tự thêm domain
  `[('company_id', '=', request.env.company.id)]`** khi người dùng là
  Super Admin, để danh sách khớp đúng company đang chọn — nếu không sẽ
  luôn hiện lẫn dữ liệu của mọi trường bất kể đã chọn company nào ở màn
  Cá nhân.

### 8.6 Câu hỏi mở (bổ sung riêng cho mục 8)

1. Trang "Toàn bộ điểm danh" mobile: danh sách phẳng theo ngày (kiểu
   lịch), hay theo cây Lớp → Buổi như hiện tại nhưng bỏ giới hạn "lớp
   được giao"?
2. "Full quyền thao tác" có gồm **tạo/sửa lịch buổi hằng tuần**
   (`gsms.session`) ngay trên mobile không, hay Quản trị vẫn dùng
   backend cho việc cấu hình (ít làm, không cần mobile), chỉ cần mobile
   cho việc **xem nhanh + điểm danh** (làm hàng ngày)?
3. Cơ chế "Chuyển sang Mobile" từ backend: menu item riêng trong
   `gsms_core`, hay tận dụng cơ chế preview/switch có sẵn của module
   `website`?
4. Trang "Cá nhân" cho Quản trị: giữ nguyên form sửa hồ sơ (hiện ghi
   vào `gsms.teacher`, sẽ trống/không áp dụng với nhóm này) hay làm
   phiên bản khác (chỉ avatar/ngôn ngữ trên `res.users`, bỏ phần họ
   tên/SĐT/email) — company switcher (mục 8.5) thêm vào chung màn này
   ở phiên bản nào?
5. Sau khi Super Admin đổi company ở màn "Cá nhân" — có cần redirect
   về `/gsms` (dashboard) ngay để thấy dữ liệu company mới, hay chỉ đổi
   ngầm và áp dụng từ lần điều hướng tiếp theo?

## 9. Quyết định — Route riêng cho Thiếu nhi & Phụ huynh (2026-08-12)

- **Đã chốt**: Thiếu nhi và Phụ huynh **dùng chung 1 route riêng**,
  **không** dùng lại `/gsms/*` (namespace đó giữ nguyên cho Giáo lý
  viên) — khớp với việc UI/dữ liệu Teacher (breadcrumb "My Classes",
  form Account ghi `gsms.teacher`...) không có ý nghĩa với 2 vai trò
  này.
- **Tên route đề xuất**: `/student/*` (vd. `/student`, `/student/...`)
  — tên chính xác (và có tách `/parent/*` riêng hay không dù dùng
  chung UI) **chốt lúc lên kế hoạch triển khai**, chưa quyết định ở
  đây.
- **Còn để mở** (chưa trả lời ở lần trao đổi này — xem mục 7 câu 1):
  nội dung cụ thể từng trang cho Thiếu nhi/Phụ huynh (xem điểm danh
  của mình/con em, lịch buổi, học bạ khi có G3...), có cần entry point
  riêng ở `/my` (tương tự card "My Classes" của Teacher) hay không.
- **Gợi ý kỹ thuật (chưa chốt, nêu để tham khảo)**: vì Thiếu nhi/Phụ
  huynh đều chỉ có quyền *đọc* dữ liệu của mình/con em (theo `ir.rule`
  đã có từ Giai đoạn 1', xem `giai-doan-1-core-admin.md` mục RBAC),
  route mới này gần như chỉ cần render read-only — không cần các cơ
  chế `sudo()`/ghi dữ liệu như Teacher (mục 2).

## 10. Quyết định — Nav đối xứng cho Giáo lý viên: "Trò chuyện" + "Thảo luận" + "Học bạ" (2026-08-12)

### 10.1 Yêu cầu (nguyên văn diễn giải)

Trả lời cho mục 7 câu 4 (nav ngang desktop bất đối xứng — 2 mục so với
4 mục ở bottom tab bar mobile): người dùng dự định thêm **2 mục mới**
chưa có spec chi tiết (**"Trò chuyện"**, **"Thảo luận"**) để cân đối
2 bên quanh nút "+", cộng thêm **"Học bạ"** (đã biết trước là tính
năng Giai đoạn 3, chưa xây) — tổng cộng nav đối xứng 3 mục bên
trái/3 mục bên phải quanh nút "+":

```
Trò chuyện | Thảo luận | Dashboard   [+]   Lớp của tôi | Học bạ | Cá nhân
```

Với các mục **chưa có thông tin/spec** (Trò chuyện, Thảo luận, Học
bạ), người dùng đồng ý cho hiển thị **màn hình "đang phát triển"**
(placeholder) thay vì chặn/ẩn mục đó — nav vẫn đủ 6 mục ngay từ bây
giờ, nội dung bổ sung sau.

### 10.2 Đối chiếu với nav hiện có (mục 3.7)

| Mục mới | Tương ứng hiện có | Trạng thái |
|---|---|---|
| Home | "Home" (`/gsms`, đã code) | **Đã có, giữ nguyên nhãn "Home"** (đã chốt 2026-08-12 — không đổi tên thành "Dashboard" như đề xuất ban đầu, dù `page_title` của template `gsms_home` là "Dashboard") |
| Lớp của tôi | "My Classes" (`/gsms/classes`, đã code) | **Đã có** — chỉ đổi nhãn tiếng Việt (nếu muốn nav hiện tiếng Việt cứng thay vì qua `.po`; hoặc giữ nguồn tiếng Anh "My Classes" dịch qua `vi.po` như hiện tại — **cần chốt cách nào**, xem mục 10.4) |
| Cá nhân | "Account" (`/gsms/account`, đã code) | **Đã có** — tương tự trên |
| "+" | Nút nổi giữa (`/gsms/quick-attendance`, đã code) | **Đã có**, không đổi |
| **Trò chuyện** | — | **Mới — đã có mô tả (2026-08-12), chưa code**: kênh nhắn tin cá nhân (1-1) + tạo nhóm chat, **giữa mọi người với nhau**, kể cả **liên xứ** (không giới hạn trong 1 company/trường) — xem phân tích kiến trúc bên dưới |
| **Thảo luận** | — | **Mới — đã có mô tả (2026-08-12), chưa code**: dạng Post/Page/Group giống Facebook, mục tiêu xây dựng **cộng đồng người dùng hệ thống**, tương tác thường xuyên — cũng có tính chất liên xứ (xây cộng đồng), khác "Trò chuyện" ở việc là nội dung công khai/bán công khai (đăng-xem-tương tác) thay vì nhắn tin riêng |
| **Học bạ** | — | **Mới, chưa có spec chi tiết cho mobile** — đã biết thuộc Giai đoạn 3 (`docs/giai-doan-3-diem-hoc-ba.md`, hiện **Dự thảo**, chưa code model `gsms.grade`/`gsms.conduct`/`gsms.report.card`) |

**Về nav ngang desktop** (mục 3.7 nói "chỉ 2 mục Home/My Classes,
không có tương đương +"): với 6 mục mới, desktop **không có FAB** (đã
chốt ở `giai-doan-2-auth-portal-diem-danh.md` mục 9.4 — "+" chỉ ở
mobile) nên desktop sẽ là 1 dòng 6 mục ngang, không chia 3+3 quanh gì
cả — chỉ bottom tab bar mobile mới cần bố cục 3+FAB+3 để giữ nút "+"
ở giữa.

**Lưu ý kiến trúc quan trọng — "Trò chuyện"/"Thảo luận" phá vỡ giả
định multi-tenant hiện tại**: toàn bộ hệ thống hiện nay cô lập dữ liệu
theo `company_id` (1 giáo xứ/trường = 1 company, `ir.rule` luôn lọc
theo `user.company_ids` — xem CLAUDE.md mục 3.2 "mọi model nghiệp vụ
có `company_id`"). "Nhắn tin/tạo nhóm **liên xứ**" và "xây cộng đồng
người dùng hệ thống" (mục 10.1) đều **cố ý vượt ra ngoài 1 company** —
sẽ là **ngoại lệ có chủ đích đầu tiên** trong toàn hệ thống đối với
nguyên tắc cô lập company, đúng vì bản chất 2 tính năng này là "kết
nối với bên ngoài".

**Đã chốt (2026-08-12): dời việc thiết kế/triển khai "Trò chuyện" và
"Thảo luận" sang giai đoạn sau** — lần trao đổi này chỉ **ghi nhận ý
tưởng** (mô tả ở mục 10.2) để không quên, **chưa cần thiết kế mô hình
dữ liệu/`ir.rule`/phạm vi "liên xứ" cụ thể ngay**. Ở giai đoạn hiện
tại, 2 mục này trên nav chỉ dẫn tới màn hình placeholder (mục 10.3).

### 10.3 Màn hình "đang phát triển" (placeholder)

Áp dụng cho "Trò chuyện", "Thảo luận", "Học bạ" — vào được từ nav
(không ẩn/disable mục nav), tái dùng `gsms_portal.layout` như các
trang khác (nhất quán navbar/nav/tab bar dù nội dung chưa có).

**Đã chốt nội dung (2026-08-12): chỉ gồm text mô tả ngắn + hình ảnh
minh hoạ** cho từng mục — không có mốc thời gian ra mắt, không có
form "đăng ký nhận thông báo". Text mô tả dựng từ thông tin đã có ở
mục 10.2:
- **Trò chuyện**: nhắn tin cá nhân + tạo nhóm chat, kể cả liên xứ.
- **Thảo luận**: xây cộng đồng người dùng hệ thống, dạng Post/
  Page/Group.
- **Học bạ**: điểm môn/hạnh kiểm/nhận xét giáo lý viên — theo
  `docs/giai-doan-3-diem-hoc-ba.md` (hiện Dự thảo).

Hình ảnh minh hoạ cụ thể (icon lớn/illustration riêng theo từng mục
hay 1 ảnh minh hoạ chung kiểu "coming soon") — **chưa chọn**, để lúc
lên kế hoạch triển khai.

### 10.4 Câu hỏi mở (bổ sung riêng cho mục 10)

> Cập nhật 2026-08-12: câu 1–2 (bản gốc) đã có quyết định, xem ghi chú
> dưới mỗi câu. Câu 3 tách thành các câu hỏi cụ thể hơn ở dưới.

1. ~~Nhãn nav hiển thị tiếng Việt cứng hay theo `.po`?~~ → **Đã chốt:
   vẫn theo cơ chế `.po`** (nguồn tiếng Anh, dịch chuẩn) — tên tiếng
   Việt trong yêu cầu ban đầu chỉ là mô tả ý nghĩa, không phải chỉ định
   hardcode. **Nhãn nguồn giữ nguyên "Home"** (đã chốt 2026-08-12,
   không đổi thành "Dashboard").
2. ~~"Trò chuyện" và "Thảo luận" khác nhau ở điểm gì?~~ → **Đã có mô
   tả** (mục 10.2): Trò chuyện = nhắn tin cá nhân/nhóm (liên xứ);
   Thảo luận = cộng đồng dạng Post/Page/Group (liên xứ). **Đã chốt
   (2026-08-12): dời thiết kế/triển khai chi tiết sang giai đoạn sau**
   — lần này chỉ ghi nhận ý tưởng, không thiết kế mô hình dữ liệu/
   `ir.rule`/phạm vi "liên xứ" ngay.
3. ~~Placeholder gồm nội dung gì?~~ → **Đã chốt: chỉ text mô tả +
   hình ảnh minh hoạ** (mục 10.3) — không mốc thời gian, không form
   đăng ký nhận thông báo.
4. ~~Placeholder có cần hiển thị khác nhau theo vai trò không?~~ →
   **Đã chốt (2026-08-12): hiển thị giống nhau cho mọi vai trò** —
   Giáo lý viên/Thiếu nhi/Phụ huynh/Quản trị đều thấy cùng 1 nội dung
   placeholder cho "Trò chuyện"/"Thảo luận"/"Học bạ" (không cần biến
   thể theo role).
5. ~~Phạm vi cô lập company cho "Trò chuyện"/"Thảo luận" — liên xứ
   nghĩa là toàn hệ thống hay theo cấu hình?~~ → **Không cần trả lời
   ở giai đoạn này** (đã dời sang giai đoạn sau, xem câu 2) — giữ lại
   câu hỏi này làm ghi chú cho lúc thiết kế chi tiết sau.
