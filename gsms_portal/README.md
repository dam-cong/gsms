# gsms_portal

Module Odoo chứa **Website UI cho Giáo lý viên** (điểm danh, danh sách
lớp, lịch buổi hằng tuần, nhập điểm/hạnh kiểm/học bạ, thông báo realtime).
`depends: ['gsms_core', 'website', 'bus']` — chỉ chứa controller/template,
không có model riêng (dùng model của `gsms_core`).

## Vì sao tách riêng khỏi `gsms_core`

Quyết định 2026-08-11 (giữ nguyên khi đổi hướng sang Website Odoo): Admin
dùng session Odoo Web Client native (không cần controller riêng), còn
Giáo lý viên dùng Website Odoo (không vào được backend `/web` — group
`gsms_core.group_teacher` có `implied_ids` → `base.group_portal`). Tách
riêng để `gsms_core` chỉ còn data model/Admin, `gsms_portal` chỉ còn
controller/QWeb — tránh trộn 2 mối quan tâm khác nhau trong 1 module.

**Lịch sử**: `gsms_portal` từng chứa REST/JSON API + auth API key/Bearer
cho hướng Portal React (đã bỏ hẳn). Từ 2026-08-11
(`docs/giai-doan-2-auth-portal-diem-danh.md`), đổi hẳn sang Website Odoo
(QWeb + website controller), xóa `controllers/auth.py` + REST endpoints.

## Route hiện có

Controller `controllers/gsms_website.py` — toàn bộ `website=True,
auth='user'` (session web chuẩn của Odoo, redirect `/web/login` nếu
chưa đăng nhập):

| Route | Việc |
|---|---|
| `GET /gsms` | Trang chủ Teacher: danh sách lớp được giao |
| `GET /gsms/classes/<class_id>` | Chi tiết lớp: học sinh + link lịch buổi |
| `GET /gsms/classes/<class_id>/sessions` | Lịch buổi hằng tuần + các buổi thực tế (session instance) của lớp |
| `GET /gsms/attendance/<instance_id>` | Màn điểm danh: danh sách học sinh + state |
| `POST /gsms/attendance/<instance_id>/save` (`type='jsonrpc'`) | Ghi state từng dòng attendance (tap-to-save, gọi qua `@web/core/network/rpc`) |
| `GET/POST /gsms/classes/<class_id>/grades[/save]` | Nhập điểm theo môn/học kỳ (Giai đoạn 3') — bảng học sinh x môn, lưu khi rời ô |
| `GET/POST /gsms/classes/<class_id>/conduct[/save]` | Nhập hạnh kiểm theo học kỳ (Giai đoạn 3') — tap-to-save như điểm danh |
| `GET /gsms/classes/<class_id>/report-cards` | Danh sách học bạ của lớp theo năm học hiện tại + nút Submit |
| `POST /gsms/report-cards/<card_id>/submit` (`type='jsonrpc'`) | Nộp học bạ (`draft`/`rejected` → `submitted`) |
| `GET /gsms/notifications` | Danh sách thông báo liên quan tới user hiện tại (cả 3 role Teacher/Student/Parent) |
| `GET /gsms/notifications/new` | Form soạn thông báo — Teacher (chọn `scope` class/custom trong lớp mình dạy) |
| `POST /gsms/notifications/new` | Lưu draft hoặc gửi (`action_send`) thông báo |
| `POST /gsms/notifications/<id>/mark-read` | Đánh dấu đã đọc khi mở thông báo |
| `GET /gsms/notifications/service-worker.js` | Service Worker riêng cho Portal (Web Push) |
| `POST /gsms/notifications/push/vapid` (`type='jsonrpc'`) | Lấy VAPID public key |
| `POST /gsms/notifications/push/register` (`type='jsonrpc'`) | Đăng ký thiết bị push của user Portal hiện tại |
| `GET /gsms/about` | Trang tĩnh "Về chúng tôi" — giới thiệu hệ thống Galilee GSMS + đơn vị phát triển, nội dung đọc từ `ir.config_parameter` qua wizard `gsms.website.config` (backend), hỗ trợ đa ngôn ngữ (Giai đoạn 6') |
| `GET /gsms/legal` | Trang tĩnh "Bản quyền" — bản quyền (năm động qua `fields.Date.context_today()`), phiên bản gsms_core (`ir.module.module.latest_version`, đọc qua `sudo()` vì Portal user không đọc được), email/hotline hỗ trợ — nội dung đọc từ `ir.config_parameter` qua wizard, hỗ trợ đa ngôn ngữ (Giai đoạn 6') |

Entry point cho Teacher: card "My Classes" ở `/my` (kế thừa
`portal.portal_my_home`, chỉ hiện khi `request.env.user.teacher_id`) —
không dùng `website.menu` công khai vì menu đó hiển thị cho mọi
khách/mọi role, không lọc theo `res.groups`.

## Design system

Toàn bộ trang `/gsms/*` dùng theme riêng tham khảo hệ thống "X-Math"
(`docs/image/`, xem `docs/giai-doan-2-auth-portal-diem-danh.md` mục
1.1) — layout riêng `gsms_portal.layout` (kế thừa `web.frontend_layout`
với `no_header`/`no_footer`, **không** dùng `website.layout`/
`portal.portal_layout`), token màu/style ở
`static/src/scss/gsms_theme.scss`. Tap-to-save dùng `Interaction`
(`@web/public/interaction`, pattern JS frontend hiện tại của Odoo 19 —
xem `static/src/js/gsms_attendance.js`).

**Thông báo realtime (Giai đoạn 4')**: tab bar bottom 5 mục (Home /
Sessions / FAB / Notifications / Account) + badge số chưa đọc trên tab
Notifications; soạn/gửi thông báo qua `/gsms/notifications/new`;
realtime khi đang mở tab qua `bus.bus` (event riêng
`gsms.notification/new` — không parse format `mail.message/inbox` của
Discuss); Web Push khi đã tắt tab qua Service Worker riêng
(`static/src/service_worker.js`) + `mail.push.device` — xem
`docs/giai-doan-4-thong-bao.md`.

Mobile-first + hỗ trợ đầy đủ desktop theo `CLAUDE.md` mục 5: ở màn
điểm danh, ≤576px mỗi học sinh là 1 dòng dọc (tên + nhóm nút state
xuống dòng) thay vì bảng ngang.

**"Về chúng tôi" + "Bản quyền" (Giai đoạn 6')**: hub Account
(`/gsms/account`, template `gsms_account_menu`) có 4 mục — Info → About
Us → Copyright → Log out (Log out luôn cuối cùng). Nội dung 2 trang tĩnh
`gsms_about`/`gsms_legal` đọc từ `ir.config_parameter` (giá trị do wizard
`gsms.website.config` ở backend ghi — admin Super Admin chỉnh nội dung
Portal từ Odoo Web Client, không cần touch code). Hỗ trợ đa ngôn ngữ:
`translate=True` trên 4 content fields; wizard ghi base key (en_US) hoặc
lang key (vi_VN, ...); controller `_get_lang_param()` đọc lang key trước,
fallback base key — portal user thấy nội dung đúng theo ngôn ngữ của họ
(xem `docs/giai-doan-6-ve-chung-toi-ban-quyen.md` mục 6.2).

Back button `o_gsms_back_btn` (`fa-arrow-left`, link `/gsms/account`) có
trên 3 trang: `gsms_about`, `gsms_legal`, `gsms_account` — cùng style
`gsms_theme.scss`.

**Dashboard (Giai đoạn 5')**: trang chủ `/gsms` hiển thị 4 thẻ KPI +
biểu đồ Chart.js (attendance donut + conduct bar) + danh sách "Học sinh
cần quan tâm" (≥3 vắngsemester hoặc hạnh kiểm yếu). Route mới
`/gsms/students-of-concern` hiển thị đầy đủ danh sách. Modal FAB mở
rộng thành 2 tab Attendance/Grades — tab Grades cho phép chuyển nhanh
tới trang điểm danh lớp. Chart.js load từ CDN
`cdn.jsdelivr.net/npm/chart.js@4.4.7`, JS Interaction trong
`static/src/js/gsms_dashboard.js`.

Tên đơn vị phát triển "Galilee Business" và email/hotline hỗ trợ là
**placeholder**, đánh dấu TODO trong template — bắt buộc thay bằng giá
trị thật trước khi go-live.

## Chạy test

Tổng: ~239 tests (160 gsms_core + 79 gsms_portal), 0 failed.

```
docker compose -f ../docker/docker-compose.yml stop gsms-odoo
docker compose -f ../docker/docker-compose.yml run --rm gsms-odoo odoo -d gsms-dev -u gsms_core,gsms_portal --test-enable --stop-after-init
docker rm -f gsms-odoo; docker compose -f ../docker/docker-compose.yml up -d gsms-odoo
```
