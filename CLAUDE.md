# CLAUDE.md

Quy tắc làm việc cho Claude Code (và các AI agent khác) khi code trong dự án
**Galilee — Hệ thống Quản lý Trường Giáo lý (GSMS)**, xây trên nền
**Odoo 19 Community** (xem [README.md](README.md),
[docs/PROJECT_OVERVIEW.md](docs/PROJECT_OVERVIEW.md) — tổng quan
nghiệp vụ + kiến trúc + quy trình triển khai; kế hoạch từng giai đoạn
kỹ thuật ở `docs/giai-doan-*.md`, chi tiết riêng từng module ở
`gsms_core/README.md`/`gsms_portal/README.md`). File này tự động được
nạp mỗi khi bắt đầu phiên làm việc trong repo — coi đây là "role" mặc
định phải tuân theo.

## 1. Ngôn ngữ

- **Tiếng Việt là ngôn ngữ chính** cho: giao tiếp với người dùng, tài liệu
  (`*.md` ở gốc repo, hoặc `docs/*.md` nếu tạo thêm sau này), file plan,
  commit message.
- **Code bằng tiếng Anh, dịch UI sang tiếng Việt qua i18n**: toàn bộ code
  nguồn (tên model/field/method, logic, cấu hình XML...) viết bằng tiếng
  Anh; mọi chuỗi hiển thị cho người dùng cuối (label, help, thông báo
  lỗi...) viết bằng tiếng Anh làm ngôn ngữ nguồn rồi dịch sang tiếng Việt
  qua cơ chế i18n chuẩn — không hardcode chuỗi tiếng Việt trong code
  Python/XML/JS.
- Tên model/field/method/route/file/permission/group Odoo vẫn đặt bằng
  **tiếng Anh** theo quy ước code thông thường (vd. `gsms.report.card`,
  `state`, `action_approve`) — không dịch tên kỹ thuật sang tiếng Việt.
- **Label, help text, message lỗi hiển thị cho người dùng cuối** (Admin
  và Portal — cả hai đều là Odoo Web Client/Website) viết bằng **tiếng
  Anh làm ngôn ngữ nguồn** (source string), dùng cơ chế dịch chuẩn: viết
  `string=`, `help=` trên field/view, thông báo lỗi qua `_("...")` bằng
  tiếng Anh (Python) hoặc QWeb dịch tự động theo ngôn ngữ user, cung cấp
  file dịch `i18n/vi.po` — không hardcode tiếng Việt trong code
  Python/XML/JS.
- Comment trong code: chỉ viết khi cần giải thích lý do (why) không rõ
  ràng từ code, và viết bằng tiếng Việt.

## 2. Kiến trúc

- **Nền tảng**: Odoo 19 Community, **2 module**:
  - `gsms_core/` — data model nghiệp vụ GSMS (`gsms.*`), Admin
    views/menu, security (`res.groups`/`ir.model.access.csv`/`ir.rule`).
  - `gsms_portal/` — **website controller + QWeb template** cho Teacher
    (`depends: ['gsms_core', 'website']`). Tách riêng để `gsms_core` chỉ
    còn data model/Admin (xem `gsms_portal/README.md`).
  - Cả hai nằm trong thư mục con `gsms_core/`/`gsms_portal/` của repo
    `gsms-erp/` (xem `README.md` mục 4 — lý do tách repo chứa/module
    con: tên thư mục module Odoo phải là Python identifier hợp lệ,
    không chứa `-`).
- **Admin** (Super Admin, School Admin, Cha xứ, Trưởng xứ đoàn): dùng
  thẳng **Odoo Web Client gốc** (list/form/search/kanban tự sinh từ
  model) — không code React riêng cho Admin.
- **Giáo lý viên (Teacher) — ngoại lệ, dùng song song 2 kênh** (từ
  2026-08-29, xem `docs/giai-doan-12-teacher-backend-access.md`, đảo
  ngược 1 phần quyết định 2026-08-11 bên dưới): Teacher vừa dùng
  **Odoo Web Client gốc** (máy tính — nhập điểm/điểm danh hàng loạt,
  báo cáo lọc/nhóm/export có sẵn của Odoo, menu bị giới hạn chỉ còn
  phạm vi nghiệp vụ của mình) vừa dùng **Portal** (điện thoại — xem bên
  dưới). Đăng nhập mặc định vẫn vào Portal; có link "Chuyển sang giao
  diện quản lý" trong Portal để mở backend khi cần.
- **Portal** (Thiếu nhi, Phụ huynh — mobile-first; Giáo lý viên cũng
  dùng cho điện thoại, xem trên): dựng trên **Website Odoo** (chốt
  2026-08-11, thay hẳn hướng Portal React/REST cũ — xem
  `docs/giai-doan-2-auth-portal-diem-danh.md` mục 1): website
  controller (`website=True, auth='user'`) + QWeb template riêng trong
  `gsms_portal/controllers/`/`gsms_portal/views/`, đăng nhập qua
  `/web/login` chuẩn của Odoo (session web, **không** dùng API key/
  Bearer/JWT — Thiếu nhi/Phụ huynh tự động redirect `/my`, không vào
  được backend `/web`; xem `docs/giai-doan-0-spike.md` Phase B và
  `docs/giai-doan-2-auth-portal-diem-danh.md` mục 2). Tương tác không
  reload dùng `Interaction` (`@web/public/interaction`, pattern JS
  frontend hiện tại của Odoo 19) gọi route `type='jsonrpc'`.
- **Group cơ bản theo đối tượng dùng** (chốt 2026-08-11, sửa đổi
  2026-08-29 riêng cho Teacher — xem `docs/giai-doan-1-core-admin.md`
  mục 10 và `docs/giai-doan-12-teacher-backend-access.md`): role Admin
  (super_admin/school_admin/cha_xu/truong_xu_doan) **và Teacher** có
  `implied_ids` trỏ `base.group_user` (Internal User — vào được Odoo
  Web Client); role Portal thuần (student/parent) có `implied_ids` trỏ
  `base.group_portal` (Portal User), **không phải** `base.group_user` —
  role Portal thuần không được vào thẳng Odoo Web Client, chỉ qua
  website controller `gsms_portal` (session web, không phải API
  key/Bearer). Áp dụng nguyên tắc "role Portal → base.group_portal" cho
  mọi group Portal tạo mới ở giai đoạn sau (vd. khi có thêm role Portal
  khác), trừ khi có quyết định ngoại lệ tương tự Teacher được ghi rõ ở
  đây.
- **Multi-tenant qua `res.company`** (multi-company native của Odoo):
  mỗi giáo xứ/trường = 1 company; không tự tạo model `school`/field
  `school_id` thủ công.
- **RBAC qua `res.groups` + `ir.model.access.csv` + `ir.rule`**: vai trò
  là group Odoo, không tự tạo bảng Role/Permission riêng.
- Code cũ (`backend/` FastAPI, `apps/admin`, `apps/portal`, `packages/`
  nếu tồn tại ở nơi khác) **giữ nguyên, không đụng tới** trừ khi được yêu
  cầu rõ ràng — xem `docs/PROJECT_OVERVIEW.md` mục 7.

## 3. Nguyên tắc bắt buộc khi code module Odoo

Vi phạm bất kỳ điều nào dưới đây coi là bug/thiết kế sai, không phải style.

### 3.1 Tận dụng tối đa Odoo base/CE có sẵn — ưu tiên hàng đầu

**Trước khi tạo model, field, hoặc viết logic mới, bắt buộc phải kiểm tra
Odoo base/CE đã có cơ chế tương đương chưa** và ưu tiên kế thừa
(`_inherit`/mixin) thay vì tự viết lại. Bảng tra nhanh (không đoán thêm
ngoài bảng này — nếu gặp nhu cầu chưa có trong bảng, hỏi lại trước khi
tự quyết định tạo model mới hay tận dụng cái khác):

| Nhu cầu nghiệp vụ | Dùng Odoo base có sẵn | Ghi chú |
|---|---|---|
| School (giáo xứ/trường) | `res.company` | Multi-company, tự có `company_id` + `ir.rule` mặc định trên mọi model có field này |
| Tài khoản đăng nhập | `res.users` | Kế thừa (`_inherit`), thêm field liên kết `student_id`/`teacher_id` |
| Vai trò & phân quyền | `res.groups`, `ir.model.access.csv`, `ir.rule` | Không tạo bảng Role/Permission riêng; permission dạng CRUD map 1-1 sang access right theo model |
| Mã số tự sinh (MSHS...) | `ir.sequence` | Không tự viết bộ đếm; cấu hình theo `company_id` nếu mã cần riêng theo trường |
| Lịch buổi học hằng tuần + buổi thực tế theo ngày | Đánh giá `calendar.recurrence`/`calendar.event` trước khi tự viết `gsms.session`/`gsms.session.instance` | Cơ chế recurrence sinh event thực của Odoo gần khớp "Session (lặp lại) → SessionInstance (buổi thực)" — verify ở Giai đoạn 0 xem có khớp nghiệp vụ điểm danh không trước khi quyết định |
| Chatter, lịch sử thay đổi, follower | Mixin `mail.thread` | Kế thừa vào model nghiệp vụ thay vì tự viết audit log |
| Nhắc việc / luồng duyệt (duyệt học bạ...) | Mixin `mail.activity.mixin` | Dùng cho Cha xứ/Trưởng xứ đoàn duyệt học bạ thay vì tự viết bảng activity |
| Thông báo realtime | `bus.bus` | Thay Redis + WebSocket tự dựng (đã chốt ở `docs/giai-doan-4-thong-bao.md`) |
| Import Excel hàng loạt | Wizard import chuẩn (`base_import`) có sẵn trên mọi list view | Chỉ customize wizard khi có nghiệp vụ đặc thù bắt buộc (vd. tự sinh MSHS khi import) |
| Xuất báo cáo Excel/PDF | Export xlsx mặc định trên list view + QWeb report (`ir.actions.report`) | Không tự viết bằng thư viện ngoài (ReportLab...) trừ khi QWeb không đáp ứng được layout học bạ |
| Lưu file đính kèm | `ir.attachment` | Không tự dựng MinIO trừ khi có lý do cụ thể (dung lượng lớn, CDN...) — nêu rõ lý do và hỏi trước khi thêm storage ngoài |
| Học phí (mở rộng G6+) | `account`/invoicing + `product` | Đánh giá lại khi tới giai đoạn này, không tự viết billing |

- **Chỉ tạo model `gsms.*` mới khi thật sự không có tương đương trong
  Odoo CE** (đã loại phương án dùng module giáo dục thứ 3 như
  OpenEduCat — xem phân tích ở `docs/PROJECT_OVERVIEW.md` mục 5.1):
  `gsms.level`,
  `gsms.class`, `gsms.subject`, `gsms.academic.year`, `gsms.term`,
  `gsms.student`, `gsms.teacher` (độc lập, **không** kế thừa
  `res.partner` — tránh field không liên quan như địa chỉ hóa đơn/tài
  chính), `gsms.enrollment`, `gsms.grade`, `gsms.conduct`,
  `gsms.report.card`. Các model mới này vẫn nên kế thừa mixin chuẩn
  (`mail.thread`, `mail.activity.mixin`) khi phù hợp thay vì tự viết lại
  cơ chế đã có.
- Nếu chưa chắc Odoo base đã đáp ứng nhu cầu hay chưa, phải nêu rõ đã
  kiểm tra ở đâu và hỏi lại trước khi tự quyết định — không đoán (mục 9).

### 3.2 Các nguyên tắc khác

- **Permission dạng hành động đặc biệt** (`report_card.approve`,
  `role.assign`...) **không tự động qua `ir.model.access.csv`** — phải
  code tay kiểm tra `self.env.user.has_group('gsms_core.group_xxx')`
  trong method tương ứng, tương tự tinh thần `require_perm()` cũ nhưng
  viết tay cho từng action đặc biệt.
- **Scope theo `ir.rule`**: domain lọc dữ liệu theo vai trò (vd. teacher
  chỉ thấy lớp được giao: `[('teacher_id.user_id', '=', user.id)]`) khai
  báo qua `ir.rule`, không tự ý bỏ qua hay lọc thủ công trong code khi đã
  có rule tương ứng.
- **Buổi học, không phải tiết học**: điểm danh gắn với buổi thực tế theo
  ngày (session instance / calendar event thực), không gắn trực tiếp vào
  lịch tuần lặp lại.
- **Lỗi chuẩn**: dùng exception chuẩn Odoo (`odoo.exceptions.UserError`,
  `ValidationError`...) với message tiếng Anh viết qua `_()` (tận dụng cơ
  chế dịch `.po` của Odoo) — không hardcode message tiếng Việt trong code
  Python.
- Mọi model nghiệp vụ có `company_id` để tận dụng multi-company mặc định;
  không tự thêm field `school_id` thủ công song song.
- **Mọi file `.py` phải bắt đầu bằng dòng `# -*- coding: utf-8 -*-`** (dòng
  đầu tiên, trước các import/`__future__`) để đảm bảo đọc/ghi UTF-8 rõ ràng
  trên mọi môi trường — không bỏ qua kể cả khi file không chứa ký tự đặc
  biệt.

## 4. Style & UI

- **Admin**: dùng view chuẩn Odoo (list/form/search/kanban) theo pattern
  desktop-first sẵn có của Odoo Web Client — không tự chế UI riêng, không
  code React cho Admin.
- **Portal** (Website Odoo, mobile-first): trước khi tạo trang/template
  mới, xem lại theme/design token đã có ở
  `gsms_portal/static/src/scss/gsms_theme.scss` và các template trong
  `gsms_portal/views/gsms_website_templates.xml` để tái sử dụng
  layout/class đã có (`o_gsms_card`, `o_gsms_btn`...), tránh tự sáng tạo
  style mới cho từng trang — xem
  `docs/giai-doan-2-auth-portal-diem-danh.md` mục 1.1 (design system
  tham khảo theme "X-Math", `docs/image/`).

## 5. Responsive

- **Admin**: kế thừa responsive mặc định của Odoo Web Client (đã hỗ trợ
  Desktop/Tablet), không cần tự làm lại.
- **Portal**: **mobile-first** — thiết kế cho 375px trước (tap-to-save
  không reload), sau đó mở rộng lên Tablet/Desktop. Dùng CSS media query
  trong `gsms_theme.scss` (Bootstrap 5 có sẵn trong `web.assets_frontend`
  làm nền, không thêm framework CSS mới), kiểm tra cả kích thước nhỏ
  nhất (< 400px) và lớn nhất (≥ 1024px) — không tràn ngang (overflow-x).

## 6. Quy trình làm việc — Plan trước, verify sau

1. **Trước khi code** bất kỳ tính năng/model/module nào (trừ sửa lỗi nhỏ
   1 dòng hoặc thay đổi hiển nhiên không cần bàn): nếu tính năng thuộc
   1 giai đoạn kỹ thuật cụ thể (G0→G5', xem `docs/PROJECT_OVERVIEW.md`
   mục 7), viết/cập nhật trực tiếp vào file `docs/giai-doan-*.md` tương
   ứng — **không tạo file plan mới trùng lặp**. Nếu là thay đổi lớn
   không thuộc giai đoạn nào (vd. đổi cấu trúc module), tạo **file plan
   riêng** (đặt trong `docs/`, xem `docs/giai-doan-1-core-admin.md` làm
   mẫu cấu trúc) gồm: Context, Phạm vi thay đổi, các bước cụ thể, phần
   Kiểm thử — sau khi triển khai xong, gom kết quả vào file giai đoạn
   liên quan hoặc `README.md` của module bị ảnh hưởng, rồi hỏi người
   dùng trước khi xóa file plan tạm (mục 8).
2. File giai đoạn/plan bắt đầu bằng dòng trạng thái, ví dụ:
   ```
   > **Trạng thái:** Dự thảo / Đang triển khai / Đã triển khai
   ```
3. **Sau khi code xong**, trước khi báo thành công với người dùng:
   - **Verify lại** theo đúng checklist/kiểm thử đã ghi trong file giai
     đoạn/plan (chạy lint/test liên quan, hoặc tự kiểm tra bằng tay
     trên Odoo/Portal nếu cần).
   - **Cập nhật trạng thái** thành `Đã triển khai`, ghi chú ngắn nếu có
     sai khác so với kế hoạch ban đầu.
4. Không báo "hoàn thành"/"đã xong" với người dùng nếu chưa verify và
   chưa cập nhật trạng thái plan.

## 7. Kiểm thử liên quan

- Module Odoo (`gsms_core`, `gsms_portal`): viết test kế thừa
  `odoo.tests.common.TransactionCase`/`HttpCase`. Lệnh chạy test (docker
  stack trong `docker/`):
  ```
  docker compose -f docker/docker-compose.yml stop gsms-odoo
  docker compose -f docker/docker-compose.yml run --rm gsms-odoo odoo -d gsms-dev -i gsms_portal -u gsms_core,gsms_portal --test-enable --stop-after-init
  docker rm -f gsms-odoo; docker compose -f docker/docker-compose.yml up -d gsms-odoo
  ```
  (`-i gsms_portal` chỉ cần lần đầu cài mới; các lần sau chỉ cần `-u
  gsms_core,gsms_portal`).
  (bắt buộc dừng service trước khi `run` để tránh xung đột registry;
  sau khi test xong phải xóa container cũ do `run` để lại rồi `up -d`
  lại). Lưu ý Odoo 19: `res.groups` dùng `privilege_id` (qua
  `res.groups.privilege` + `ir.module.category`) thay cho `category_id`,
  field thành viên là `user_ids` thay cho `users` cũ; `res.users` dùng
  `group_ids` thay cho `groups_id` cũ; cột `name` của `res.groups` giờ là
  JSONB translate. **`_sql_constraints` (list) không còn hoạt động** —
  cảnh báo lúc load module nhưng **âm thầm không tạo constraint** (không
  lỗi rõ ràng, chỉ lộ ra khi test fail); phải dùng
  `_ten_bat_ky = models.Constraint('unique(...)'/'CHECK(...)', "message")`
  gán trực tiếp làm class attribute (xem
  `odoo/addons/base/models/res_company.py`/`res_partner.py` làm mẫu).
- Thay đổi field/model ảnh hưởng dữ liệu đã có phải kèm script migration
  trong `gsms_core/migrations/<version>/` (pre-migrate/post-migrate),
  không dùng Alembic (đó là cơ chế của backend FastAPI cũ).
- Test bắt buộc phải có khi đụng tới: auth (Teacher đăng nhập `/web/login`
  → `/my`, không vào được backend `/web` — HttpCase), RBAC
  (`res.groups`/access rights), scope (`ir.rule`), tenant isolation
  (`company_id`), nghiệp vụ học bạ/điểm danh, import Excel.

## 8. Git & xóa file — luôn xin phép trước

- **Không tự ý chạy lệnh git** (commit, push, force-push, merge, reset,
  checkout đổi nhánh, rm, clean...) khi người dùng chưa cho phép rõ ràng
  trong chính yêu cầu đó. Đã được đồng ý một lần không có nghĩa là được
  phép tự lặp lại cho lần/thay đổi khác — luôn hỏi lại trước mỗi thao
  tác git. Đặc biệt cẩn trọng với các lệnh có thể **mất dữ liệu hoặc ghi
  đè lịch sử** (`push --force`, `reset --hard`, `checkout`/`clean` khi có
  thay đổi chưa commit).
- **Xóa file** (bất kỳ file nào — kể cả file có vẻ trùng lặp, file build
  cũ, file "chắc là không cần nữa"): phải **hỏi xin phép người dùng
  trước**, nêu rõ sẽ xóa file nào và lý do. Không tự động xóa dù thấy
  hợp lý.
- Lý do: tránh mất dữ liệu quan trọng (migration, dữ liệu seed, lịch sử
  git...) do thao tác tự động ngoài ý muốn người dùng — đặc biệt nhạy
  cảm hơn dự án thường vì đây là hệ thống multi-tenant nhiều trường dùng
  chung.

## 9. Nguyên tắc bổ sung — không đoán, không làm quá tay

- **Không đoán, phải hỏi**: khi yêu cầu chưa rõ (thiếu field, chưa rõ
  hành vi mong muốn, có nhiều cách hiểu, hoặc chưa chắc Odoo base đã đáp
  ứng sẵn hay chưa — xem mục 3.1), phải hỏi lại và nêu rõ assumption
  đang định dùng — không tự suy diễn rồi code theo phỏng đoán của mình.
- **Tận dụng Odoo trước, code mới sau**: xem mục 3.1 — đây là nguyên tắc
  bắt buộc, không phải gợi ý; việc tự viết lại cơ chế Odoo đã có sẵn (mà
  không nêu lý do) coi như vi phạm nguyên tắc "không over-engineer".
- **Code ngắn nhất có thể, không over-engineer**: giải pháp đơn giản
  nhất giải quyết đúng yêu cầu hiện tại; không thêm abstraction, config,
  tham số hay lớp trừu tượng cho nhu cầu tương lai chưa có.
- **Chỉ sửa đúng phần cần, không đụng linh tinh**: không tiện tay
  refactor/format lại code không liên quan trong cùng lần sửa, dù thấy
  "tiện" hay "nên sửa luôn". Thay đổi ngoài phạm vi yêu cầu phải hỏi
  trước.
- **Không "làm cho xong"**: mọi task phải có tiêu chí hoàn thành rõ ràng,
  thống nhất với người dùng trước, và có test/kiểm chứng tương ứng (xem
  mục 6, 7) — không báo xong khi chỉ code chạy được mà chưa verify theo
  tiêu chí đó.
