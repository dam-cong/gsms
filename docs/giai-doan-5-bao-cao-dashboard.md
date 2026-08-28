# Giai đoạn 5' — Báo cáo & Dashboard

> **Trạng thái:** Đợt 1 (Admin) mục 3/5.1/5.3 và Đợt 2 (Portal) đã triển
> khai — 185 tests pass (2026-08-17). **Đính chính (2026-08-18)**: mục
> 5.2 (dashboard mẫu `spreadsheet_dashboard`) trong bản ghi trước **ghi
> nhầm là đã xong** — kiểm tra lại code thực tế thì **chưa được dựng**
> (không có `data/dashboards.xml`/JSON snapshot). Đã quyết định **thay
> hướng khác** (Dashboard code thật, không dùng `spreadsheet_dashboard`
> nữa) — xem mục 13 (đã triển khai 2026-08-19). Mục 14 (bộ lọc tháng +
> fix layout) đã triển khai 2026-08-19/20. **Audit lại toàn bộ (2026-08-23/24,
> mục 15)**: chạy test suite thật xác nhận code khớp đúng doc (không lặp
> lại lỗi "ghi nhầm đã xong"); vá 4/5 test fail thuộc phạm vi Giai đoạn 5
> (1 test còn lại ngoài phạm vi, thuộc tính năng "Về chúng tôi/Bản
> quyền"); bổ sung donut "Conduct Distribution" Portal, huỷ scope line
> chart tuần; bổ sung i18n còn thiếu (`academic_rank`, ngưỡng học lực) và
> **tìm ra nguyên nhân gốc thật của gotcha i18n `.po`** (file `.pot` lỗi
> thời khiến `PoFileReader` âm thầm bỏ qua bản dịch mới — xem mục 15.5).
> **Bổ sung (2026-08-24, mục 16 — Dự thảo, chưa code)**: audit lại
> dashboard Admin theo góc nhìn Hiệu trưởng quản lý trường lớn/phức tạp —
> phát hiện dashboard hiện tại quá sơ sài (không có xu hướng theo thời
> gian, thiếu hẳn biểu đồ học lực dù đã có field `academic_rank` từ chính
> giai đoạn này, không có cảnh báo vận hành, không lọc theo khối/năm học,
> một số số liệu tổng quan bị lẫn nhiều năm học tích luỹ). Đã lên kế
> hoạch thiết kế lại chi tiết, chia Phase 1/2/Backlog — chờ xác nhận 3
> điểm mở ở mục 16.9 trước khi code.

Tài liệu tham khảo: [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) mục 4/6,
`CLAUDE.md` mục 3.1. Phụ thuộc dữ liệu vào Giai đoạn 3'
([giai-doan-3-diem-hoc-ba.md](giai-doan-3-diem-hoc-ba.md) — `gsms.grade`/
`gsms.conduct`/`gsms.report.card`) và Giai đoạn 2'
([giai-doan-2-auth-portal-diem-danh.md](giai-doan-2-auth-portal-diem-danh.md)
— `gsms.attendance`), cả hai đã triển khai xong.

## 1. Bối cảnh — vì sao viết lại kế hoạch

Bản nháp trước (27 dòng) có 2 điểm mơ hồ dễ khiến dev triển khai sai
hướng, đã rà soát lại trước khi code:

1. **"Đánh giá dùng Odoo dashboard/spreadsheet có sẵn (CE)"** — câu này
   dễ hiểu nhầm là Odoo Community có sẵn app "Dashboards"/Spreadsheet
   Dashboard. Ở lần rà soát đầu (2026-08-15) đã kết luận **nhầm** là
   `spreadsheet_dashboard` Enterprise-only — **đính chính ở lần rà soát
   thứ 2 cùng ngày**: đã xác minh trực tiếp trong mã nguồn Odoo 19
   (`odoo/addons/spreadsheet_dashboard/__manifest__.py`:
   `license: LGPL-3`, `installable: True`, `depends: ['spreadsheet']` —
   không phụ thuộc module Enterprise nào; ảnh Docker `odoo:19` dự án
   đang dùng không cài Enterprise nhưng module này vẫn thuộc mã nguồn
   Community gốc) — **Odoo 19 Community thật sự có app "Dashboards"**
   (thẻ KPI + biểu đồ tương tác thật, xem mục 5.2), khác các bản Odoo
   17/18 nơi tính năng này từng là Enterprise-only. Module `board` ("My
   Dashboard" — ghim view list/pivot/graph vào 1 trang cá nhân) **giờ
   `depends: ['spreadsheet_dashboard']`** (không còn độc lập như bản
   17/18) nhưng vẫn cài được bình thường vì cả 2 đều Community. Đã hỏi
   lại người dùng và xác nhận: **dùng kết hợp cả 2** cho Đợt 1 — xem
   mục 5.
2. **"Biểu đồ theo... học lực"** (`PROJECT_OVERVIEW.md` mục 4) — chưa có
   field nào phân loại Giỏi/Khá/Trung bình/Yếu; chỉ có `average_score`
   (Float thô) và `conclusion` (Lên lớp/Xét lại/Ở lại — là **kết luận
   lên lớp**, khác khái niệm học lực). Đã hỏi và người dùng xác nhận
   thêm field phân loại mới (xem mục 3).

Ngoài ra, rà soát lần 2 (2026-08-15) nhìn từ **góc độ người dùng cuối**
(Cha xứ, Trưởng xứ đoàn, Giáo lý viên — không phải góc độ kỹ thuật) phát
hiện kế hoạch Đợt 1 ban đầu tuy đúng kỹ thuật nhưng còn **thụ động**: mọi
thứ đều ở dạng "Admin tự vào pivot/graph mà xem" — người dùng thực tế
(đặc biệt Cha xứ, thường không rành thao tác Odoo) cần được **dẫn thẳng
đến việc cần làm** thay vì phải tự khám phá. Đã bổ sung 3 nhóm tính năng
cụ thể theo góc nhìn này (đã hỏi và chốt với người dùng): dashboard mẫu
dựng sẵn thay vì để tự cấu hình (mục 5.2), lối vào riêng nổi bật cho
"học bạ chờ duyệt" (mục 5.3), danh sách "học sinh cần quan tâm" cho Giáo
lý viên (mục 8).

## 2. Phạm vi đã chốt với người dùng (2026-08-15)

1. Thêm field phân loại **học lực** mới trên `gsms.report.card` (mục 3).
2. Dashboard Portal (Giáo lý viên/Thiếu nhi) dùng **biểu đồ tương tác
   thật** — thêm thư viện **Chart.js** (~60KB, nhẹ hơn Apache ECharts đã
   cân nhắc ở bản nháp đầu) vào `web.assets_frontend`.
3. Triển khai theo 2 đợt tách biệt: **Đợt 1 = Admin** (tận dụng 100%
   Odoo có sẵn: pivot/graph view + module `board` **và** app "Dashboards"
   (`spreadsheet_dashboard`, mục 5.2), không đụng Portal) — kế hoạch chi
   tiết đầy đủ ở mục 11, sẵn sàng code ngay. **Đợt 2 = Dashboard Portal**
   (Chart.js) — lập kế hoạch chi tiết riêng **sau khi Đợt 1 xong** (chưa
   chốt route/UI cụ thể, xem mục 8).
4. **Học bạ chờ duyệt** nổi bật cho **cả Cha xứ và Trưởng xứ đoàn**:
   dùng cả cơ chế Odoo có sẵn (Activities/chuông thông báo, miễn phí) và
   thêm 1 menu riêng "Học bạ cần duyệt" (mục 5.3).
5. Dashboard Đợt 1 **dựng sẵn vài tile/dashboard mẫu cơ bản** khi cài đặt
   (không để Admin/Cha xứ phải tự cấu hình từ đầu) — mục 5.
6. Đợt 2 (Portal, Giáo lý viên) bổ sung danh sách **"Học sinh cần quan
   tâm"** (mục 8) — tiêu chí: vắng ≥ 3 buổi/học kỳ HOẶC hạnh kiểm gần
   nhất là Yếu.

## 3. Model thay đổi

### 3.1 `gsms.attendance` — field `is_present` (Integer 0/1, stored)

- Lý do kỹ thuật: pivot/graph view của Odoo tính "measure" (đo lường)
  bằng `sum`/`avg`/`count` trên field **số, stored** — không có khái
  niệm "tỷ lệ giữa 2 count" trực tiếp. Thêm 1 field số 0/1 rồi dùng
  **`avg(is_present)`** làm measure trong pivot chính là "% chuyên cần"
  — mẹo chuẩn của Odoo, không cần code tính tỷ lệ thủ công.
- `is_present = fields.Integer(compute='_compute_is_present', store=True)`,
  `@api.depends('state')` — `1` nếu `state == 'present'`, ngược lại `0`
  (**đã xác nhận với người dùng 2026-08-15** — chỉ tính đúng "Có mặt";
  `late`/`excused`/`early_leave` đều tính `0`, không tính nửa điểm).
  `state` vẫn giữ nguyên để lọc/group theo từng loại (vắng/muộn/phép)
  riêng trong pivot khi cần.
- `store=True` + `@api.depends('state')` là dependency **cùng bản ghi**
  (không phải cross-model như `average_score`) nên tự động recompute
  đúng chuẩn, không cần cơ chế đặc biệt.

### 3.2 `gsms.report.card` — field `academic_rank` (Selection, stored)

- **Đã xác nhận với người dùng (2026-08-15): ngưỡng phân loại KHÔNG
  hard-code — mỗi trường (`res.company`) tự cấu hình ngưỡng riêng**
  (đúng tinh thần multi-tenant qua `res.company` đã dùng xuyên suốt dự
  án — không tự tạo model cấu hình riêng).
- Thêm 3 field Float mới trên `res.company` (kế thừa `_inherit =
  'res.company'`, cùng cách `gsms_core` đã mở rộng `res.partner`/
  `res.users`):
  - `gsms_rank_excellent_min` (Ngưỡng Giỏi, default `8.0`)
  - `gsms_rank_good_min` (Ngưỡng Khá, default `6.5`)
  - `gsms_rank_average_min` (Ngưỡng Trung bình, default `5.0`) — dưới
    ngưỡng này là Yếu (không cần field riêng cho Yếu).
  - Constraint (`@api.constrains`): bắt buộc
    `excellent_min > good_min > average_min > 0`, tránh School Admin
    cấu hình sai thứ tự gây phân loại vô nghĩa.
  - Giá trị default (8/6.5/5) dùng đúng ngưỡng phổ thông VN đã đề xuất
    ban đầu — trường nào không tự cấu hình vẫn có hành vi hợp lý ngay
    khi cài đặt.
- **UI cấu hình**: thêm vào `res.config.settings` (Settings app, mục
  cấu hình theo `company_id` hiện tại — đây là lần đầu `gsms_core` mở
  rộng `res.config.settings`, cần kiểm tra lúc code xem module đã có sẵn
  gì ở đây chưa) — School Admin tự chỉnh 3 ngưỡng theo quy định thực tế
  của giáo xứ mình, không cần Super Admin/dev can thiệp code.
- `academic_rank` Selection (`excellent`/`good`/`average`/`weak` = Giỏi/
  Khá/Trung bình/Yếu), `_compute_academic_rank()` đọc
  `self.company_id.gsms_rank_*` (không đọc field cứng) để so sánh với
  `average_score`.
- **Vấn đề kỹ thuật cần xử lý**: `average_score` hiện tại (Giai đoạn 3')
  là computed **không lưu** (`store=False`), tính qua `search()` sang
  `gsms.grade` mỗi lần đọc — cố ý, vì không có field quan hệ ngược từ
  `gsms.grade`/`gsms.conduct` về `gsms.report.card` (xem lý do ở
  `giai-doan-3-diem-hoc-ba.md` mục 1). Muốn `academic_rank` `store=True`
  (bắt buộc để dùng làm group-by/measure trong pivot — Odoo không
  group-by hiệu quả trên field non-stored) mà vẫn đúng dữ liệu, **không**
  nên chỉ khai `@api.depends('average_score')` suông vì Odoo không
  track được khi nào 1 `gsms.grade` đổi điểm để tự invalidate/recompute
  `academic_rank` của report card tương ứng (không có quan hệ DB để lần
  ngược).
- **Giải pháp đề xuất** (đơn giản, không sửa `gsms.grade`/không thêm
  quan hệ ngược mới — tránh động vào code Giai đoạn 3' đã xong/đã test):
  chỉ recompute `academic_rank` (gọi lại logic tính, ghi đè field
  stored) tại **đúng các mốc nghiệp vụ đã có sẵn** thay vì tự động theo
  mọi thay đổi điểm:
  1. `get_or_create()` — lúc tạo học bạ mới.
  2. `action_submit()` — giáo lý viên nộp học bạ (chốt điểm tại thời
     điểm nộp).
  3. `action_approve()` — Cha xứ/Trưởng xứ đoàn duyệt (chốt lần cuối,
     cùng thời điểm `write()` hiện tại đã khoá các field khác).
  4. Nút "Recompute" thủ công trên list/form Admin (an toàn — dùng khi
     Admin sửa điểm trực tiếp sau khi đã duyệt, trường hợp hiếm).
  - Cách này tái dùng đúng các checkpoint đã có (không thêm cơ chế
    invalidate mới), nhất quán với việc `write()` đã khoá dữ liệu học
    bạ ở các mốc `submit`/`approve` — **cần verify lúc code**: nếu tập
    dữ liệu nhỏ (vài nghìn học sinh) thì thử để `average_score`/
    `academic_rank` **non-stored** trước, đo thử tốc độ pivot thật — chỉ
    đổi sang `store=True` + các checkpoint trên nếu non-stored thật sự
    chậm/không group-by được. Không giả định trước khi đo (đúng tinh
    thần `CLAUDE.md` mục 9 — "không đoán").
- Label hiển thị: `string='Học lực'` (dịch qua i18n chuẩn — xem mục 7).

### 3.3 Không thêm model mới

- Đúng tinh thần `CLAUDE.md` mục 3.1/9 — mọi số liệu dashboard còn lại
  ("Tổng học sinh/giáo lý viên/lớp", "điểm danh hôm nay", "học sinh nghỉ
  nhiều", "top lớp chuyên cần") đều suy ra được từ model đã có
  (`gsms.student`/`gsms.teacher`/`gsms.class`/`gsms.attendance`) qua
  pivot/graph + filter/group_by chuẩn — không cần model
  `gsms.dashboard`/`gsms.report` riêng.

## 4. Báo cáo (Excel/PDF)

Rà soát lại: phần lớn yêu cầu "Báo cáo" ở `PROJECT_OVERVIEW.md` mục 4
**đã có sẵn, không cần code thêm** — chỉ cần verify + ghi vào DoD:

| Yêu cầu | Hiện trạng |
|---|---|
| Danh sách (học sinh/giáo lý viên/lớp...) | Export Excel **mặc định** của mọi list view Odoo (nút "Export" trên list) — đã có sẵn từ Giai đoạn 1', không cần code. |
| Điểm | List view `gsms.grade` export Excel sẵn có; theo môn/học kỳ dùng pivot mới (mục 5) + nút "Export all" của pivot view (Odoo có sẵn). |
| Học bạ | QWeb PDF `gsms_report_card_report.xml` đã có từ Giai đoạn 3' (nút Print trên form/list `gsms.report.card`). |
| Chuyên cần | **Không cần report riêng** — pivot view mới trên `gsms.attendance` (mục 5) đã có nút "Export all" xuất Excel đúng bảng đang xem (group theo lớp/học sinh, measure `is_present`) — tận dụng tính năng có sẵn của pivot view thay vì tự viết report. |

→ Việc thật sự cần code ở mục "Báo cáo" chỉ là **thêm pivot view** (mục
5) — không có report/wizard riêng nào mới.

## 5. Dashboard Admin (Đợt 1 — Web Client)

Kết hợp 2 lớp, phục vụ 2 nhu cầu khác nhau: **5.1** (pivot/graph + board)
cho Admin/School Admin cần tự đào sâu số liệu, đổi measure/group-by,
xuất Excel; **5.2** (app "Dashboards" thật, mục 1) cho Cha xứ/Trưởng xứ
đoàn cần **mở app lên là thấy ngay** bức tranh tổng quan, không cần biết
thao tác pivot. **5.3** là lối vào riêng cho việc duyệt học bạ.

### 5.1 Pivot/graph view + `board` — đào sâu số liệu

- Thêm `board` vào `depends` của `gsms_core/__manifest__.py` (tự kéo
  theo `spreadsheet_dashboard` vì `board` giờ phụ thuộc module này — xem
  mục 1).
- Thêm view `pivot` + `graph` (record `ir.ui.view` mới, sửa
  `view_mode` của action hiện có thành `'list,pivot,graph,form'`) cho:
  - `gsms.attendance` — measure `is_present` (đổi tên hiển thị "% Chuyên
    cần" qua context hoặc field `string`), group theo `class_id`/
    `student_id`/`date` → đáp ứng "điểm danh hôm nay" (filter theo
    `date`, đã có filter `group_by_date` sẵn), "học sinh nghỉ nhiều"
    (group theo `student_id`, measure = count với domain
    `state = 'absent'`, hoặc sort theo `is_present` tăng dần), "top lớp
    chuyên cần" (group theo `class_id`, measure `avg(is_present)`, sort
    giảm dần).
  - `gsms.grade` — measure `score` (avg/max/min), group theo
    `class_id`/`subject_id`/`term_id`.
  - `gsms.conduct` — measure count, group theo `state`/`class_id`/
    `term_id` → "biểu đồ hạnh kiểm".
  - `gsms.report.card` — measure count (group theo `academic_rank`) và
    `average_score` (avg, group theo `class_id.level_id` qua field
    related nếu cần thêm, hoặc group trực tiếp `class_id` rồi Admin tự
    đọc theo khối qua tên lớp) → "biểu đồ theo khối, học lực".
- **Không cần ACL/`ir.rule` mới** — pivot/graph chỉ là loại view khác
  trên cùng model, dùng đúng quyền `read` hiện có.

### 5.2 Dashboard mẫu dựng sẵn — **ĐÃ THAY THẾ, xem mục 13**

> **Đính chính (2026-08-18)**: thiết kế `spreadsheet_dashboard` dưới
> đây **không triển khai** — file JSON snapshot mà cách này cần là dữ
> liệu nội bộ của UI Spreadsheet (~56KB, toạ độ ô/style/công thức),
> không thể code sinh ra, bắt buộc thao tác tay qua UI, và bước đó đã
> bị bỏ sót ở lần triển khai Đợt 1. Người dùng đã quyết định **thay
> bằng 1 trang Dashboard code thật** (`gsms.dashboard`, TransientModel)
> — xem thiết kế đầy đủ ở **mục 13**. Giữ lại nội dung dưới đây chỉ để
> tham khảo lịch sử, **không dùng để code**.

- **Đã xác nhận với người dùng (2026-08-15)**: dựng sẵn ít nhất 1
  dashboard mẫu khi cài đặt module, thay vì bắt Cha xứ/School Admin tự
  "Add to Dashboard" từng view — đúng nhu cầu thực tế: người dùng cuối
  (đặc biệt Cha xứ, không rành thao tác Odoo) cần **mở app "Dashboards"
  lên là thấy ngay** số liệu, không phải tự dựng.
- Cơ chế đóng gói (đã xác minh qua ví dụ thật `spreadsheet_dashboard_sale`
  trong mã nguồn Odoo — `data/dashboards.xml` + `data/files/*.json`):
  - 1 record `spreadsheet.dashboard.group` (nhóm hiển thị ở sidebar trái
    của app Dashboards, vd. "Giáo lý" / "GSMS").
  - 1 (hoặc vài) record `spreadsheet.dashboard` — mỗi record trỏ tới 1
    file JSON snapshot spreadsheet (field `spreadsheet_binary_data`,
    `type="base64" file="gsms_core/data/files/xxx.json"`), field
    `group_ids` giới hạn ai xem được (dùng
    `gsms_core.group_cha_xu`/`group_truong_xu_doan`/`group_school_admin`/
    `group_super_admin` — **không** cho Teacher/Student/Parent vì họ
    không có `base.group_user`/không vào được Web Client), `is_published
    = True`.
  - **File JSON không viết tay** — phải **author 1 lần bằng UI Spreadsheet
    có sẵn của Odoo** (tạo pivot/biểu đồ từ dữ liệu `gsms.attendance`/
    `gsms.grade`/`gsms.conduct`/`gsms.report.card` ngay trong app
    Spreadsheet, rồi dùng chức năng "Insert in dashboard"/export snapshot
    có sẵn của Odoo để lấy file JSON) — **cần thực hiện thao tác này thủ
    công lúc code** (không phải viết code Python/XML thuần tuý), tương
    tự cách các module `spreadsheet_dashboard_sale`/`_hr_expense`... đã
    làm.
  - Nội dung dashboard mẫu đề xuất (đủ dùng ngay, không quá tay): thẻ KPI
    Tổng học sinh / Tổng lớp / Tổng giáo lý viên / % chuyên cần hôm nay /
    số học bạ đang chờ duyệt (`state = 'submitted'`); biểu đồ line % chuyên
    cần theo tuần/học kỳ (đo `avg(is_present)`); biểu đồ donut hạnh kiểm
    (group `state`); biểu đồ bar học lực theo lớp (group `class_id`,
    measure count theo `academic_rank`).
  - **Cần verify lúc code**: dữ liệu trong Dashboard có tôn trọng đúng
    `ir.rule` của user xem (Cha xứ chỉ thấy company mình) hay không —
    nếu pivot nguồn của o-spreadsheet chạy qua ORM bình thường của user
    hiện tại (không `sudo()`) thì tự động đúng phạm vi, đúng tinh thần
    mục 6; nếu phát hiện không đúng (vd. dashboard cache chung không phân
    biệt company), phải báo lại trước khi publish thay vì tự sửa bằng
    `sudo()`/domain cứng.

### 5.3 "Học bạ cần duyệt" — lối vào riêng, nổi bật cho Cha xứ và Trưởng xứ đoàn

**Đã xác nhận với người dùng (2026-08-15)**: áp dụng **cả 2 cơ chế**
dưới đây, cho **cả 2 vai trò** Cha xứ và Trưởng xứ đoàn (không chỉ Cha
xứ), thay vì chỉ dựa vào việc họ tự vào menu Report Cards rồi tự lọc
`filter_submitted`:

1. **Cơ chế có sẵn, miễn phí, không cần code** — `action_submit()` (Giai
   đoạn 3', `gsms_report_card.py`) đã gọi `activity_schedule()` giao việc
   duyệt cho user thuộc `group_cha_xu`/`group_truong_xu_doan` cùng
   company. Odoo **tự động** hiện số lượng activity chưa xử lý trên biểu
   tượng chuông "Activities" ở thanh trên cùng Web Client — tính năng
   này đã hoạt động từ khi Giai đoạn 3' triển khai nhưng **chưa được ghi
   nhận/hướng dẫn sử dụng rõ ràng**; ở Đợt 1 chỉ cần **verify lại** (bấm
   thử "Nộp học bạ" ở Portal, xác nhận chuông Activities của Cha xứ tăng
   số) và bổ sung 1 dòng hướng dẫn ngắn cho Cha xứ (vd. trong tài liệu
   hướng dẫn sử dụng nếu có, hoặc `help=` trên nút submit) — không sửa
   code.
2. **Thêm mới (theo yêu cầu "nổi bật hơn")** — 1 action + menu item
   riêng **"Học bạ cần duyệt"** ("Report Cards to Approve"):
   - `ir.actions.act_window` mới trên `gsms.report.card`, `domain =
     [('state', '=', 'submitted')]`, `view_mode = 'list,form'` (dùng lại
     `view_id` list/form đã có ở Giai đoạn 3', không tạo view mới).
   - `menuitem` đặt ngay dưới nhóm menu "Grades & Report Cards" hiện có,
     cạnh menu "Report Cards", `groups =
     "gsms_core.group_cha_xu,gsms_core.group_truong_xu_doan"` (chỉ ẩn/
     hiện UI — quyền thật vẫn do `ir.rule` company hiện có + `has_group()`
     check bên trong `action_approve()`/`action_reject()` đã có từ Giai
     đoạn 3', không phải cơ chế bảo vệ mới).
   - Số lượng "cần duyệt" hiển thị tự nhiên qua breadcrumb/số dòng list
     view khi mở menu (Odoo list view tự đếm) — **không** cần tự viết
     badge-count riêng (JS/systray tuỳ biến) để tránh over-engineer;
     nhu cầu "thấy ngay có bao nhiêu cái cần duyệt" đã được đáp ứng đủ
     bằng cách này + cơ chế 1.
   - `ir.rule` hiện có (`rule_gsms_report_card_management`) đã lọc theo
     `company_id in user.company_ids` → Cha xứ/Trưởng xứ đoàn của từng
     giáo xứ chỉ thấy đúng học bạ chờ duyệt của giáo xứ mình, không cần
     sửa gì thêm.

## 6. Permission — phạm vi xem theo vai trò

Người dùng nhắc lại yêu cầu phân quyền cho dashboard (2026-08-15): **Cha
xứ/Trưởng xứ đoàn xem được cả giáo xứ**, **Giáo lý viên chỉ xem lớp mình
phụ trách**. Rà soát lại: đây **không phải yêu cầu mới**, mà đã được
đáp ứng sẵn bởi kiến trúc phân quyền hiện có — ghi rõ lại ở đây để dev
sau không hiểu nhầm là còn thiếu việc cần code:

- **Đợt 1 (Admin — Cha xứ/Trưởng xứ đoàn/School Admin/Super Admin)**:
  pivot/graph/board (mục 5.1), dashboard mẫu (mục 5.2) và menu "Học bạ
  cần duyệt" (mục 5.3) đều chạy trên đúng `ir.rule` hiện có của từng
  model — nhóm "quản lý" (`group_cha_xu`/`group_truong_xu_doan`/
  `group_school_admin`/`group_super_admin`) đã có rule dạng
  `[('company_id', 'in', user.company_ids)]` từ Giai đoạn 2'/3' (xem
  `rule_gsms_attendance_management`/`rule_gsms_grade_management`/... ở
  `ir_rule.xml`) → **tự động xem được toàn bộ giáo xứ** (mọi lớp/giáo
  lý viên/học sinh cùng `company_id`) khi mở pivot/graph/menu "Học bạ
  cần duyệt", **không cần sửa gì thêm** — riêng dashboard mẫu (mục 5.2)
  cần **verify thực tế** vì chạy qua cơ chế snapshot của o-spreadsheet
  (xem lưu ý ở mục 5.2), không mặc định giống hệt pivot/list view.
- **Đợt 2 (Portal — Giáo lý viên)**: mọi route Portal hiện có
  (`class_grades`/`class_conduct`/`class_report_cards`...) đã tự giới
  hạn theo lớp được giao qua `ir.rule` dạng
  `class_id.class_teacher_ids.teacher_id.user_id = user.id` — dashboard
  Portal (mục 8) chỉ cần **query đúng những route/model đã có sẵn** (vd.
  đếm `gsms.attendance`/tính `is_present` trong phạm vi
  `class_teacher_ids.teacher_id.user_id = self.env.user`), **tự động**
  chỉ ra số liệu của (các) lớp giáo lý viên đó phụ trách — không cần
  thêm `ir.rule`/ACL mới, không cần code kiểm tra quyền thủ công.
- Kết luận: `academic_rank`/`is_present` (field thường, không phải hành
  động đặc biệt) và toàn bộ dashboard mục 5/8 **không cần `has_group()`
  hay `ir.rule` mới** — chỉ cần đảm bảo code (query pivot/dashboard
  Portal) **luôn đi qua ORM bình thường của user hiện tại** (không dùng
  `sudo()` tràn lan) để `ir.rule` tự lọc đúng phạm vi; nếu route Portal
  nào cần `sudo()` (vd. lý do kỹ thuật như `get_or_create` ở Giai đoạn
  3'), phải tự thêm domain lọc theo `class_teacher_ids.teacher_id.user_id`
  tương đương thủ công trong query đó — ghi rõ để không lặp lại lỗi
  "quên lọc khi dùng `sudo()`" đã từng xảy ra và phải vá ở Giai đoạn 3'
  mục 7 (`_can_manage_grades()`).

## 7. i18n

- Nhãn mới: `academic_rank` (field + 4 giá trị Selection), `is_present`
  (field, nếu hiển thị lên UI), tiêu đề view pivot/graph mới.
- **Bắt buộc** theo đúng quy trình đã rút ra ở Giai đoạn 3' (mục 6/11
  của `giai-doan-3-diem-hoc-ba.md`) — cập nhật `.po`, sau đó **verify
  bằng cách đọc trực tiếp DB/`get_field_translations()`**, không giả
  định `.po`/`-u` nạp đúng (gotcha 5/6, đã xác nhận ảnh hưởng **toàn bộ
  module**, không riêng giai đoạn nào). Nếu thiếu, bổ sung vào
  `gsms_core/hooks.py` (`_fix_view_terms()`/field fix đã có sẵn) —
  không lặp lại sai lầm "tin `.po` đã đủ" đã xảy ra 2 lần ở Giai đoạn 3'.

## 8. Đợt 2 — Dashboard Portal (Chart.js) — kế hoạch chi tiết

**Trạng thái mục này: Đã xác nhận (2026-08-15) — sẵn sàng triển khai**
sau khi Đợt 1 xong (phụ thuộc field `is_present` ở mục 3.1). Đã hỏi và
chốt 3 quyết định còn mở của bản trước, cộng với 2 quyết định đã chốt
trước đó (Điểm danh nhanh, "Học sinh cần quan tâm"):

1. **Vị trí biểu đồ**: gộp thẳng vào trang chủ `/gsms` (`gsms_home`)
   hiện có, **không** tạo route/trang dashboard riêng — số liệu tổng
   hợp qua **tất cả** lớp giáo lý viên phụ trách (đúng cách trang chủ
   đang hoạt động hiện tại, `classes = search([])` đã tự scope qua
   `ir.rule` `rule_gsms_class_teacher`, xem mục 6).
2. **Nguồn dữ liệu Chart.js**: controller tính số liệu, nhúng thẳng dạng
   JSON vào template (`<script type="application/json">`), JS đọc từ
   DOM — **không** thêm route JSON/RPC riêng.
3. **"Nhập điểm nhanh"**: mở rộng modal FAB "+" đã có (`#gsms_qa_modal`)
   thành 2 lựa chọn (Điểm danh / Nhập điểm) thay vì thêm phần tử bottom
   tab bar mới hay nút riêng — giữ đúng tinh thần "không làm bottom tab
   bar rối hơn" đã nêu ở bản trước.
4. **Điểm danh nhanh**: giữ nguyên, đã có sẵn từ Giai đoạn 2' — chỉ cần
   liên kết đúng vào lựa chọn 1 của modal ở điểm 3.
5. **"Học sinh cần quan tâm"**: tiêu chí và phạm vi hiển thị đã chốt ở
   bản trước (mục 10.11) — vắng ≥ 3 buổi/học kỳ HOẶC hạnh kiểm Yếu, theo
   lớp giáo lý viên phụ trách; vị trí cụ thể chốt ở mục 8.3 dưới đây.

### 8.1 Tham khảo UI — ảnh mẫu `docs/image/phan-mem-quan-ly-hoc-sinh-la-gi.jpg`

Người dùng gửi ảnh quảng cáo phần mềm "CloudGo — Quản lý học sinh" làm
tham khảo bố cục màn "Tổng quan". Ảnh này là dashboard **Admin** của sản
phẩm khác (sidebar Tổng quan/Học sinh/Lớp học/Điểm danh/Học phí...,
web/desktop) — bố cục gồm: hàng thẻ số liệu (Học sinh/Lớp học/Điểm danh
hôm nay/Công nợ) + 2 biểu đồ song song (line "Biểu đồ sĩ số", donut
"Công nợ học phí") + 2 danh sách bên dưới (sắp hết khoá, hoạt động gần
đây) + màn hình điện thoại riêng cho hồ sơ học sinh.

**Áp dụng vào dự án này:**

- **Không dùng làm mẫu cho Đợt 1 (Admin)** — bố cục dashboard tự vẽ
  kiểu này đi ngược quyết định đã chốt "Admin dùng Odoo Web Client gốc,
  không code React/dashboard riêng" (`CLAUDE.md` mục 4,
  `PROJECT_OVERVIEW.md` mục 5). Cảm giác "Tổng quan" tương đương vẫn đạt
  được **bằng cơ chế Odoo gốc**: sau khi cài `board` (mục 5), Admin tự
  ghim các tile số liệu + pivot/graph (mục 5) vào 1 trang
  `/odoo/dashboard` cá nhân — về hình thức cũng là "hàng thẻ số liệu +
  biểu đồ", chỉ khác là dựng bằng UI có sẵn của Odoo thay vì code cứng
  1 màn hình riêng. Học phí (`Công nợ`) **ngoài phạm vi dự án hiện tại**
  (`PROJECT_OVERVIEW.md` mục 9 — "học phí" thuộc G6+, chưa lên kế
  hoạch).
- **Tham khảo trực tiếp cho Đợt 2 (Portal, Giáo lý viên)** — Portal đã
  có sẵn 1 trang gần giống tinh thần ảnh này: `/gsms` (`gsms_home`
  template) hiện có hàng thẻ số liệu (My Classes/Students/Sessions
  Today) + danh sách "Today's Sessions" bên dưới — đúng cấu trúc "thẻ số
  liệu + danh sách hoạt động" của ảnh mẫu, chỉ thiếu phần **biểu đồ**.
  Đề xuất hướng cụ thể hơn cho mục 8 khi lập kế hoạch chi tiết Đợt 2 (dựa
  theo đúng 2 biểu đồ trong ảnh, đổi chủ đề cho đúng nghiệp vụ giáo lý
  thay vì học phí):
  - Thay vị trí "Biểu đồ sĩ số" (line theo thời gian) → **line chart %
    chuyên cần** của các lớp giáo lý viên phụ trách theo tuần/học kỳ gần
    đây (dùng `is_present` mới ở mục 3.1).
  - Thay vị trí "Công nợ học phí" (donut 3 màu) → **donut hạnh kiểm**
    (Tốt/Khá/TB/Yếu). **Đính chính (2026-08-15)**: bản trước ghi nhầm
    tên class màu là `o_gsms_badge--good/fair/average/weak` — class
    **thật sự** đang giữ đúng 4 màu này trong `gsms_theme.scss` là
    `.o_gsms_state_btn--good/fair/average/weak` (nút chọn hạnh kiểm ở
    trang Conduct), map tới biến CSS `--gsms-present`/`--gsms-late`/
    `--gsms-excused`/`--gsms-absent`. Chart.js phải đọc đúng 4 biến CSS
    này qua `getComputedStyle` (mục 8.2) để đồng bộ màu, không hard-code
    lại hex riêng cho biểu đồ.
  - Thêm thẻ số liệu "Điểm danh hôm nay: x%" vào hàng thẻ hiện có của
    `gsms_home` (giống ảnh mẫu có thẻ "Điểm danh hôm nay 92%"), tính từ
    `is_present` của các `gsms.attendance` trong ngày.
  - Giữ nguyên danh sách "Today's Sessions" hiện có (đã đúng tinh thần
    "hoạt động gần đây"/"học sinh sắp hết khoá" của ảnh mẫu) — không
    thêm danh sách mới trùng lặp.

### 8.2 Model/Controller — số liệu cho dashboard

Không thêm model mới (đúng mục 3.3/`CLAUDE.md` mục 3.1/9) — mọi số liệu
suy ra từ `gsms.attendance`/`gsms.grade`/`gsms.conduct`/`gsms.report.card`
đã có, tự động scope theo lớp giáo lý viên phụ trách nhờ `ir.rule` hiện
có trên từng model (`class_id`-based, cùng mẫu `rule_gsms_class_teacher`
đã verify ở mục 6 — **cần verify lại lúc code** rằng `gsms.attendance`/
`gsms.conduct` có rule `teacher` tương đương, không giả định suông).

Mở rộng route `home()` (`gsms_portal/controllers/gsms_website.py`) tính
thêm (dùng `classes` đã có sẵn trong hàm — chính là tập lớp giáo lý viên
phụ trách sau `ir.rule`):

- `attendance_today_pct` — % chuyên cần hôm nay: `avg(is_present)` của
  `gsms.attendance` thuộc `today_instances` đã có sẵn trong hàm (không
  cần query thêm nếu đã có `today_instances.attendance_ids`).
- `attendance_weekly_series` — % chuyên cần theo **8 tuần gần nhất**
  (mặc định hợp lý cho line chart gọn, không phải quyết định nghiệp vụ
  cần hỏi — dễ đổi số tuần sau nếu cần) tính đến hôm nay: group
  `gsms.attendance` của `classes` theo tuần (`date`), `avg(is_present)`
  mỗi tuần; trả về dạng `[{label: 'W32', value: 82.5}, ...]`.
- `conduct_distribution` — đếm `gsms.conduct` của `classes` theo `state`
  (good/fair/average/weak) ở học kỳ hiện tại (dùng lại `_get_class_term`
  nếu áp dụng được cho tập nhiều lớp, hoặc lấy học kỳ hiện tại theo ngày
  trực tiếp — quyết định cụ thể lúc code, không ảnh hưởng dữ liệu).
- `students_of_concern` — theo tiêu chí đã chốt (mục 10.11): học sinh
  của `classes` có ≥ 3 bản ghi `gsms.attendance.state = 'absent'` trong
  học kỳ hiện tại **HOẶC** `gsms.conduct.state = 'weak'` gần nhất; trả
  kèm lý do (`reason: 'absent'|'conduct'`, số buổi vắng nếu có) để hiển
  thị badge lý do (mục 8.3); giới hạn 5 dòng đầu cho trang chủ, đầy đủ ở
  route riêng (mục 8.4).
- Toàn bộ số liệu trên nhúng vào context `request.render()` hiện có của
  `gsms_home`, không đổi tên biến `classes`/`students_count`/
  `today_instances` đã có.

### 8.3 Template + Chart.js — trang chủ `/gsms`

- Thêm `Chart.js` (~60KB, mục 2) vào `assets['web.assets_frontend']` của
  `gsms_portal/__manifest__.py`, cạnh `gsms_theme.scss`/JS hiện có.
- Sửa template `gsms_home`:
  - Thêm 1 `o_gsms_stat_card` mới "Attendance Today" (`x%`) vào
    `o_gsms_stat_row` hiện có (3 thẻ → 4 thẻ).
  - Thêm 2 `o_gsms_card` mới, đặt sau "Today's Sessions": 1 chứa
    `<canvas>` line chart % chuyên cần theo tuần, 1 chứa `<canvas>` donut
    hạnh kiểm.
  - Thêm 1 `o_gsms_card` "Students of Concern" — `o_gsms_list_group` rút
    gọn 5 dòng đầu (tên học sinh + badge lý do "Absent x times"/"Weak
    conduct", tái dùng style `o_gsms_badge`), link "View all" cuối card
    sang route mục 8.4 (chỉ hiện nếu tổng số > 5).
  - Toàn bộ số liệu JSON của controller (mục 8.2) nhúng 1 lần vào
    `<script type="application/json" id="gsms_dashboard_data">` cuối
    template (theo đúng quyết định 2 ở đầu mục 8).
- JS mới `gsms_portal/static/src/js/gsms_dashboard.js` (`Interaction`,
  `selector = '.o_gsms_page'` hoặc gắn trực tiếp lên `gsms_home` qua 1
  class riêng, cân nhắc lúc code): đọc `#gsms_dashboard_data`, khởi tạo 2
  `Chart` instance (line/doughnut); màu donut đọc qua
  `getComputedStyle(document.documentElement).getPropertyValue('--gsms-present')`
  (và 3 biến còn lại) — không hard-code hex trùng với `gsms_theme.scss`
  (đính chính mục 8.1).
- Responsive: `<canvas>` bọc trong container `max-width: 100%`, chiều
  cao cố định hợp lý cho mobile (vd. 220px) — kiểm tra không tràn ngang
  ở 375px lẫn ≥ 1024px (mục 5 `CLAUDE.md`).

### 8.4 "Học sinh cần quan tâm" — route xem đầy đủ

- `GET /gsms/students-of-concern` (auth='user', website=True) — liệt kê
  đầy đủ (không giới hạn 5) học sinh theo đúng tiêu chí mục 8.2, tự scope
  theo `ir.rule` của giáo lý viên (không `sudo()`); nếu giáo lý viên phụ
  trách nhiều lớp, group theo `class_id` cho dễ đọc.
- Mỗi dòng hiển thị badge lý do cụ thể (Absent x times / Weak conduct)
  như ở trang chủ (mục 8.3) — không phải danh sách tên trơn.
- Template mới `gsms_students_of_concern`, theo đúng pattern
  `o_gsms_list_group`/card đã dùng ở các trang khác.
- Không cần `ir.rule`/ACL mới — dùng đúng cơ chế scope hiện có (mục 6).

### 8.5 "Nhập điểm nhanh" — mở rộng modal FAB

- Sửa modal `#gsms_qa_modal` (`gsms_portal.layout`): thêm 2 nút dạng
  segmented control ("Attendance" / "Grades") đầu `modal-body`, mặc định
  "Attendance" active (giữ nguyên hành vi hiện tại, không đổi mặc định).
- Chọn "Grades": ẩn field Title/Date (không cần cho luồng nhập điểm),
  giữ field chọn Lớp; nút submit chuyển hướng **GET** sang
  `/gsms/classes/<class_id>/grades` thay vì POST `/gsms/quick-attendance`
  — route Grades đã tự xử lý "chưa chọn môn" (hiện modal chọn môn có
  sẵn từ Giai đoạn 3' mục 10), không cần logic mới ở route đó.
- Cập nhật `gsms_portal/static/src/js/gsms_quick_attendance.js` (mở
  rộng, không đổi tên file để tránh động file không cần thiết — chỉ
  thêm state "mode" attendance/grades trong `GsmsQuickAttendanceModal`):
  toggle hiển thị field, đổi hành vi submit theo mode đang chọn.
- Đổi `aria-label` nút FAB từ `"New attendance sheet"` thành nhãn chung
  hơn phản ánh đúng 2 mục đích (vd. `"Quick actions"`).
- Không đổi bottom tab bar (vẫn 4 phần tử ở Đợt 2 này; tab thứ 5
  "Notifications" là việc riêng của Giai đoạn 4', không phụ thuộc thay
  đổi ở đây).

## 9. Kiểm thử / DoD

### Đợt 1 (Admin)

- Unit test: `_compute_is_present` đúng cho cả 5 state; `academic_rank`
  đúng ở cả 4 khoảng phân loại theo ngưỡng **default** của company
  (biên chính xác 8/6.5/5) **và** khi company tự đổi ngưỡng khác (test
  riêng 1 case đổi ngưỡng rồi recompute ra đúng phân loại mới); recompute
  đúng tại 3 checkpoint (`get_or_create`/`action_submit`/
  `action_approve`), không đổi khi học bạ đã `approved` và bị sửa field
  khác (đã khoá theo `write()` hiện có); constraint chặn cấu hình ngưỡng
  sai thứ tự trên `res.company`.
- View: 4 action (`attendance`/`grade`/`conduct`/`report_card`) load
  được view `pivot`/`graph` không lỗi (`--test-enable` tự validate view
  khi load module — không cần viết test riêng cho view arch hợp lệ).
- Test menu/action **"Học bạ cần duyệt"** (mục 5.3): domain
  `state = 'submitted'` trả đúng danh sách; user thuộc `group_teacher`/
  `group_school_admin` không thấy menu (chỉ `group_cha_xu`/
  `group_truong_xu_doan` thấy — kiểm tra qua `ir.ui.menu`/action
  `groups`); Cha xứ company A không thấy học bạ chờ duyệt của company B
  (`ir.rule` hiện có).
- Manual verify: **Activities** — Teacher nộp học bạ qua Portal
  (`action_submit`), xác nhận chuông "Activities" của Cha xứ/Trưởng xứ
  đoàn cùng company tăng số đúng như mô tả ở mục 5.3 (tính năng có sẵn
  từ Giai đoạn 3', chỉ verify lại, không phải code mới).
- Manual verify: Admin vào từng action, dùng UI pivot đổi measure/group
  by, xuất Excel qua "Export all" ra đúng số liệu; "Add to Dashboard"
  hoạt động sau khi cài `board`.
- Manual verify: mở app "Dashboards" (mục 5.2), xác nhận dashboard mẫu
  hiển thị đúng cho Cha xứ/Trưởng xứ đoàn/School Admin, **không** hiển
  thị cho Teacher (không có menu vì không thuộc `group_ids` của
  `spreadsheet.dashboard`); số liệu đúng company của user đang xem (test
  chéo 2 company nếu có sẵn dữ liệu demo).
- i18n: `academic_rank`/nhãn view pivot mới/nhãn menu "Học bạ cần duyệt"
  hiển thị đúng tiếng Việt (verify qua DB, không chỉ tin `.po` — mục 7).
- Đối chiếu DoD G5 ở `PROJECT_OVERVIEW.md` mục 7.

### Đợt 2 (Portal)

- Unit/HttpCase test: `attendance_today_pct`/`attendance_weekly_series`/
  `conduct_distribution` tính đúng theo dữ liệu mẫu; `students_of_concern`
  đúng theo tiêu chí (vắng ≥3 HOẶC hạnh kiểm Yếu — test riêng từng nhánh
  điều kiện + test 1 học sinh thoả cả 2 chỉ xuất hiện 1 lần, không trùng
  lặp); route `/gsms/students-of-concern` chỉ trả học sinh của lớp giáo
  lý viên phụ trách (không thấy học sinh lớp khác — `ir.rule`).
- HttpCase: modal FAB — submit ở mode "Attendance" vẫn tạo
  `gsms.session.instance` như cũ (không regression); submit ở mode
  "Grades" chuyển hướng đúng `/gsms/classes/<id>/grades`.
- Manual verify trên **thiết bị mobile thật** (đúng bài học từ Giai đoạn
  3' — bug chỉ lộ ra khi test trên mobile thật, không phải qua trình
  duyệt desktop giả lập): biểu đồ hiển thị đúng, không tràn ngang ở
  375px lẫn ≥ 1024px (mục 5 `CLAUDE.md`); màu donut khớp màu nút chọn
  hạnh kiểm ở trang Conduct (mục 8.3).
- i18n: nhãn mới ("Attendance Today", "Students of Concern", "View all",
  badge lý do...) verify qua DB, theo đúng quy trình mục 7 (không lặp
  lại sai lầm đã xảy ra 2 lần ở Giai đoạn 3').
- Không regression trên toàn bộ test suite hiện có (`0 failed`), đặc
  biệt luồng "Điểm danh nhanh" cũ qua modal FAB.
- Đối chiếu DoD G5 ở `PROJECT_OVERVIEW.md` mục 7; cập nhật trạng thái
  tài liệu này thành "Đã triển khai" sau khi verify xong.

## 10. Đã xác nhận với người dùng (2026-08-15)

1. Thêm field phân loại học lực mới trên `gsms.report.card`.
2. Dashboard Portal dùng Chart.js (biểu đồ tương tác thật), không dùng
   thanh tiến trình CSS thuần.
3. Triển khai 2 đợt tách biệt — Đợt 1 (Admin) làm trước, Đợt 2 (Portal)
   lập kế hoạch chi tiết riêng sau.
4. `is_present`/"chuyên cần": chỉ trạng thái "Có mặt" (`present`) tính
   là có mặt — `late`/`excused`/`early_leave` đều tính `0`.
5. Ngưỡng phân loại học lực **không hard-code** — mỗi trường
   (`res.company`) tự cấu hình qua Settings (mục 3.2), giá trị default
   8/6.5/5 chỉ áp dụng khi trường chưa tự chỉnh.
6. Phân quyền xem dashboard: Cha xứ/Trưởng xứ đoàn xem cả giáo xứ, Giáo
   lý viên chỉ xem lớp mình phụ trách — xác nhận đây là hành vi **đã có
   sẵn** qua `ir.rule` hiện có (mục 6), không phải yêu cầu code mới.
7. Dashboard Portal (Đợt 2) cần thêm lối tắt "Điểm danh"/"Nhập điểm"
   nhanh — Điểm danh đã có sẵn (nút "+"), Nhập điểm nhanh là yêu cầu
   mới, cơ chế cụ thể chốt khi lập kế hoạch chi tiết Đợt 2 (mục 8).
8. **Đính chính (2026-08-15, rà soát lần 2)**: `spreadsheet_dashboard`
   (app "Dashboards" thật — thẻ KPI + biểu đồ tương tác) **có sẵn trong
   Odoo 19 Community**, không phải Enterprise-only như tài liệu bản đầu
   ghi nhầm (mục 1). Xác nhận dùng **kết hợp cả 2**: pivot/graph + `board`
   (mục 5.1, để Admin tự đào sâu số liệu) **và** 1 dashboard mẫu dựng sẵn
   qua `spreadsheet_dashboard` (mục 5.2, để Cha xứ/Trưởng xứ đoàn mở app
   lên là thấy ngay).
9. Dashboard mẫu (mục 5.2) **dựng sẵn khi cài đặt**, không để Admin/Cha
   xứ tự cấu hình từ đầu — xác nhận đây là ưu tiên cao hơn việc giảm
   công sức triển khai.
10. "Học bạ chờ duyệt" (mục 5.3) áp dụng **cả 2 cơ chế** (Activities có
    sẵn + menu riêng "Học bạ cần duyệt" mới) và áp dụng cho **cả Cha xứ
    và Trưởng xứ đoàn** (không chỉ Cha xứ).
11. "Học sinh cần quan tâm" (Đợt 2, Portal, mục 8) — tiêu chí: vắng
    (`state = 'absent'`) ≥ 3 buổi/học kỳ HOẶC hạnh kiểm gần nhất là Yếu
    (`state = 'weak'`); phạm vi theo lớp giáo lý viên phụ trách
    (`ir.rule` hiện có); vị trí/route cụ thể chốt khi lập kế hoạch chi
    tiết Đợt 2.
12. **Kế hoạch chi tiết Đợt 2 (2026-08-15)** — biểu đồ gộp thẳng vào
    trang chủ `/gsms` hiện có, **không** route dashboard riêng (mục 8).
13. Nguồn dữ liệu Chart.js: nhúng JSON thẳng vào QWeb, **không** thêm
    route JSON/RPC riêng (mục 8.3).
14. "Nhập điểm nhanh": mở rộng modal FAB "+" hiện có thành 2 lựa chọn
    (Attendance/Grades), **không** thêm phần tử bottom tab bar mới, không
    thêm nút riêng ngoài FAB (mục 8.5).

Không còn câu hỏi mở nào chặn Đợt 1 hay Đợt 2 — sẵn sàng code theo mục
11 (Đợt 1) và mục 12 (Đợt 2, phụ thuộc Đợt 1 xong trước vì cần field
`is_present`).

## 11. Kế hoạch triển khai chi tiết (Đợt 1 — Admin)

### Phạm vi thay đổi

| File | Thay đổi |
|---|---|
| `gsms_core/__manifest__.py` | Thêm `board` vào `depends` (tự kéo theo `spreadsheet_dashboard`, mục 1); đăng ký view pivot/graph + settings + `data/dashboards.xml` mới trong `data`. |
| `gsms_core/models/gsms_attendance.py` | Thêm field `is_present` (Integer, compute + store). |
| `gsms_core/models/res_company.py` (mới) | `_inherit = 'res.company'` — 3 field `gsms_rank_excellent_min`/`gsms_rank_good_min`/`gsms_rank_average_min` (Float) + constraint thứ tự ngưỡng (mục 3.2). |
| `gsms_core/models/res_config_settings.py` (mới) | `_inherit = 'res.config.settings'` — related field sang `company_id.gsms_rank_*` để hiển thị trong Settings. |
| `gsms_core/views/res_config_settings_views.xml` (mới) | Thêm block cấu hình "Học lực" vào form Settings (kiểm tra xem `gsms_core` đã có view Settings nào chưa trước khi tạo mới). |
| `gsms_core/models/gsms_report_card.py` | Thêm field `academic_rank` (Selection, compute + store) đọc ngưỡng từ `company_id.gsms_rank_*`; gọi recompute tại `get_or_create()`/`action_submit()`/`action_approve()`; thêm action `action_recompute_rank()` (nút Admin). |
| `gsms_core/views/gsms_attendance_views.xml` | Thêm `view_gsms_attendance_pivot`/`view_gsms_attendance_graph`; sửa `view_mode` của `action_gsms_attendance`. |
| `gsms_core/views/gsms_grade_views.xml` | Tương tự cho `gsms.grade`. |
| `gsms_core/views/gsms_conduct_views.xml` | Tương tự cho `gsms.conduct`. |
| `gsms_core/views/gsms_report_card_views.xml` | Tương tự cho `gsms.report.card`; thêm field `academic_rank` vào form/list/search; thêm nút "Recompute" trên form; thêm `action_gsms_report_card_pending` (mục 5.3) + `menuitem` "Học bạ cần duyệt". |
| `gsms_core/data/dashboards.xml` (mới) | `spreadsheet.dashboard.group` + `spreadsheet.dashboard` record(s) trỏ tới file JSON snapshot (mục 5.2). |
| `gsms_core/data/files/gsms_dashboard.json` (mới, binary) | Snapshot spreadsheet author bằng tay qua UI Spreadsheet (mục 5.2) — không viết tay. |
| `gsms_core/i18n/vi.po`, `gsms_core/hooks.py` | Nhãn mới (field + menu "Học bạ cần duyệt" + tên dashboard/dashboard group) — theo đúng quy trình mục 7. |
| `gsms_core/tests/test_giai_doan_5_dashboard.py` (mới) | Test theo mục 9. |

### Các bước triển khai

**Bước 1 — `gsms.attendance.is_present`**

```python
is_present = fields.Integer(compute='_compute_is_present', store=True)

@api.depends('state')
def _compute_is_present(self):
    for attendance in self:
        attendance.is_present = 1 if attendance.state == 'present' else 0
```

**Bước 2 — Ngưỡng học lực theo trường (`res.company`)**

- Trước khi đụng `gsms.report.card`: kiểm tra `gsms_core` đã có
  `res.config.settings`/view Settings nào chưa (chưa từng có tính tới
  Giai đoạn 3' — cần xác nhận lại lúc code).
- Thêm 3 field Float + constraint thứ tự trên `res.company` (mục 3.2),
  default `8.0`/`6.5`/`5.0`.
- Thêm block Settings tương ứng (`res.config.settings` + view) để
  School Admin tự chỉnh theo `company_id` hiện tại.

**Bước 3 — `gsms.report.card.academic_rank`**

- Trước khi quyết định `store=True` + checkpoint recompute (mục 3.2):
  **thử `store=False` trước** (giống `average_score`), đo thời gian mở
  view pivot với dữ liệu mẫu đủ lớn (import demo vài nghìn bản ghi nếu
  cần) — chỉ chuyển sang phương án `store=True` + checkpoint nếu chậm
  rõ rệt hoặc Odoo không group-by được trên field non-stored (verify
  thực tế, không giả định trước).
- `_compute_academic_rank()` đọc `self.company_id.gsms_rank_*` (Bước 2),
  **không** hard-code ngưỡng trong code.
- Thêm `action_recompute_rank()` — Admin gọi thủ công (nút trên form +
  action trên list cho nhiều bản ghi), gọi lại đúng logic compute (cần
  gọi lại khi School Admin đổi ngưỡng ở Settings, vì đổi ngưỡng không tự
  động re-trigger compute của các report card đã tính trước đó).

**Bước 4 — View pivot/graph cho 4 model**

- Copy đúng pattern chuẩn Odoo (`<pivot>`/`<graph>` record `ir.ui.view`,
  đặt `type="pivot"`/`type="graph"`), khai `<field name="..." type="measure"/>`
  cho field cần đo, group_by mặc định hợp lý (không bắt buộc, Admin có
  thể tự đổi trên UI).
- Sửa `view_mode` của 4 action tương ứng thành
  `'list,pivot,graph,form'`.

**Bước 5 — `board` module**

- Thêm `'board'` vào `depends` của `gsms_core/__manifest__.py` (kéo theo
  `spreadsheet_dashboard` tự động — mục 1). Không cần data XML dựng sẵn
  tile `board.board` riêng — dashboard mẫu thật sự dùng ở Bước 8
  (`spreadsheet_dashboard`, đầy đủ hơn "My Dashboard" pin-view của
  `board`); Admin vẫn có thể tự "Add to Dashboard" thêm nếu muốn, không
  cần code gì thêm cho việc đó.

**Bước 6 — i18n**

- Theo đúng quy trình mục 7 — cập nhật `.po`, verify qua DB/
  `get_field_translations()`, bổ sung `hooks.py` nếu thiếu.

**Bước 7 — Test**

- Theo mục 9 (Đợt 1) — chạy đúng lệnh Docker ở `CLAUDE.md` mục 7.

**Bước 8 — ĐÃ THAY THẾ bằng mục 13**

- Bước "Dashboard mẫu (`spreadsheet_dashboard`)" ban đầu ở đây **không
  triển khai** (đính chính 2026-08-18, xem mục 5.2/13) — thay bằng
  model `gsms.dashboard` (TransientModel) + view theo đúng mục 13, kế
  hoạch triển khai chi tiết riêng ở mục 13.6/13.9.

**Bước 9 — Menu "Học bạ cần duyệt" (mục 5.3)**

- Thêm `ir.actions.act_window` domain `[('state', '=', 'submitted')]`
  trên `gsms.report.card` (dùng lại view list/form Giai đoạn 3', không
  tạo view mới) + `menuitem` (`groups =
  "gsms_core.group_cha_xu,gsms_core.group_truong_xu_doan"`) trong
  `gsms_core/views/gsms_report_card_views.xml`.
- Verify lại (không sửa code) cơ chế Activities có sẵn: nộp thử 1 học
  bạ qua Portal, xác nhận chuông "Activities" của Cha xứ/Trưởng xứ đoàn
  tăng số — nếu vì lý do nào đó không hoạt động đúng như kỳ vọng (vd.
  `activity_schedule()` không tạo activity cho đúng user vì thiếu
  `user_id`/quyền), phải báo lại và hỏi trước khi tự sửa (đây là hành vi
  đã có từ Giai đoạn 3', không nằm trong phạm vi code mới của Đợt 1).

### Tiêu chí hoàn thành (DoD)

- `is_present`/`academic_rank` tính đúng, có test.
- School Admin đổi được ngưỡng học lực qua Settings theo từng
  `company_id`, đổi ngưỡng xong bấm "Recompute" ra đúng phân loại mới.
- 4 action (`attendance`/`grade`/`conduct`/`report_card`) có pivot/graph
  hoạt động, Admin đổi được measure/group-by, export Excel đúng.
- `board` cài được, Admin "Add to Dashboard" hoạt động.
- ~~Dashboard mẫu (`spreadsheet_dashboard`)~~ — **đã thay bằng mục 13**,
  DoD tương ứng chuyển sang mục 13.9.
- Menu "Học bạ cần duyệt" chỉ hiện cho Cha xứ/Trưởng xứ đoàn, đúng phạm
  vi company; chuông Activities tăng số đúng khi có học bạ mới nộp.
- Không regression — toàn bộ test suite pass (`0 failed`).
- i18n verify qua DB, không chỉ tin `.po`.
- Cập nhật trạng thái tài liệu này thành "Đã triển khai" sau khi verify
  xong, đối chiếu DoD G5 ở `PROJECT_OVERVIEW.md` mục 7.

## 12. Kế hoạch triển khai chi tiết (Đợt 2 — Portal)

**Phụ thuộc**: field `is_present` (mục 3.1) phải có trước (từ Đợt 1) —
`attendance_today_pct`/`attendance_weekly_series` dùng trực tiếp field
này. Có thể bắt đầu code Đợt 2 song song nếu Đợt 1 đã merge xong Bước 1
(mục 11), không cần đợi toàn bộ Đợt 1 hoàn tất.

### Phạm vi thay đổi

| File | Thay đổi |
|---|---|
| `gsms_portal/__manifest__.py` | Thêm `Chart.js` vào `assets['web.assets_frontend']`; đăng ký `gsms_dashboard.js` mới, template mới trong `data`. |
| `gsms_portal/controllers/gsms_website.py` | Mở rộng `home()` — thêm `attendance_today_pct`/`attendance_weekly_series`/`conduct_distribution`/`students_of_concern` (mục 8.2); thêm route mới `students_of_concern()` (mục 8.4); sửa `quick_attendance_submit()`/thêm nhánh xử lý mode "grades" nếu cần ở server (chủ yếu xử lý ở JS — xác nhận lúc code). |
| `gsms_portal/views/gsms_website_templates.xml` | Sửa `gsms_home` (thẻ KPI mới, 2 card biểu đồ, card "Students of Concern", script JSON data — mục 8.3); sửa modal `#gsms_qa_modal`/`quick_attendance_form_fields` (segmented control Attendance/Grades — mục 8.5); thêm template mới `gsms_students_of_concern` (mục 8.4). |
| `gsms_portal/static/src/js/gsms_dashboard.js` (mới) | `Interaction` khởi tạo Chart.js line + doughnut từ `#gsms_dashboard_data` (mục 8.3). |
| `gsms_portal/static/src/js/gsms_quick_attendance.js` | Mở rộng `GsmsQuickAttendanceModal` — state "mode" Attendance/Grades, toggle field, đổi hành vi submit (mục 8.5). |
| `gsms_portal/static/src/scss/gsms_theme.scss` | CSS cho `<canvas>` container (responsive, mục 5 `CLAUDE.md`), segmented control 2 nút trong modal, card "Students of Concern". |
| `gsms_portal/i18n/vi.po`, `gsms_portal/hooks.py` | Nhãn mới — theo đúng quy trình mục 7. |
| `gsms_portal/tests/test_giai_doan_5_dashboard_portal.py` (mới) | Test theo mục 9 (Đợt 2). |

### Các bước triển khai

**Bước 1 — Số liệu controller (mục 8.2)**

- Mở rộng `home()`, thêm 4 giá trị tính toán (`attendance_today_pct`/
  `attendance_weekly_series`/`conduct_distribution`/
  `students_of_concern`) — verify lại `ir.rule` của `gsms.attendance`/
  `gsms.conduct` có rule `teacher` tương đương `rule_gsms_class_teacher`
  trước khi viết query (không giả định).
- `students_of_concern`: dùng 1 query đếm `gsms.attendance` group theo
  `student_id` (domain `state = 'absent'`, học kỳ hiện tại) rồi lọc
  `>= 3`, hợp với danh sách học sinh có `gsms.conduct.state = 'weak'` gần
  nhất — hợp nhất theo `student_id`, không trùng lặp.

**Bước 2 — Template + Chart.js (mục 8.3)**

- Thêm Chart.js vào manifest assets.
- Sửa `gsms_home`: thẻ KPI thứ 4, 2 card `<canvas>`, card "Students of
  Concern" (rút gọn 5 dòng + link "View all" nếu tổng > 5), script JSON
  data.
- Viết `gsms_dashboard.js` — đọc JSON, khởi tạo Chart.js, màu donut đọc
  qua CSS custom property (không hard-code hex).

**Bước 3 — Route "Học sinh cần quan tâm" đầy đủ (mục 8.4)**

- Route + template mới `gsms_students_of_concern`, group theo lớp nếu
  giáo lý viên phụ trách nhiều lớp, hiển thị badge lý do từng dòng.

**Bước 4 — Mở rộng modal FAB (mục 8.5)**

- Sửa `quick_attendance_form_fields`/`#gsms_qa_modal`: thêm segmented
  control, ẩn/hiện Title/Date theo mode.
- Sửa `gsms_quick_attendance.js`: state mode, đổi hành vi submit (POST
  attendance như cũ / chuyển hướng GET sang trang Grades).
- Đổi `aria-label` FAB thành nhãn chung hơn.

**Bước 5 — i18n**

- Theo đúng quy trình mục 7 — cập nhật `.po`, verify qua DB, bổ sung
  `hooks.py` nếu thiếu.

**Bước 6 — Test**

- Theo mục 9 (Đợt 2) — chạy đúng lệnh Docker ở `CLAUDE.md` mục 7 (thêm
  `-u gsms_portal` nếu chưa có trong lệnh đang chạy); **bắt buộc test
  thủ công trên thiết bị mobile thật** trước khi báo hoàn thành (đúng
  bài học "bug chỉ lộ trên mobile thật" đã rút ra ở Giai đoạn 3').

### Tiêu chí hoàn thành (DoD)

- 4 số liệu mới (`attendance_today_pct`/`attendance_weekly_series`/
  `conduct_distribution`/`students_of_concern`) tính đúng, có test.
- Trang chủ `/gsms` hiển thị đúng 2 biểu đồ Chart.js + thẻ KPI mới +
  card "Students of Concern", không tràn ngang ở 375px lẫn ≥ 1024px.
- Route `/gsms/students-of-concern` liệt kê đầy đủ, đúng scope theo lớp
  giáo lý viên phụ trách, đúng lý do hiển thị từng dòng.
- Modal FAB hoạt động đúng cả 2 mode (Attendance không regression,
  Grades chuyển hướng đúng); bottom tab bar vẫn 4 phần tử.
- Không regression toàn bộ test suite (`0 failed`).
- i18n verify qua DB, không chỉ tin `.po`.
- Cập nhật trạng thái tài liệu này thành "Đã triển khai" sau khi verify
  xong, đối chiếu DoD G5 ở `PROJECT_OVERVIEW.md` mục 7.

## 13. Bổ sung — Dashboard Admin thật cho Cha xứ/Trưởng xứ đoàn (2026-08-18)

> **Trạng thái mục này: Đã triển khai (2026-08-19).**
> — Form view cũ đã xóa, thay bằng OWL component + `ir.actions.client` (pattern `s_assign`). 14 dashboard admin tests pass.

### 13.0 Bối cảnh — phát hiện khi kiểm tra lại

Người dùng yêu cầu kiểm tra dashboard Admin cho Cha xứ/Trưởng xứ đoàn
với 3 thông tin cụ thể. Rà soát code thực tế (không chỉ đọc tài liệu)
phát hiện: mục 5.2 (dashboard mẫu `spreadsheet_dashboard`) **chưa từng
được dựng** dù dòng trạng thái đầu file từng ghi "Đã triển khai" —
không có `gsms_core/data/dashboards.xml`/`data/files/*.json` nào trong
code, dù `board`/`spreadsheet_dashboard` đã nằm trong `depends` và
pivot/graph (mục 5.1, đã xác nhận qua `gsms_attendance_views.xml`) hoạt
động đầy đủ. Lý do: bước "author dashboard qua UI Spreadsheet" của mục
5.2 là thao tác thủ công 1 lần, không phải code — đã bị bỏ sót.

**Quyết định mới (2026-08-18, đã hỏi và xác nhận)**: bỏ hướng
`spreadsheet_dashboard` — file JSON nội bộ (~56KB, chứa toạ độ
ô/style/công thức, đã kiểm tra trực tiếp 1 file mẫu của Odoo) không
thể code sinh ra được, chỉ có thể tạo qua thao tác tay trên UI
Spreadsheet. Thay bằng **1 trang Dashboard code thật** trong
`gsms_core` — đúng tinh thần chính Odoo core cũng làm thế với
`board.board` (1 model tự code, không phải cấu hình qua UI).

### 13.1 Kiến trúc mới — OWL Dashboard (thay form view cũ)

**Pattern**: Theo `s_assign` module (management dashboard) — TransientModel
là RPC endpoint, OWL component (`@odoo-module`) đăng ký qua
`ir.actions.client`, gọi `orm.call()` lấy data dict/list, render bằng
QWeb template + Chart.js. **Không dùng computed fields hay form view
stat button**.

- **Backend**: `gsms.dashboard` TransientModel giữ nguyên `_name`, nhưng
  **xóa toàn bộ computed fields** — thay bằng `@api.model` methods
 返回 dict/list (giống `management.dashboard.data` trong `s_assign`).
- **Frontend**: OWL component `GsmsAdminDashboard` trong
  `gsms_core/static/src/components/admin_dashboard/` (JS + XML + SCSS).
- **Action**: `ir.actions.client` với `tag="gsms.admin_dashboard_js"`
  thay cho `ir.actions.act_window` cũ.
- **Assets**: Thêm entry trong `__manifest__.py` `assets.web.assets_backend`.

### 13.2 Backend Methods (`gsms_dashboard.py`)

`gsms.dashboard` TransientModel — xóa computed fields, giữ lại các
`@api.model` methods:

| Method | Return | Ghi chú |
|---|---|---|
| `get_today_attendance()` | `{'present': N, 'absent': N, 'excused': N, 'late': N, 'early_leave': N, 'total': N}` | `search_count()` trên `gsms.attendance` theo `date=today` + `state` |
| `get_summary_counts()` | `{'students': N, 'classes': N, 'teachers': N}` | `search_count()` trên `gsms.student`/`gsms.class`/`gsms.teacher` (`active=True`) |
| `get_concern_students()` | `[{'id': N, 'name': '...', 'mshs': '...'}, ...]` | Thuật toán chuỗi liên tiếp ≥3 tuần (giữ nguyên logic từ plan 13.4 cũ) |
| `get_pending_report_cards()` | `[{'id': N, 'student_name': '...', 'academic_year': '...'}, ...]` | `gsms.report.card` `state='submitted'` |
| `get_class_attendance_ranking()` | `[{'class_name': '...', 'present_pct': N}, ...]` | Tính % present/total theo lớp trong kỳ hiện tại |
| `get_conduct_distribution()` | `{'good': N, 'fair': N, 'average': N, 'weak': N}` | `search_read()` trên `gsms.conduct`, group theo `state` |

Mọi method đều `@api.model` (không cần `self`), chạy qua ORM của user
hiện tại — tự động filter theo `company_id` nhờ `ir.rule` đã có.

### 13.3 OWL Component (`admin_dashboard.js` + `.xml` + `.scss`)

**Đăng ký**: `registry.category("actions").add("gsms.admin_dashboard_js", GsmsAdminDashboard)`

**Template layout** (tham khảo `s_assign.ManagementDashboard`):

```
┌─────────────────────────────────────────────┐
│  Header: "Dashboard"                        │
├─────────────────────────────────────────────┤
│  Stat Cards Row (4 cards):                  │
│  [👥 Students] [🏫 Classes] [👨‍🏫 Teachers]  │
│  [📋 Pending Report Cards]                  │
├─────────────────────────────────────────────┤
│  Charts Row:                                │
│  [📊 Attendance Pie (Today)]  │ [📊 Class   │
│                                │   Ranking  │
│                                │   Bar]     │
├─────────────────────────────────────────────┤
│  Concern Students List (table)              │
│  [Student Name] [MSHS] [Click → form HS]   │
├─────────────────────────────────────────────┤
│  Conduct Distribution Pie                   │
│  [Good] [Fair] [Average] [Weak]             │
└─────────────────────────────────────────────┘
```

**OWL lifecycle**:
- `onWillStart`: loadChartJS via `loadBundle("web.chartjs_lib")`, fetch
  all data qua `orm.call("gsms.dashboard", "method_name", [])`.
- `onMounted`/`onPatched`: render Chart.js pie/bar trên `<canvas>`.
- Click handler: `this.action.doAction(...)` mở list/form view tương ứng.

**SCSS**: Style card/dashboard theo pattern `s_assign` (white card,
rounded corners, shadow) + mobile-first responsive.

### 13.4 Views + Menu + Action

**Xóa**:
- `view_gsms_dashboard_form` (form view cũ)
- `action_gsms_dashboard` (`ir.actions.act_window` cũ)

**Tạo mới** trong `gsms_dashboard_views.xml`:
- `ir.actions.client` với `tag="gsms.admin_dashboard_js"`
- Menuitem giữ nguyên `id="menu_galilee_dashboard"`, đổi action thành
  `action_gsms_admin_dashboard`

### 13.5 Manifest + Assets

Thêm vào `__manifest__.py`:
```python
'assets': {
    'web.assets_backend': [
        'gsms_core/static/src/components/admin_dashboard/**',
    ],
},
```

Cũng thêm `'web'` vào `depends` (cần cho OWL base — hiện đã có `'bus'`,
kiểm tra thêm có cần `web` riêng không).

### 13.6 Security

Giữ nguyên 4 dòng ACL cho `gsms.dashboard` trong `ir.model.access.csv`
(super_admin, school_admin, cha_xu, truong_xu_doan). TransientModel vẫn
cần ACL mặc dù OWL chỉ gọi RPC methods.

### 13.7 Tests

Viết lại test cho pattern mới — test các `@api.model` methods trực tiếp
(thay vì test computed fields trên form view):

1. `test_get_today_attendance`: tạo attendance mẫu, verify dict trả về.
2. `test_get_summary_counts`: verify dict students/classes/teachers.
3. `test_concern_students_*`: giữ nguyên 5 test cases algorithm (consecutive
   weeks, break, returned, excused, etc.) — chỉ đổi cách gọi method.
4. `test_get_pending_report_cards`: verify danh sách.
5. `test_get_class_attendance_ranking`: verify ranking data.
6. `test_get_conduct_distribution`: verify distribution dict.
7. `test_company_isolation`: verify mỗi company chỉ thấy data của mình.

### 13.8 Files cần thay đổi

| File | Thay đổi |
|---|---|
| `gsms_core/models/gsms_dashboard.py` | **Rewrite** — xóa computed fields, thêm `@api.model` methods |
| `gsms_core/views/gsms_dashboard_views.xml` | **Rewrite** — `ir.actions.client` thay `act_window`, xóa form view |
| `gsms_core/__manifest__.py` | Thêm `assets` section |
| `gsms_core/static/src/components/admin_dashboard/admin_dashboard.js` | **Tạo mới** — OWL component |
| `gsms_core/static/src/components/admin_dashboard/admin_dashboard.xml` | **Tạo mới** — QWeb template |
| `gsms_core/static/src/components/admin_dashboard/admin_dashboard.scss` | **Tạo mới** — styles |
| `gsms_core/tests/test_giai_doan_5_dashboard_admin.py` | **Rewrite** — test RPC methods |
| `docs/giai-doan-5-bao-cao-dashboard.md` | Cập nhật trạng thái |

### 13.9 DoD (Definition of Done)

- OWL dashboard hiển thị đúng 6 thành phần (stat cards, attendance pie,
  class ranking bar, concern list, pending report cards, conduct pie).
- Chart.js doughnut cho attendance + conduct; bar chart cho class ranking.
- Click vào stat card / list item mở đúng view (list filtered / form dialog).
- Mobile-first responsive (375px → 1024px+).
- Company isolation: mỗi company chỉ thấy data của mình.
- 16+ tests pass (test RPC methods trực tiếp).
- `docker compose ... --test-enable --stop-after-init` clean.

### 13.10 i18n

Nhãn OWL template dùng `_t()` (JS i18n) — tự động dịch theo ngôn ngữ
user trong Odoo Web Client. Review `vi.po` nếu cần thêm manual translation
cho các label mới.

### 13.11 Đã xác nhận với người dùng (2026-08-19)

1. Bỏ form view cũ → thay bằng OWL component + `ir.actions.client` (pattern
   `s_assign.management_dashboard`).
2. 6 thành phần: stat cards (HS/Lớp/GLV), attendance pie, class ranking
   bar, concern students list, pending report cards, conduct pie.
3. Thuật toán "nghỉ liên tiếp ≥3 tuần" giữ nguyên logic từ plan cũ.
4. Chart.js doughnut (attendance + conduct), bar (class ranking).

## 14. Bổ sung — Bộ lọc tháng + fix vỡ layout desktop (2026-08-19)

> **Trạng thái mục này: Đã triển khai (2026-08-19).**
> — Backend/frontend theo đúng mục 14.3/14.4; `docker ... --test-enable`
> chạy sạch cho phần vừa sửa. **Ghi chú sai khác**: (1) phát hiện 5 test
> **fail không liên quan** đến thay đổi này khi chạy full suite — 2 ở
> `gsms_core` (`test_concern_students_empty_when_no_data`,
> `test_get_pending_report_cards_empty`, do DB `gsms-dev` đã có dữ liệu
> thật/demo, không còn "rỗng" như test giả định — pre-existing, không
> phải do code vừa sửa) và 3 ở `gsms_portal`
> (`test_home_dashboard_json_valid`/`test_home_has_chart_canvases`/
> `test_vietnamese_translations_applied`, thuộc Đợt 2 Portal, module
> không đụng tới ở đây) — **chưa fix**, cần người dùng xác nhận có nằm
> trong phạm vi cần xử lý tiếp không. (2) 3 test mới ở mục 14.6 phải đổi
> sang assert **delta** (trước/sau fixture) thay vì số tuyệt đối, vì DB
> dev không rỗng — xem lý do ở test file. (3) Nhãn i18n mới (mục 14.5)
> **chưa đưa vào `vi.po`** — rà soát phát hiện các nhãn cũ của dashboard
> ("Today's Attendance" cũ, "Students of Concern"...) từ mục 13 cũng
> **chưa từng được thêm vào `vi.po`** (nợ kỹ thuật có từ trước, không
> phải do thay đổi này), nên nhãn mới ("Attendance", "Previous month",
> "Next month") tạm ở cùng trạng thái — cần 1 việc riêng để bổ sung toàn
> bộ i18n cho dashboard Admin, không xử lý lẫn trong việc này.

### 14.0 Bối cảnh

Người dùng báo lỗi kèm ảnh chụp: mở Dashboard trên desktop (zoom
100%), phần dưới (chart "Conduct Distribution") bị cắt mất, **không
có thanh cuộn nào xuất hiện** để xem tiếp. Đồng thời yêu cầu thêm bộ
lọc tháng cho khối "Today's Attendance"/"Class Attendance Ranking"
(2 khối duy nhất đang gắn cứng theo "hôm nay"), có thể lùi/tiến giữa
các tháng nhưng không vượt tháng hiện tại. **Đã hỏi và chốt với người
dùng (2026-08-19)**:

1. Bộ lọc tháng chỉ áp dụng cho **2 khối theo ngày** ("Today's
   Attendance" → "Attendance", "Class Attendance Ranking") — giữ
   nguyên "Students of Concern" (rolling 12 tuần), "Pending Report
   Cards" (theo state), "Conduct Distribution" (all-time) như hiện tại.
2. Điều hướng có **cả nút lùi (‹) và tiến (›)**, chặn không cho chọn
   tháng vượt qua tháng hiện tại (server-side, theo `context_today()`).
3. Lỗi vỡ layout: xác định được nguyên nhân cụ thể ở mục 14.1 dưới đây
   (không phải "chưa rõ lỗi gì" — đã chẩn đoán qua code + ảnh chụp).

### 14.1 Chẩn đoán lỗi vỡ layout — nguyên nhân gốc

`gsms_core/static/src/components/admin_dashboard/admin_dashboard.scss`
dòng 8-12:

```scss
.o_action_manager > .o_action {
    display: flex;
    flex-direction: column;
    height: 100vh;
}
```

`100vh` = chiều cao **toàn bộ viewport trình duyệt**, nhưng `.o_action`
chỉ chiếm phần còn lại **dưới** thanh navbar/breadcrumb Odoo Web Client
(~46-56px) — dùng `100vh` khiến khối này tự cho mình nhiều chiều cao
hơn không gian thực tế đang có, đẩy hàng thứ 2 của grid 2x2 (Students
of Concern / Conduct Distribution) vượt khỏi khung nhìn đúng bằng phần
chiều cao navbar bị tính dư. Vì `.o_action_manager` (dòng 4-6) khai
`overflow: hidden !important`, phần vượt quá bị **cắt/ẩn thẳng luôn**,
không kích hoạt thanh cuộn nào — khớp đúng hiện tượng "không có scroll"
trong ảnh chụp. `overflow-y: scroll` trên `.o_gsms_dashboard_container`
(dòng 17) không sai và không cần bỏ, nhưng vô tác dụng vì khung chứa nó
đã bị tính sai chiều cao từ đầu (thừa ra bị `.o_action_manager` cắt
trước khi tới lượt phần tử này cuộn).

**Fix (bản đầu)**: đổi `height: 100vh` → `height: 100%` trên
`.o_action_manager > .o_action`. **Đính chính (2026-08-20, sau khi test
thật vẫn thấy vỡ)**: bản đầu KHÔNG đủ — verify trực tiếp qua
`docker exec ... grep`/`odoo shell` (đọc thẳng
`web/static/src/webclient/webclient_layout.scss` + compile thử bundle
`web.assets_backend`, không đoán) phát hiện 2 vấn đề còn sót:

1. Selector thật của core không phải `.o_action_manager > .o_action`
   (2 class) mà là `html .o_web_client > .o_action_manager > .o_action`
   (SCSS `%o-html-layout-fill` + `@extend`, 3 class + 1 type) — độ đặc
   trưng CAO HƠN, nên `overflow: hidden` của core luôn thắng nếu tự ý
   ghi đè `overflow-y` ngay trên chính `.o_action` (kể cả cùng 1 phần
   tử DOM do Owl gắn class `o_action` thẳng vào root component).
2. **Nguyên nhân gốc thật sự** (quan trọng hơn cả điểm 1):
   `.o_gsms_dashboard_container` là flex item của `.o_action` nhưng
   **thiếu `min-height: 0`** — mặc định `min-height: auto` khiến khối
   này từ chối co nhỏ lại dù grid con bên trong đã đúng
   `minmax(0,1fr)`/`min-height:0` (đúng loại bug đã từng vá cho
   `.o_gsms_chart_card` ở mục 13, nhưng bỏ sót ở đúng cấp
   `.o_gsms_dashboard_container`) — hậu quả: toàn trang luôn cao hơn
   khung nhìn bất kể zoom.

**Fix cuối cùng (2026-08-20)**: (a) thêm `min-height: 0` vào
`.o_gsms_dashboard_container` — đây là fix chính, giúp dashboard **tự
co vừa khung nhìn** ở hầu hết trường hợp thay vì phải cuộn; (b) tách 1
div bọc ngoài mới `.o_gsms_dashboard_root` (root nhận class `o_action`
từ Owl, giữ nguyên `overflow: hidden` mặc định của core — không đấu
`!important`) chứa `.o_gsms_dashboard_container` (con, mới thật sự
`overflow-y: auto`) — đúng cách Odoo core tự tách `.o_content` khỏi
`.o_action` ở các view chuẩn, tránh phải đấu specificity/`!important`
với core (dễ vỡ lại nếu Odoo đổi CSS nội bộ sau này). Đã verify lại
bằng compile thử bundle qua `odoo shell` trước khi restart.

### 14.2 Breakpoint desktop bổ sung

Hiện chỉ có 1 breakpoint `@media (max-width: 767px)` (mobile) — không
có breakpoint riêng cho các cỡ desktop khác nhau. Đề xuất thêm 2
breakpoint (dùng chung file `admin_dashboard.scss`):

- `@media (max-width: 1365px)` (laptop nhỏ/desktop thu nhỏ cửa sổ,
  sidebar Odoo mở chiếm chỗ): giảm `.o_gsms_doughnut_wrap` max-width
  220px → 180px, giảm `.o_gsms_stat_value` font-size 1.5rem → 1.25rem,
  để 4 thẻ số liệu + doughnut không bị bẹp khi bề ngang thực tế của
  content nhỏ hơn tưởng.
- `@media (min-width: 1920px)` (desktop rộng/2K+): tăng
  `.o_gsms_doughnut_wrap` max-width lên 260px, tăng `gap` giữa
  card/grid từ 0.75rem lên 1rem, tránh khoảng trắng thừa quá mức trên
  màn lớn.
- Khoảng 768–1919px (desktop chuẩn) giữ nguyên style hiện tại làm
  baseline, không đổi.
- **Verify bằng cách chạy dev server thật** (skill `run`) và resize
  browser qua đúng các mốc trên + F12 responsive mode, không suy đoán
  suông (đúng bài học đã ghi ở mục 9 cho Đợt 2 Portal — bug chỉ lộ ra
  khi test thật).

### 14.3 Backend — `gsms_dashboard.py`

- Thêm helper `_get_month_bounds(self, year, month)` — trả `(first_day,
  last_day)` của tháng (dùng `calendar.monthrange`), dùng chung cho 2
  method dưới; nếu `year`/`month` là `None`, dùng tháng của
  `fields.Date.context_today(self)`.
- **Đổi `get_today_attendance()` → `get_attendance_by_month(year=None,
  month=None)`**: domain `date >= first_day, date <= last_day`, dùng
  **`read_group`** (group theo `state`, 1 query) thay 5 `search_count()`
  liên tiếp như hiện tại — trả về cùng cấu trúc dict cũ
  (`present/absent/excused/late/early_leave/total`) **cộng thêm**
  `year`/`month` đã resolve (để JS biết tháng đang hiển thị mà không
  cần tính lại ngày ở client).
- **`get_class_attendance_ranking(year=None, month=None)`**: đổi domain
  ngày theo tháng (thay `date = today`); đổi cách tính từ loop
  `search_count` theo từng lớp (2 query/lớp) sang **1 lần `read_group`**
  domain trong khoảng tháng, group theo `class_id`, measure
  `is_present:avg` + `id:count` (tận dụng field `is_present` đã có từ
  mục 3.1, đúng tinh thần "không tính tỷ lệ thủ công" đã áp dụng cho
  pivot) — giảm số query đáng kể khi nhiều lớp, không chỉ thêm tham số
  tháng.
- Không đổi 4 method còn lại (`get_summary_counts`,
  `get_concern_students`, `get_pending_report_cards`,
  `get_conduct_distribution`) — đúng quyết định mục 14.0 điểm 1.

### 14.4 Frontend — OWL component

- **`admin_dashboard.js`**:
  - Thêm `this.state.selectedMonth = { year, month }`; khi nhận kết quả
    `get_attendance_by_month()` lần đầu (không truyền year/month), lưu
    `year`/`month` server trả về vào **cả** `state.selectedMonth` **và**
    `this.currentMonthAnchor` (giữ cố định, không đổi sau đó) — dùng
    `currentMonthAnchor` để biết khi nào phải disable nút "›" (không cho
    vượt tháng hiện tại thật của server, tránh lệch giờ client/server).
  - `loadAllData()` gọi `get_attendance_by_month`/
    `get_class_attendance_ranking` kèm `state.selectedMonth` (bỏ qua 2
    method cũ theo "today").
  - Thêm `prevMonth()`/`nextMonth()`: cập nhật `state.selectedMonth`
    (lùi/tiến 1 tháng, xử lý qua năm), gọi lại 2 RPC trên (không cần
    load lại 4 method còn lại), cập nhật `state.attendance`/
    `state.ranking`.
  - `nextMonth()` không gọi RPC nếu `selectedMonth` đã bằng
    `currentMonthAnchor` (nút `›` disabled sẵn ở template qua điều kiện
    này, chặn 2 lớp: UI disable + JS guard).
- **`admin_dashboard.xml`**: thêm 1 thanh điều hướng tháng dùng chung,
  đặt giữa "Stat Cards Row" và "2x2 Grid" hiện có:
  ```
  <div class="o_gsms_month_nav">
      <button t-on-click="prevMonth" aria-label="Previous month">‹</button>
      <span t-esc="monthLabel"/>          <!-- "08/2026", số thuần, không cần dịch tên tháng theo locale -->
      <button t-on-click="nextMonth" t-att-disabled="isCurrentMonth" aria-label="Next month">›</button>
  </div>
  ```
  Đổi tiêu đề card "Today's Attendance" → "Attendance" (tĩnh, không còn
  đúng nghĩa "hôm nay" nữa vì đã theo tháng chọn); "Class Attendance
  Ranking" giữ nguyên tên. Định dạng `MM/YYYY` số thuần (không phải tên
  tháng) để tránh phải xử lý dịch tên tháng theo locale — nhất quán với
  cách `new Date().toLocaleDateString()` ở header hiện tại đang hiển
  thị ngày không qua i18n.
- **`admin_dashboard.scss`**: style `.o_gsms_month_nav` (hàng ngang,
  căn giữa, 2 nút tròn nhỏ + label giữa, disabled state mờ đi cho nút
  `›`); style responsive cho thanh này theo 3 breakpoint ở mục 14.2.

### 14.5 i18n

- Nhãn mới cần dịch: "Attendance" (đổi từ "Today's Attendance"),
  `aria-label` "Previous month"/"Next month" — viết tiếng Anh qua
  `_t()` (JS), bổ sung `gsms_core/i18n/vi.po`, verify qua DB theo đúng
  quy trình mục 7 (không chỉ tin `.po`).

### 14.6 Test

Cập nhật `gsms_core/tests/test_giai_doan_5_dashboard_admin.py`:

1. `test_get_attendance_by_month_default`: không truyền year/month →
   trả đúng dữ liệu của tháng hiện tại (thay test cũ
   `test_get_today_attendance`).
2. `test_get_attendance_by_month_explicit`: tạo dữ liệu ở 2 tháng khác
   nhau, gọi với `year`/`month` cụ thể → chỉ đếm đúng dữ liệu tháng đó,
   không lẫn tháng khác.
3. `test_get_attendance_by_month_boundary`: verify biên đầu/cuối tháng
   (kể cả tháng 2 năm nhuận) không bị lệch 1 ngày.
4. `test_get_class_attendance_ranking_by_month`: verify ranking theo
   tháng cụ thể khớp kết quả tính tay, và **không regression** so với
   logic `is_present`/`present_pct` cũ.
5. Giữ nguyên toàn bộ test khác (concern students, pending cards,
   conduct distribution, company isolation) — không đổi.

### 14.7 Files thay đổi

| File | Thay đổi |
|---|---|
| `gsms_core/models/gsms_dashboard.py` | Thêm `_get_month_bounds()`; đổi `get_today_attendance` → `get_attendance_by_month(year, month)` (dùng `read_group`); đổi `get_class_attendance_ranking(year, month)` (dùng `read_group` + `is_present`). |
| `gsms_core/static/src/components/admin_dashboard/admin_dashboard.js` | Thêm `selectedMonth`/`currentMonthAnchor`, `prevMonth()`/`nextMonth()`, sửa `loadAllData()`. |
| `gsms_core/static/src/components/admin_dashboard/admin_dashboard.xml` | Thêm `o_gsms_month_nav`; đổi tiêu đề "Today's Attendance" → "Attendance". |
| `gsms_core/static/src/components/admin_dashboard/admin_dashboard.scss` | Fix `height: 100vh` → `100%` (mục 14.1); thêm 2 breakpoint desktop (mục 14.2); style `o_gsms_month_nav`. |
| `gsms_core/tests/test_giai_doan_5_dashboard_admin.py` | Sửa/thêm test theo mục 14.6. |
| `gsms_core/i18n/vi.po` | Nhãn mới theo mục 14.5. |

### 14.8 DoD

- Dashboard mở trên desktop (test tại ≥3 mốc: <1366px, 1366-1919px,
  ≥1920px) hiển thị đủ cả 2x2 grid, không bị cắt mất phần dưới, không
  tràn ngang.
- Chuyển tháng qua nút ‹/› cập nhật đúng số liệu "Attendance"/"Class
  Attendance Ranking" theo tháng chọn; nút `›` disabled đúng khi đang ở
  tháng hiện tại; không ảnh hưởng 4 khối còn lại.
- Toàn bộ test cũ + mới pass, không regression (`--test-enable`).
- Cập nhật trạng thái mục này thành "Đã triển khai" sau khi verify xong
  (đúng mục 6 `CLAUDE.md`).

## 15. Bổ sung — Audit code thật + vá 5 test fail + lệch scope Portal + nợ i18n (2026-08-23)

> **Trạng thái mục này: Đã triển khai (2026-08-24).** — Toàn bộ 4/5
> test fail thuộc phạm vi Giai đoạn 5 đã pass; 1 test còn lại
> (`test_vietnamese_translations_applied`) xác nhận ngoài phạm vi (mục
> 15.0), báo lại cho người dùng, không fix trong việc này. Phát hiện
> thêm và xử lý: nguyên nhân gốc thật của gotcha i18n `.po` (mục 15.5).

### 15.0 Bối cảnh

Người dùng yêu cầu "kiểm tra giai đoạn 5" và lên kế hoạch triển khai
tiếp. Vì tài liệu này đã 2 lần ghi nhầm "đã xong" khi thực tế chưa code
(mục 1, mục 13.0), lần này **audit trực tiếp code thật** (không tin
theo trạng thái ghi trong doc) trước khi lên kế hoạch — kết quả: phần
lớn mục 3/5/13/14 đã code đúng như doc mô tả (không lặp lại lỗi cũ).
Phát hiện thêm 2 điểm lệch cần chốt lại với người dùng + đã **chạy thật
test suite** (`docker ... --test-enable --stop-after-init`, 203 tests)
để lấy số liệu chính xác thay vì chỉ tin ghi chú cũ ở mục 14.

**Kết quả chạy test suite thật (2026-08-23)**: `5 failed, 0 error(s) of
203 tests` — khớp đúng số lượng đã ghi nhận ở mục 14 (không phát sinh
thêm), gồm:

| Test | Module | Nguyên nhân thật (đã đọc traceback) |
|---|---|---|
| `test_concern_students_empty_when_no_data` | gsms_core | DB `gsms-dev` có data thật (3 học sinh concern có sẵn) — không phải bug logic, assert `== []` tuyệt đối sai với DB không rỗng. |
| `test_get_pending_report_cards_empty` | gsms_core | Tương tự — DB có 20+ học bạ `submitted` có sẵn. |
| `test_home_dashboard_json_valid` | gsms_portal | `assertIn('attendance_weekly_series', data)` — key này **không tồn tại** trong response thật của `_compute_dashboard_stats()` (route Portal không implement weekly series, chỉ có `attendance_today_pct`/`attendance_today_breakdown`/`class_attendance_ranking`/`conduct_distribution`/`students_of_concern`). |
| `test_home_has_chart_canvases` | gsms_portal | `assertIn('gsms-conduct-chart', response.text)` — canvas này **không tồn tại** trong `gsms_home`; template thực tế chỉ có 2 canvas (`gsms-attendance-chart` doughnut + `gsms-class-ranking-chart` bar), không có chart hạnh kiểm nào cả dù `conduct_distribution` vẫn được tính (dữ liệu mồ côi, không dùng ở đâu). |
| `test_vietnamese_translations_applied` | gsms_portal | Thuộc `test_portal_ve_chung_toi_ban_quyen.py` — test trang `/gsms/about`/`/gsms/legal` ("Về chúng tôi"/"Bản quyền"), **không liên quan Giai đoạn 5** dù bị mục 9 (Đợt 2) của doc này gán nhầm vào nhóm test dashboard. |

Kết luận: 2 test đầu là lỗi test-vs-fixture (nợ kỹ thuật đã biết ở mục
14, giờ mới sửa), 2 test giữa là **lệch scope thật** giữa plan gốc (mục
8.1/8.3: line chart tuần + donut hạnh kiểm) và code Portal đã triển
khai (chỉ có donut điểm danh hôm nay + bar xếp hạng lớp), test cuối
**ngoài phạm vi** module/giai đoạn này.

### 15.1 Quyết định đã chốt với người dùng (2026-08-23)

1. **Line chart % chuyên cần theo tuần** (`attendance_weekly_series`,
   mục 8.1/8.3 bản gốc) — **bỏ khỏi scope**, chốt lại theo đúng code
   hiện tại (chỉ 2 chart: donut điểm danh hôm nay + bar xếp hạng lớp).
   Không thêm logic tính weekly series ở controller.
2. **Donut "Conduct Distribution"** (mục 8.1/8.3 bản gốc) — **bổ sung
   cho khớp lại plan gốc** (khác quyết định 1) vì dữ liệu
   `conduct_distribution` đã có sẵn, chỉ thiếu phần hiển thị — thêm 1
   card/canvas mới, không cần sửa backend.
3. Đã chạy test suite thật qua Docker để xác nhận đúng 5 test fail nêu
   ở mục 15.0 trước khi lên kế hoạch (không suy đoán).

### 15.2 Thêm donut "Conduct Distribution" — `gsms_portal`

- **Backend**: không đổi — `_compute_dashboard_stats()`
  (`gsms_website.py:53-121`) đã trả đúng `conduct_distribution` (dict 4
  khoá `Good/Fair/Average/Weak`).
- **Template** (`gsms_website_templates.xml`, trong `#gsms-dashboard-charts`
  sau card "Class Attendance Ranking", dòng ~237): thêm 1
  `.o_gsms_card` thứ 3:
  ```xml
  <div class="o_gsms_card">
      <div class="o_gsms_card_header">
          <h1 class="o_gsms_card_title">Conduct Distribution</h1>
      </div>
      <div class="o_gsms_chart_wrap">
          <canvas id="gsms-conduct-chart"/>
      </div>
      <div id="gsms-conduct-legend" class="o_gsms_chart_legend"/>
  </div>
  ```
- **JS** (`gsms_dashboard.js`): thêm `_renderConductDoughnut(distribution)`
  (copy cấu trúc `_renderAttendanceDonut`, bỏ phần center-text tổng số
  cho đơn giản, giữ legend), gọi trong `_initCharts()`. Map màu **đúng
  đính chính đã ghi ở mục 8.1** — `Good→--gsms-present`,
  `Fair→--gsms-late`, `Average→--gsms-excused`, `Weak→--gsms-absent`
  (khớp đúng `.o_gsms_state_btn--good/fair/average/weak` ở trang
  Conduct), đọc qua `getComputedStyle`, không hard-code hex.
- Không cần route/`ir.rule`/ACL mới.

### 15.3 Bỏ scope line chart tuần — cập nhật lại mục 8 cũ

- Sửa `test_home_dashboard_json_valid`
  (`test_giai_doan_5_portal_dashboard.py:108`): bỏ dòng
  `self.assertIn('attendance_weekly_series', data)`.
- Mục 8/8.1/8.2/8.3 ở trên (bản gốc 2026-08-15) coi phần "line chart %
  chuyên cần theo tuần"/`attendance_weekly_series` là **đã huỷ, không
  triển khai** — chỉ giữ lại 2 chart (donut điểm danh hôm nay + bar xếp
  hạng lớp) + donut hạnh kiểm mới thêm ở mục 15.2. Không đổi gì khác ở
  mục 8 (route `students_of_concern`, modal FAB 2 mode vẫn đúng như đã
  triển khai).

### 15.4 Fix 2 test "_empty" gsms_core — đổi sang kiểm tra theo fixture riêng

Không đổi hành vi `get_concern_students()`/`get_pending_report_cards()`
(không phải bug) — 2 method này đúng chức năng "trả toàn bộ công ty",
chỉ là **test giả định sai** một DB rỗng. Sửa theo đúng pattern
delta/exclusion đã áp dụng ở mục 14.6 cho các test khác trong cùng file:

- `test_concern_students_empty_when_no_data` → đổi assert: học sinh của
  chính fixture test này (`student_a`/`student_b`, không có buổi vắng/
  hạnh kiểm Yếu nào được tạo trong test) **không xuất hiện** trong danh
  sách `get_concern_students()` — `self.assertNotIn(self.student_a.id, ids)`
  và tương tự cho `student_b`, thay vì `assertEqual(concern, [])`.
- `test_get_pending_report_cards_empty` → tạo 1 `gsms.report.card` cho
  `student_a` ở `state='draft'` (chưa submit), verify **id của card này
  không xuất hiện** trong `get_pending_report_cards()` (đúng vì method
  chỉ lấy `state='submitted'`), thay vì assert toàn bộ list rỗng.

### 15.5 i18n — bổ sung nhãn Giai đoạn 5 còn thiếu (`gsms_core`)

Xác nhận qua audit: `academic_rank` (field + 4 giá trị) và 3 field
`gsms_rank_excellent_min/good_min/average_min` **hoàn toàn chưa có**
trong `vi.po`/hooks — khác nhãn dashboard OWL (mục 13/14) đã dịch đủ.
Cơ chế dịch selection/menu của module này **không đi qua `.po`** mà set
trực tiếp qua ORM trong `gsms_core/hooks.py` (`post_init_fix_translations`,
chỉ chạy ở `post_init_hook` lúc cài mới — xem comment đầu file) — đây
là lý do dù có sửa `hooks.py`, DB `gsms-dev` đang chạy (đã cài từ lâu)
**không tự nhận** bản dịch mới, phải gọi lại hàm này thủ công qua `odoo
shell` sau khi `-u` (không phải lỗi, đúng thiết kế hiện có của module).

Bổ sung vào `gsms_core/hooks.py`:
- `FIELD_DESCRIPTION_FIXES`: thêm `('gsms.report.card', 'academic_rank')`
  → 'Học lực'; `('res.company', 'gsms_rank_excellent_min')` → 'Ngưỡng Giỏi';
  `('res.company', 'gsms_rank_good_min')` → 'Ngưỡng Khá';
  `('res.company', 'gsms_rank_average_min')` → 'Ngưỡng Trung bình'.
  **Đính chính lúc code**: `res.config.settings` có `field_description`
  riêng (không tự copy từ `res.company` qua `_copy_known_translations()`
  vì hàm đó chạy TRƯỚC dict `FIELD_DESCRIPTION_FIXES` trong
  `post_init_fix_translations()`, nên khi copy chạy thì `res.company`
  chưa có bản dịch để copy) — phải thêm 3 dòng riêng cho
  `('res.config.settings', 'gsms_rank_*_min')` tương ứng, không dựa vào
  cơ chế tự copy.
- `SELECTION_FIXES`: thêm 4 dòng `('gsms.report.card', 'academic_rank', <value>)`
  — `excellent`→'Giỏi', `good`→'Khá', `average`→'Trung bình', `weak`→'Yếu'
  (`SELECTION_FIXES` keyed theo `(model, field, value)` riêng biệt theo
  từng model, phải khai đủ 4 dòng dù nghĩa trùng với `gsms.conduct.state`
  — không có cơ chế copy chung cho selection value).
- `MENU_NAME_FIXES`/`ACTION_WINDOW_NAME_FIXES`: thêm
  `menu_galilee_report_cards_pending`/`action_gsms_report_card_pending`
  → 'Học bạ cần duyệt' (cả 2, vì breadcrumb đọc theo tên action, menu
  sidebar đọc theo tên menu).
- `VIEW_TERM_REPLACEMENTS` + thêm 2 xmlid mới vào `VIEW_XMLIDS`
  (`view_gsms_res_config_settings_form`, `view_company_form_inherit_gsms_core`
  — phát hiện lúc code là 2 view này cũng có chuỗi tĩnh "Academic Rank
  Thresholds" cần dịch, ngoài `view_gsms_report_card_form` đã có sẵn):
  `'Recompute Rank': 'Tính lại học lực'`,
  `'Academic Rank Thresholds': 'Ngưỡng học lực'`.
- `CONSTRAINT_MESSAGE_FIXES`: **không áp dụng được** — message ngưỡng
  sai thứ tự ở `res_company.py` là `ValidationError(_())` động (có biến
  `%(excellent).1f`...), không phải `models.Constraint` tĩnh như các
  entry khác trong dict này; dịch qua `.po` chuẩn (`_()` đã bọc sẵn
  trong code) — thêm msgid/msgstr tương ứng vào `vi.po`.
- **Ngoài phạm vi, không sửa trong việc này**: `Fair` (chỉ dùng riêng ở
  `gsms.conduct.state`, không liên quan `academic_rank`) và các nhãn
  i18n khác ngoài Giai đoạn 5 nếu phát hiện thêm — đúng ghi chú đã có ở
  mục 14 ("cần 1 việc riêng để bổ sung toàn bộ i18n").

**Cách áp dụng cho DB `gsms-dev` hiện tại** (module đã cài, không chạy
lại `post_init_hook`): sau khi `-u gsms_core`, mở `odoo shell -d
gsms-dev`, gọi thủ công
`from odoo.addons.gsms_core.hooks import post_init_fix_translations;
post_init_fix_translations(env); env.cr.commit()` — hàm này ORM-write
trực tiếp, an toàn để gọi lại nhiều lần (idempotent, chỉ ghi đè đúng
field/selection/menu liệt kê trong dict). Đã verify qua DB trực tiếp
(`ir.model.fields`/`ir.model.fields.selection`/`get_field_translations()`)
— tất cả nhãn ORM-write đều đúng ngay sau khi gọi thủ công.

**Phát hiện thêm — nguyên nhân gốc thật của gotcha `.po` không nạp đúng**
(2026-08-23, xem chi tiết đầy đủ ở comment đầu `gsms_core/hooks.py`):
verify message lỗi `ValidationError` qua `odoo shell` (`vi_env._(...)`)
ban đầu **vẫn trả tiếng Anh** dù `.po` có msgid/msgstr đúng và log xác
nhận "loading translation file ... vi.po". Đọc trực tiếp
`odoo/tools/translate.py` (không suy đoán) phát hiện: `PoFileReader`
tự tìm `<module>.pot` cùng thư mục và **merge `.po` vào `.pot`** qua
`polib.merge()` — entry nào trong `.po` không có trong `.pot` bị đánh
dấu `obsolete` và bị `PoFileReader.__iter__` **bỏ qua thẳng, không báo
lỗi**. `gsms_core/i18n/gsms_core.pot` đã **cũ từ 2026-08-15** (không
được regenerate khi các phase sau thêm field/message mới) → mọi msgid
code (`_()`) thêm sau ngày đó vào `vi.po` đều bị âm thầm bỏ qua theo
đúng cơ chế này — **đây chính là nguyên nhân gốc của "gotcha 5/6"** đã
ghi nhận từ Giai đoạn 3' mà trước đó chưa xác định được. Field label/
selection/menu/view-term **không bị ảnh hưởng** vì đi qua ORM-write
(`hooks.py`) thay vì qua `.po`/`.pot`.
- **Fix**: regenerate `gsms_core.pot` bằng
  `odoo i18n export -d gsms-dev -l pot -o gsms_core/i18n/gsms_core.pot gsms_core`
  (CLI Odoo 19 dùng subcommand `i18n export`, không còn cờ
  `--i18n-export` như bản cũ) — sau đó `-u gsms_core --i18n-overwrite`,
  verify lại qua `odoo shell`: message dịch đúng
  "Ngưỡng học lực phải giảm dần: Giỏi (8.0) > Khá (9.0) > Trung bình
  (5.0) > 0." — xác nhận fix đúng gốc, không phải vá tạm.
- `gsms_portal` không gặp gotcha này vì module chưa từng có file
  `.pot` — `get_pot_path()` trả `False`, `PoFileReader` không merge/
  obsolete gì, mọi entry `.po` được nạp bình thường.
- **Khuyến nghị cho các giai đoạn sau** (đã ghi vào comment đầu
  `gsms_core/hooks.py`): mỗi khi thêm msgid `_()` mới vào `vi.po`, phải
  regenerate lại `gsms_core.pot` bằng lệnh trên trước khi `-u`, nếu
  không bản dịch mới sẽ bị bỏ qua âm thầm giống trường hợp này.

### 15.6 Test bổ sung/sửa

- Sửa `test_giai_doan_5_portal_dashboard.py`: bỏ assert
  `attendance_weekly_series` (mục 15.3); `test_home_has_chart_canvases`
  giữ nguyên (không sửa test), chỉ cần code mục 15.2 làm nó pass thật.
- Sửa `test_giai_doan_5_dashboard_admin.py`: 2 test theo mục 15.4.
- Không cần test mới cho i18n (đã có quy trình verify qua DB ở mục 7,
  thực hiện bằng tay lúc verify, không phải unit test).

### 15.7 Files thay đổi

| File | Thay đổi |
|---|---|
| `gsms_portal/views/gsms_website_templates.xml` | Thêm card + canvas `gsms-conduct-chart` (mục 15.2). |
| `gsms_portal/static/src/js/gsms_dashboard.js` | Thêm `_renderConductDoughnut()` (mục 15.2). |
| `gsms_portal/tests/test_giai_doan_5_portal_dashboard.py` | Bỏ assert `attendance_weekly_series` (mục 15.3). |
| `gsms_core/tests/test_giai_doan_5_dashboard_admin.py` | Sửa 2 test theo mục 15.4. |
| `gsms_core/hooks.py` | Thêm entry `FIELD_DESCRIPTION_FIXES`/`SELECTION_FIXES`/`MENU_NAME_FIXES`/`ACTION_WINDOW_NAME_FIXES`/`VIEW_XMLIDS`/`VIEW_TERM_REPLACEMENTS` (mục 15.5); cập nhật comment đầu file ghi rõ nguyên nhân gốc gotcha i18n vừa xác định. |
| `gsms_core/i18n/vi.po` | Thêm msgid/msgstr cho message lỗi ngưỡng sai thứ tự (mục 15.5). |
| `gsms_core/i18n/gsms_core.pot` | Regenerate qua `odoo i18n export` — đồng bộ lại với code hiện tại (đã lỗi thời từ 2026-08-15, nguyên nhân gốc gotcha i18n, mục 15.5). |
| `docs/giai-doan-5-bao-cao-dashboard.md` | Cập nhật mục 8 (huỷ line chart tuần), cập nhật trạng thái mục 15. |

### 15.8 DoD

- `docker compose ... --test-enable --stop-after-init` chạy sạch cho
  `gsms_core`/`gsms_portal` **trừ** `test_vietnamese_translations_applied`
  (ngoài phạm vi Giai đoạn 5, đã báo lại cho người dùng, không thuộc DoD
  của việc này) — **đã verify (2026-08-24)**: chạy full suite thật,
  `1 failed, 0 error(s) of 203 tests`, đúng 1 test ngoài phạm vi kể trên.
- Donut "Conduct Distribution" hiển thị đúng trên `/gsms`, màu khớp
  đúng 4 màu state button ở trang Conduct — verify qua
  `test_home_has_chart_canvases` (HttpCase, đã pass).
- `academic_rank`/3 field ngưỡng/menu "Học bạ cần duyệt"/nút "Recompute
  Rank"/tiêu đề "Academic Rank Thresholds"/message lỗi ngưỡng sai thứ
  tự hiển thị đúng tiếng Việt — **đã verify qua đọc DB/`odoo shell`
  trực tiếp** (không chỉ tin `-u` đã nạp đủ), bao gồm cả bước regenerate
  `gsms_core.pot` bắt buộc để message lỗi dịch đúng (mục 15.5).
- Trạng thái mục 15 đã cập nhật thành "Đã triển khai".

## 16. Bổ sung — Thiết kế lại Dashboard Admin theo góc nhìn Hiệu trưởng (2026-08-24)

> **Trạng thái mục này: Phase 1 đã triển khai (2026-08-24); Phase 2 đã
> code xong (2026-08-28), test pass — chờ verify bằng mắt trong browser
> thật trước khi coi là "Đã triển khai" hoàn tất** (xem mục 16.15). Backlog
> (mục 16.10) vẫn chưa triển khai.

### 16.0 Bối cảnh — vì sao viết lại

Người dùng yêu cầu đóng vai **Hiệu trưởng quản lý một trường Giáo lý lớn
và phức tạp** (nhiều khối, nhiều lớp, nhiều giáo lý viên, hàng nghìn học
sinh — đúng quy mô đã nêu ở `PROJECT_OVERVIEW.md` mục 2, "1.000–5.000
học sinh") để rà soát lại dashboard Admin hiện tại (mục 13/14, OWL
component `gsms.admin_dashboard_js`) — nhận định: dashboard **quá sơ sài
so với nhu cầu thật của người quản lý một trường lớn**. Đã audit trực
tiếp code thật (`gsms_core/models/gsms_dashboard.py`, `admin_dashboard.js`/
`.xml`, và các model liên quan) trước khi kết luận, không suy đoán suông.

**Hiện trạng cụ thể** (6 khối, đúng mục 13/14): 4 thẻ số liệu (Students/
Classes/Teachers/Report Cards Pending) + bộ lọc tháng (chỉ chi phối 2
khối) + 2x2 grid (Attendance doughnut theo tháng, Class Attendance
Ranking bar — flat list mọi lớp không phân khối, Students of Concern
table, Conduct Distribution doughnut).

### 16.1 Tham khảo thiết kế

Người dùng gửi 2 ảnh tham khảo phong cách/bố cục (không dùng để copy y
nguyên — chỉ lấy tinh thần bố cục, đổi hẳn nội dung cho đúng nghiệp vụ
Giáo lý, đúng cách đã áp dụng ở mục 8.1 với ảnh CloudGo trước đây):

1. **`docs/image/Dashboard.webp`** — dashboard mẫu tổng quát: 4 thẻ KPI
   dạng vòng tròn tiến trình (radial progress) + số lớn, 1 biểu đồ
   đường (line) lớn theo 12 tháng, 1 cụm biểu đồ nhỏ (bar/donut/radar) +
   danh sách hoạt động bên phải, gauge % ở cuối. Điểm lấy: **đa dạng
   loại biểu đồ** (không chỉ doughnut lặp lại 2 lần như hiện tại) và
   **có xu hướng theo thời gian** (line chart 12 tháng) — thứ dashboard
   hiện tại hoàn toàn thiếu.
2. **Dashboard "Giao việc"** (ảnh chụp gửi qua chat 2026-08-24, không có
   file lưu trong repo) — dashboard quản lý công việc/KPI nhân viên,
   layout gồm:
   - Header + **1 dòng filter ngang** ngay dưới tiêu đề: 2 dropdown scope
     ("Tất cả phòng ban"/"Tất cả dự án") + 1 dropdown thời gian ("Tháng
     này") + nút xuất báo cáo + 2 nút tạo nhanh.
   - 4 thẻ KPI: nhãn viết hoa nhỏ + icon màu ở góc + **số lớn** + **dòng
     phụ có mũi tên xu hướng và delta so với kỳ trước** (vd. "+5% so với
     tuần trước", "Cần duyệt trong hôm nay") — khác hẳn thẻ hiện tại của
     GSMS (chỉ có số trơn, không có ngữ cảnh xu hướng).
   - 3 card biểu đồ: (a) **stacked bar theo từng thực thể** (mỗi dự án 1
     cột, chồng 3 trạng thái Đang làm/Hoàn thành/Quá hạn) có **thanh cuộn
     ngang** khi nhiều cột; (b) **bar đôi so với đường mục tiêu** (giờ
     làm thực tế/phân bổ, có 1 đường ngang "Mục tiêu trung bình"); (c)
     **danh sách xếp hạng có thanh ngang tỉ lệ** ("Vi phạm chuyên cần" —
     mỗi dòng = 1 người, thanh ngang chia 2 màu theo tỉ lệ, số lần bên
     phải, sort giảm dần theo mức độ nghiêm trọng, có thể click xem chi
     tiết) — đây là 1 dạng widget GSMS **chưa có** (khác hẳn table trơn
     "Students of Concern" hiện tại), rất hợp để thay cho danh sách top
     học sinh vắng nhiều/lớp chuyên cần thấp.

   Điểm lấy cho GSMS: (1) **filter bar toàn cục** thay cho chỉ có nút
   lùi/tiến tháng lẻ loi; (2) **thẻ KPI có delta/xu hướng**, không phải
   số trơn; (3) **widget "ranked list + thanh ngang tỉ lệ"** cho các
   danh sách xếp hạng/cảnh báo; (4) **cuộn ngang** cho biểu đồ nhiều cột
   khi trường có nhiều lớp/khối, thay vì để Chart.js tự bẹp nhãn.
   Không lấy 2 nút "+Tạo nhiệm vụ/+Tạo dự án" — Admin GSMS đã có menu
   tạo mới chuẩn của Odoo, thêm nút tắt ở dashboard là dư, đi ngược
   nguyên tắc "không over-engineer" (`CLAUDE.md` mục 9).

### 16.2 Đã xác nhận với người dùng (2026-08-24)

1. **Phạm vi**: chỉ làm lại dashboard **Admin** (`gsms.admin_dashboard_js`,
   đối tượng Cha xứ/Trưởng xứ đoàn/School Admin — đúng vai "Hiệu trưởng"
   được giao). **Không đụng** dashboard Portal (Giáo lý viên, mục 8/15) —
   giữ nguyên như đã triển khai.
2. **Mức độ**: thiết kế **toàn diện** theo đúng góc nhìn Hiệu trưởng
   (không chỉ 3-5 chỉ số), nhưng **chia rõ Phase 1 (must-have)/Phase 2
   (nice-to-have)/Backlog** để dev triển khai từng phần, không làm một
   lần quá lớn.
3. **Bí tích** (Rước lễ lần đầu/Thêm sức — `gsms.student.sacrament` đã
   có sẵn model từ trước, chưa từng lên dashboard): đưa vào — đúng sứ
   mạng cốt lõi của trường Giáo lý (khác trường học thường), dữ liệu đã
   có sẵn, chỉ cần thêm 1 widget đọc dữ liệu.

### 16.3 Phát hiện khi audit code Admin dashboard hiện tại

Rà soát trực tiếp `gsms_dashboard.py`/`admin_dashboard.js`/các model liên
quan (không suy đoán) phát hiện thêm các vấn đề **ngoài** phạm vi "thiếu
chỉ số" — cần biết trước khi thiết kế lại vì ảnh hưởng đúng/sai số liệu:

1. **`get_summary_counts()` không lọc theo năm học** — `search_count`
   trên `gsms.class`/`gsms.teacher`/`gsms.student` chỉ lọc `active=True`,
   không lọc `academic_year_id`. Với 1 trường vận hành nhiều năm (đúng
   kịch bản "trường lớn phức tạp"), số "Classes" trên dashboard là
   **tổng tất cả lớp từng tạo ở mọi năm học còn active**, không phải "số
   lớp năm học này" như Hiệu trưởng kỳ vọng khi nhìn dashboard — càng
   nhiều năm dữ liệu tích luỹ, số này càng sai lệch xa thực tế vận hành
   hiện tại. Đây là **lỗi cần vá ở Phase 1**, không phải chỉ thêm tính
   năng mới.
2. **Không có chỉ số nào dùng `academic_rank`** dù field này (Selection,
   `store=True`) được thêm chính trong Giai đoạn 5 này (mục 3.2) và đã
   verify test/i18n đầy đủ (mục 15.5/15.8) — chỉ dùng được qua pivot thủ
   công (mục 5.1), Hiệu trưởng không rành thao tác Odoo (đúng nhận định
   đã ghi ở mục 1) sẽ không bao giờ thấy số liệu học lực nếu không tự mở
   pivot. Đây là lỗ hổng lớn nhất của Đợt 1 hiện tại.
3. **Tiêu chí "học sinh cần quan tâm" lệch giữa Admin và Portal** —
   `get_concern_students()` (Admin, mục 13) chỉ dùng thuật toán "vắng
   liên tiếp ≥3 tuần gần nhất"; `_get_students_of_concern()` (Portal,
   mục 8/15) dùng tiêu chí đã chốt với người dùng ở mục 10.11 ("vắng
   ≥3 buổi/học kỳ HOẶC hạnh kiểm Yếu gần nhất"). 2 thuật toán cho **2 kết
   quả khác nhau** cho cùng 1 khái niệm nghiệp vụ — nếu Cha xứ (xem
   Admin) và Giáo lý viên (xem Portal) trao đổi về "học sinh cần quan
   tâm" mà số liệu không khớp sẽ gây hoang mang. Cần quyết định lại (mục
   16.9, điểm 2) — không tự ý chọn 1 trong 2 mà không hỏi vì đây là thay
   đổi hành vi nghiệp vụ, không phải bug thuần kỹ thuật.
4. **`gsms.session.instance.state` không có tín hiệu "đã điểm danh"
   đáng tin cậy trong luồng thực tế** — `attendance_save()`
   (`gsms_website.py:462`) chỉ ghi `state` của từng `gsms.attendance`,
   **không bao giờ** set `session_instance.state = 'done'` ở bất kỳ nơi
   nào trong luồng Portal thật (chỉ thấy set tay trong test). Vì mọi
   `gsms.attendance` được tạo sẵn với `state` mặc định `'present'` cho
   toàn bộ học sinh khi sinh buổi (`action_generate_instances()`/
   `get_or_create_for_class_today()`), không có cách phân biệt đáng tin
   cậy giữa "giáo lý viên đã điểm danh thật" và "buổi mới sinh, chưa ai
   đụng vào" chỉ từ dữ liệu hiện có → **chặn kỹ thuật** cho ý tưởng KPI
   "buổi học chưa điểm danh hôm nay" (đưa vào Backlog, mục 16.10).
   **Phát hiện phụ, ngoài phạm vi sửa ở đây** (thuộc Portal/mục 15, chỉ
   báo lại không sửa): vì hệ quả của cùng nguyên nhân, `class_ranking`
   trong `_compute_dashboard_stats()` (Portal, `gsms_website.py:81-84`)
   lọc `('state', '=', 'done')` trên `session_instance` — nếu `state`
   không bao giờ được set `'done'`, khối `cls_instances` luôn rỗng, và
   "Class Attendance Ranking" ở Portal (mục 8.2) **luôn trả 0%** cho mọi
   lớp bất kể dữ liệu điểm danh thật. Cần người dùng xác nhận có muốn xử
   lý riêng (ngoài phạm vi Admin của mục 16) hay không.

### 16.4 Phân tích chỉ số theo góc nhìn Hiệu trưởng

Phân nhóm theo câu hỏi thật mà một Hiệu trưởng quản lý trường lớn cần
trả lời được **ngay khi mở dashboard, không cần hỏi ai**. Mọi chỉ số chỉ
suy ra từ model đã có (đúng mục 3.3/`CLAUDE.md` mục 3.1) — không thêm
model mới; cột "Field mới?" ghi rõ khi cần 1 field nhỏ trên model có sẵn.

**Nhóm A — Quy mô & tuyển sinh**

| Chỉ số | Vì sao Hiệu trưởng cần | Nguồn dữ liệu | Field mới? |
|---|---|---|---|
| Tổng học sinh/lớp/giáo lý viên **năm học hiện tại** | Số đang vận hành thật, không lẫn năm cũ (vá lỗi mục 16.3.1) | `gsms.enrollment`/`gsms.class` lọc `academic_year_id` | Không |
| Sĩ số trung bình/lớp | Phát hiện lớp quá tải hoặc quá ít học sinh | `enrollment_ids` / `class_count` | Không |
| Số lớp theo khối (bar) | Trường lớn nhiều khối — cần thấy phân bổ, không phải 1 số tổng | `gsms.class` group `level_id` | Không |
| So sánh số học sinh năm nay/năm trước (delta) | Xu hướng tuyển sinh tăng/giảm | `gsms.enrollment` 2 năm học liền kề (ẩn nếu <2 năm dữ liệu) | Không |

**Nhóm B — Chuyên cần**

| Chỉ số | Vì sao Hiệu trưởng cần | Nguồn dữ liệu | Field mới? |
|---|---|---|---|
| % chuyên cần tháng này + delta so tháng trước | Biết ngay đang tốt/xấu hơn tháng trước, không phải tự so bằng mắt | `gsms.attendance` (đã có `get_attendance_by_month`, thêm truy vấn tháng trước) | Không |
| **Xu hướng chuyên cần theo tháng trong năm học** (line chart) | Phát hiện xu hướng giảm dần cả học kỳ — thứ 1 con số tháng đơn lẻ không thấy được | `gsms.attendance` group theo tháng, `avg(is_present)` | Không |
| Xếp hạng lớp theo chuyên cần, lọc theo khối | So sánh đúng nhóm (Rước lễ 1 vs Rước lễ 2), không so lẫn lộn mọi khối | `get_class_attendance_ranking` + filter `level_id` | Không |
| Top học sinh vắng nhiều nhất (ranked list + thanh ngang) | Ưu tiên can thiệp sớm, đúng phong cách "Vi phạm chuyên cần" ở ảnh tham khảo 2 | `gsms.attendance` state=absent, group `student_id` | Không |

**Nhóm C — Học tập & hạnh kiểm**

| Chỉ số | Vì sao Hiệu trưởng cần | Nguồn dữ liệu | Field mới? |
|---|---|---|---|
| **Phân bổ học lực** (Giỏi/Khá/TB/Yếu) toàn trường | Lỗ hổng lớn nhất hiện tại (mục 16.3.2) — field đã có, chưa hề lên dashboard | `gsms.report.card.academic_rank` | Không |
| Số học sinh học lực Yếu (thẻ KPI riêng, cảnh báo đỏ) | Con số cần thấy ngay, không phải đọc trong biểu đồ | như trên, `count` domain `academic_rank='weak'` | Không |
| Tỷ lệ Lên lớp/Xét lại/Ở lại (`conclusion`) | Chỉ số tổng kết năm học quan trọng nhất với Hiệu trưởng | `gsms.report.card.conclusion` | Không |
| Điểm trung bình theo môn (phát hiện môn yếu toàn trường) | Biết môn nào cần hỗ trợ giáo lý viên/chương trình | `gsms.grade` group `subject_id`, `avg(score)` | Không |
| Hạnh kiểm — giữ nguyên donut hiện có | Đã đúng, không đổi | `gsms.conduct` | Không |

**Nhóm D — Vận hành & tuân thủ giáo lý viên**

| Chỉ số | Vì sao Hiệu trưởng cần | Nguồn dữ liệu | Field mới? |
|---|---|---|---|
| Lớp chưa có giáo lý viên chủ nhiệm | Rủi ro vận hành nghiêm trọng (lớp không ai chịu trách nhiệm) — phải thấy ngay, không đợi ai báo | `gsms.class` không có `class_teacher_ids` với `role='homeroom'` | Không |
| Giáo lý viên chưa được phân lớp nào | Vệ sinh dữ liệu — nhân sự "ma" hoặc phân công thiếu | `gsms.teacher` không có `class_teacher_ids` | Không |
| Tỷ lệ lớp đã nhập đủ điểm mọi môn trong kỳ | Phát hiện lớp trễ deadline nhập điểm | `gsms.grade` group `class_id`/`subject_id` so với số môn kỳ vọng của khối | Không |
| ~~Buổi học chưa điểm danh hôm nay~~ | **Backlog — chặn kỹ thuật**, xem mục 16.3.4 | — | Cần quyết định cơ chế mới trước |

**Nhóm E — Phê duyệt học bạ (SLA)**

| Chỉ số | Vì sao Hiệu trưởng cần | Nguồn dữ liệu | Field mới? |
|---|---|---|---|
| Học bạ chờ duyệt — đã có, giữ nguyên | Đã đúng | `gsms.report.card` state=submitted | Không |
| Số học bạ chờ **quá 3/7 ngày** (aging) | Với hàng nghìn học sinh, danh sách chờ duyệt có thể rất dài — cần biết cái nào tồn đọng lâu để ưu tiên | Cần mốc thời gian "nộp lúc nào" | **Có** — xem mục 16.9 điểm 1 |
| Thời gian duyệt trung bình (submit→approve/reject) | Đo hiệu quả quy trình duyệt của Cha xứ/Trưởng xứ đoàn | Cần mốc "nộp"/"duyệt" | **Có** — như trên |
| Tỷ lệ học bạ bị từ chối/tổng đã nộp | Chất lượng nhập liệu của giáo lý viên | `gsms.report.card` state counts | Không |

**Nhóm F — Bí tích** (đã xác nhận đưa vào, mục 16.2.3)

| Chỉ số | Vì sao Hiệu trưởng cần | Nguồn dữ liệu | Field mới? |
|---|---|---|---|
| Tiến độ theo loại Bí tích (Done/Not Done/Unknown) | Đúng sứ mạng cốt lõi trường Giáo lý — khác trường học thường | `gsms.student.sacrament` group `sacrament_type`+`state` | Không |
| Số hồ sơ "Unknown" cao → cảnh báo thiếu dữ liệu | Cần đôn đốc thu thập hồ sơ, không lẫn với "chưa làm" | như trên | Không |

**Nhóm G — Bộ lọc & điều hướng toàn cục**

| Thay đổi | Vì sao | Ghi chú |
|---|---|---|
| Filter bar: Khối + Năm học + Tháng (gộp nút lùi/tiến hiện có) | Trường lớn nhiều khối/nhiều năm — Hiệu trưởng cần thu hẹp phạm vi xem mà không đợi cuộn hết danh sách | Đặt ngay dưới header, đúng vị trí ảnh tham khảo 2 |
| Nút "Xuất báo cáo" trên mỗi card, mở pivot/list có sẵn (mục 4/5.1) | Tận dụng Export Excel/pivot đã có, không tự viết export riêng (`CLAUDE.md` mục 3.1) | Domain kế thừa đúng filter đang chọn trên dashboard |

### 16.5 Layout mới (wireframe)

```
┌───────────────────────────────────────────────────────────────────┐
│ Dashboard                                          24/08/2026     │
├───────────────────────────────────────────────────────────────────┤
│ [Khối: Tất cả ▾] [Năm học: 2026-2027 ▾] [‹ 08/2026 ›]  [Xuất ▾]   │  ← filter bar mới (nhóm G)
├───────────────────────────────────────────────────────────────────┤
│ [Students] [Classes] [Teachers] [Pending Cards] [Attendance +Δ] [Weak Rank] │ ← 6 thẻ KPI (4 cũ + 2 mới, nhóm A/B/C)
├───────────────────────────────────────────────────────────────────┤
│  Xu hướng chuyên cần theo tháng (line, cả năm học)     [Xuất]     │ ← MỚI, nhóm B — hàng riêng, full width
├───────────────────────────────┬─────────────────────────────────┤
│ Xếp hạng lớp theo chuyên cần   │ Top học sinh vắng nhiều nhất     │ ← nhóm B, bar (cuộn ngang) + ranked-list widget MỚI
│ (lọc theo khối đang chọn)      │ (thanh ngang tỉ lệ, click→form)  │
├───────────────────────────────┼─────────────────────────────────┤
│ Phân bổ học lực (MỚI)         │ Hạnh kiểm (giữ nguyên)           │ ← nhóm C
├───────────────────────────────┼─────────────────────────────────┤
│ Lớp chưa có GLV chủ nhiệm (MỚI, cảnh báo đỏ nếu >0)              │ ← nhóm D, full width, dạng list cảnh báo
├───────────────────────────────┼─────────────────────────────────┤
│ Học bạ chờ duyệt (aging)      │ Tiến độ Bí tích (MỚI)            │ ← nhóm E + F
└───────────────────────────────┴─────────────────────────────────┘
```

Widget mới **"ranked list + thanh ngang tỉ lệ"** (tái sử dụng cho "Top
học sinh vắng nhiều nhất", có thể dùng lại cho Phase 2 nếu cần thêm
danh sách xếp hạng khác) — không phải Chart.js, render HTML/CSS thuần
(`<div>` chia tỉ lệ theo `width: %`), theo đúng cấu trúc ảnh tham khảo
2 (tên/nhãn bên trái, thanh ngang tỉ lệ giữa, số bên phải, click mở
form liên quan).

### 16.6 Backend — `gsms_dashboard.py` (method mới/sửa)

| Method | Loại | Ghi chú |
|---|---|---|
| `get_summary_counts(year_id=None)` | **Sửa** | Thêm tham số, lọc `gsms.class`/`gsms.enrollment` theo năm học (mặc định năm `is_current`); giữ `teachers` là tổng toàn trường `active=True` (giáo lý viên là thực thể xuyên năm) — xem quyết định cần chốt ở mục 16.9. |
| `get_academic_rank_distribution(year_id=None, level_id=None)` | **Mới** | `read_group` trên `gsms.report.card`, group `academic_rank`, filter `academic_year_id`/`class_id.level_id`. |
| `get_attendance_trend(year_id=None)` | **Mới** | `read_group` `gsms.attendance` theo tháng trong khoảng năm học (dùng `date_start`/`date_end` của `gsms.academic.year`), measure `is_present:avg`. |
| `get_top_absent_students(limit=10, year_id=None, level_id=None)` | **Mới** | `read_group` `gsms.attendance` domain `state='absent'`, group `student_id`, sort desc, limit, join `name`/`mshs`. |
| `get_class_attendance_ranking(year=None, month=None, level_id=None)` | **Sửa** | Thêm `level_id` filter (không đổi logic tính đã có ở mục 14.3). |
| `get_classes_without_homeroom(year_id=None)` | **Mới** | `gsms.class` domain năm học, loại các lớp có `class_teacher_ids.role='homeroom'`. |
| `get_teachers_without_class()` | **Mới** | `gsms.teacher` domain `active=True` không có `class_teacher_ids`. |
| `get_conclusion_distribution(year_id=None)` | **Mới** (Phase 2) | `read_group` `gsms.report.card` group `conclusion`, filter năm học. |
| `get_subject_average(year_id=None, term_id=None)` | **Mới** (Phase 2) | `read_group` `gsms.grade` group `subject_id`, `avg(score)`. |
| `get_sacrament_progress()` | **Mới** | `read_group` `gsms.student.sacrament` group `sacrament_type`+`state`. |
| `get_pending_report_cards_aging(year_id=None)` | **Mới** (Phase 2, phụ thuộc field mới mục 16.9.1) | Đếm theo bucket `<3 ngày`/`3-7 ngày`/`>7 ngày` dựa `submitted_date`. |
| `get_academic_years()` / `get_levels()` | **Mới** | Trả list cho 2 dropdown filter (id/name), scope theo `company_id` hiện tại (tự động qua `ir.rule`). |

Mọi method mới đều `@api.model`, chạy qua ORM user hiện tại — tự động
lọc theo `company_id` nhờ `ir.rule` đã có (đúng nguyên tắc mục 6, không
cần rule/ACL mới).

### 16.7 Frontend — OWL component (thay đổi)

- **State mới**: `filters = { year_id, level_id }` (dropdown Khối/Năm
  học) — khi đổi, gọi lại toàn bộ method có tham số lọc tương ứng (giữ
  nguyên cơ chế `selectedMonth`/`currentMonthAnchor` hiện có cho phần
  tháng, chỉ thêm `year_id`/`level_id` chạy song song).
- **6 thẻ KPI**: thêm "Attendance This Month" (kèm dòng phụ delta %) và
  "Weak Academic Rank" (số học sinh Yếu, class đỏ nếu >0) vào hàng thẻ
  hiện có.
- **Line chart mới** (`Chart.js type: 'line'`) cho xu hướng chuyên cần —
  1 card full-width riêng, đặt trước 2x2 grid.
- **Doughnut mới** "Phân bổ học lực" — cùng pattern `renderPieConduct()`
  hiện có, map màu riêng (không dùng lại 4 màu present/late/excused/
  absent vì đây là khái niệm khác — chọn 4 màu mới nhất quán, vd thang
  xanh đậm→đỏ theo mức Giỏi→Yếu).
- **Widget "ranked list + thanh ngang"** (component/hàm render riêng
  trong `admin_dashboard.js`, không phải Chart.js) cho "Top học sinh
  vắng nhiều nhất" — thay hẳn bảng "Students of Concern" hiện tại (giữ
  hoặc đổi tên theo quyết định mục 16.9.2).
- **List cảnh báo** "Lớp chưa có giáo lý viên chủ nhiệm" — table đơn
  giản, `t-if` ẩn card nếu rỗng (không hiện "0" gây rối mắt), badge đỏ
  số lượng nếu >0, click mở form lớp.
- **Doughnut/stacked bar mới** "Tiến độ Bí tích" — 1 card, mỗi
  `sacrament_type` (Baptism/Communion/Confirmation) 1 nhóm 3 màu (Done/
  Not Done/Unknown).
- **Filter bar**: 2 `<select>` mới (Khối, Năm học) đặt cạnh thanh điều
  hướng tháng hiện có (`o_gsms_month_nav`), gộp thành 1 hàng
  `o_gsms_filter_bar`.
- **Nút "Xuất báo cáo"** trên mỗi card (icon nhỏ góc phải, giống
  `o_gsms_month_nav`/nút download ở ảnh tham khảo 2) — gọi
  `this.action.doAction({type:'ir.actions.act_window', res_model: ...,
  view_mode:'pivot,list', domain: [...]})` tái dùng action pivot đã có ở
  mục 5.1, domain truyền đúng filter đang chọn trên dashboard.

### 16.8 Permission/scope

Không cần `ir.rule`/ACL mới — mọi method mới đọc qua ORM user hiện tại,
tự động lọc `company_id` giống các method đã có (đúng mục 6, đã verify
lại nguyên tắc này không đổi cho các method mới). `get_academic_years()`/
`get_levels()` cũng tự scope theo company vì `gsms.academic.year`/
`gsms.level` đều có `company_id`.

### 16.9 Đã xác nhận với người dùng (vòng 2, 2026-08-24)

1. **Thêm 2 field mới** `submitted_date`/`approved_date` (Datetime,
   readonly, set trong `action_submit()`/`action_approve()` của
   `gsms.report.card`) để tính KPI "tuổi chờ duyệt"/"thời gian duyệt
   trung bình" (nhóm E, Phase 2) — **đồng ý thêm**, cho phép làm Phase 2
   khi tới lượt (chưa code trong Phase 1, xem mục 16.14).
2. **Tiêu chí "học sinh cần quan tâm" trên Admin** — **đổi để khớp đúng
   Portal** (vắng ≥3 buổi/kỳ HOẶC hạnh kiểm Yếu, mục 10.11), bỏ hẳn thuật
   toán "vắng liên tiếp ≥3 tuần" cũ của mục 13 — **đã code trong Phase 1**
   (`get_concern_students()`, xem mục 16.14.2).
3. **Ngưỡng "Top N"**: dùng mặc định Top 10 học sinh + cuộn ngang khi >8
   lớp — **đã áp dụng trong Phase 1**.

Ngoài 3 điểm trên, 1 phát hiện phụ (mục 16.3.4, bug tiềm ẩn ở
`_compute_dashboard_stats()` Portal — `class_attendance_ranking` luôn có
thể trả 0%) **không thuộc phạm vi mục 16 này** (Admin only, mục 16.2.1)
— chỉ báo lại, xử lý riêng nếu người dùng xác nhận cần.

### 16.10 Kế hoạch triển khai theo Phase

**Phase 1 (must-have, làm ngay sau khi xác nhận mục 16.9)**

1. Vá `get_summary_counts()` lọc theo năm học hiện tại (mục 16.3.1).
2. Thêm filter bar Khối + Năm học (mục 16.7), áp cho mọi method liên
   quan.
3. Thêm doughnut "Phân bổ học lực" + thẻ KPI "Weak Academic Rank" (nhóm
   C) — vá lỗ hổng lớn nhất.
4. Thêm line chart "Xu hướng chuyên cần theo tháng" (nhóm B).
5. Thêm thẻ KPI "Attendance This Month" kèm delta so tháng trước (nhóm
   B).
6. Đổi "Students of Concern" → widget ranked-list "Top học sinh vắng
   nhiều nhất" (nhóm B), áp dụng đúng quyết định mục 16.9.2.
7. Thêm list cảnh báo "Lớp chưa có giáo lý viên chủ nhiệm" (nhóm D).
8. Thêm doughnut "Tiến độ Bí tích" (nhóm F, đã xác nhận mục 16.2.3).
9. Thêm nút "Xuất báo cáo" trên các card chính (nhóm G).
10. Test + i18n theo mục 16.11/16.12, cập nhật trạng thái mục 16 thành
    "Đã triển khai".

**Phase 2 (nice-to-have, sau khi Phase 1 verify xong)**

1. Breakdown theo khối cho ranking lớp/học lực/hạnh kiểm (lọc sâu hơn
   filter Khối đã có ở Phase 1).
2. So sánh số học sinh năm nay/năm trước (YoY).
3. Tỷ lệ Lên lớp/Xét lại/Ở lại (`conclusion`).
4. Điểm trung bình theo môn (phát hiện môn yếu toàn trường).
5. "Tuổi chờ duyệt" học bạ + thời gian duyệt trung bình — phụ thuộc
   quyết định mục 16.9.1 (thêm field `submitted_date`/`approved_date`).
6. "Giáo lý viên chưa được phân lớp" (data hygiene, nhóm D).
7. Tỷ lệ lớp đã nhập đủ điểm mọi môn trong kỳ (nhóm D).

**Backlog (không làm trong việc này, có lý do chặn rõ ràng)**

1. "Buổi học chưa điểm danh hôm nay" — chặn kỹ thuật (mục 16.3.4), cần
   quyết định thêm cơ chế (vd. nút "Hoàn tất điểm danh" ở Portal set
   `session_instance.state='done'`) trước khi làm được KPI đáng tin.
2. Tổng hợp đa trường (cross-company) cho Super Admin quản lý nhiều
   giáo xứ — hiện xem riêng từng company qua company switcher của Odoo;
   để sau nếu có nhu cầu SaaS multi-school thật (đúng định hướng
   `PROJECT_OVERVIEW.md` mục 2.6).
3. "Bí tích cần làm năm nay theo khối/độ tuổi" — cần field mới xác định
   "năm dự kiến làm bí tích" trên `gsms.student.sacrament`, hiện chưa có
   field này, không tự đoán thêm (đúng mục 9 `CLAUDE.md`).

### 16.11 i18n

Nhãn mới (thẻ KPI, tiêu đề card, nhãn dropdown filter, label ranked-list)
dùng `_t()` (JS, theo đúng pattern hiện có ở `admin_dashboard.js`/`.xml`)
— tự dịch theo ngôn ngữ user. Bổ sung `gsms_core/i18n/vi.po` +
`hooks.py` nếu có nhãn tĩnh nào đi qua field/menu mới (vd nếu Phase 1
thêm field `submitted_date` — String label cần vào
`FIELD_DESCRIPTION_FIXES` như các field trước, xem mục 15.5) — verify
qua DB/`odoo shell`, không chỉ tin `.po` (đúng bài học mục 7/15.5, và
nhớ regenerate `gsms_core.pot` nếu thêm `_()` mới trong Python).

### 16.12 Kiểm thử / DoD (Phase 1)

- Unit test: `get_summary_counts(year_id=...)` trả đúng số theo năm học
  chỉ định, khác số của năm học khác (test riêng 2 năm học có dữ liệu
  khác nhau — vá đúng lỗi mục 16.3.1).
- Unit test: `get_academic_rank_distribution`/`get_attendance_trend`/
  `get_top_absent_students`/`get_classes_without_homeroom`/
  `get_sacrament_progress` — mỗi method 1 test verify dữ liệu mẫu, theo
  đúng pattern test RPC method hiện có (mục 13.7).
- Unit test: company isolation cho toàn bộ method mới (mỗi company chỉ
  thấy dữ liệu mình) — theo đúng `test_company_isolation` hiện có.
- Manual verify: dashboard hiển thị đủ các card mới, filter Khối/Năm học
  hoạt động đúng (đổi filter → số liệu đổi theo), responsive tại 3 mốc
  đã có ở mục 14.2 (đặc biệt line chart + bar cuộn ngang không tràn ở
  <1366px).
- Manual verify: card "Lớp chưa có giáo lý viên chủ nhiệm" ẩn đúng khi
  rỗng, hiện đúng khi có lớp thiếu.
- i18n verify qua DB, không chỉ tin `.po`/`-u` (đúng mục 7/15.5).
- Không regression toàn bộ test suite hiện có (`0 failed` ngoài test đã
  biết ngoài phạm vi ở mục 15.8).
- Cập nhật trạng thái mục 16 thành "Đã triển khai" sau khi verify xong,
  đối chiếu DoD G5 ở `PROJECT_OVERVIEW.md` mục 7.

### 16.13 Files dự kiến thay đổi (Phase 1)

| File | Thay đổi |
|---|---|
| `gsms_core/models/gsms_dashboard.py` | Sửa `get_summary_counts`/`get_class_attendance_ranking`; thêm các method mới theo mục 16.6 (Phase 1: `get_academic_rank_distribution`, `get_attendance_trend`, `get_top_absent_students`, `get_classes_without_homeroom`, `get_sacrament_progress`, `get_academic_years`, `get_levels`). |
| `gsms_core/static/src/components/admin_dashboard/admin_dashboard.js` | Thêm `state.filters`, load thêm data, hàm render line chart + doughnut học lực + doughnut bí tích + widget ranked-list, hàm mở pivot "Xuất báo cáo". |
| `gsms_core/static/src/components/admin_dashboard/admin_dashboard.xml` | Thêm filter bar (2 dropdown), 6 thẻ KPI, layout mới theo wireframe mục 16.5. |
| `gsms_core/static/src/components/admin_dashboard/admin_dashboard.scss` | Style filter bar, widget ranked-list (thanh ngang tỉ lệ), card cảnh báo đỏ, cuộn ngang cho bar nhiều lớp, responsive theo 3 breakpoint đã có (mục 14.2). |
| `gsms_core/tests/test_giai_doan_5_dashboard_admin.py` | Thêm test theo mục 16.12. |
| `gsms_core/i18n/vi.po`, `gsms_core/hooks.py` | Nhãn mới nếu có field/menu tĩnh mới (mục 16.11). |
| `docs/giai-doan-5-bao-cao-dashboard.md` | Cập nhật trạng thái mục 16 sau khi code + verify xong. |

### 16.14 Đã triển khai Phase 1 (2026-08-24)

#### 16.14.1 Xác nhận vòng 2 trước khi code

Đã hỏi lại 3 điểm mở mục 16.9 — người dùng chọn cả 3 theo đề xuất mặc
định: (1) đồng ý thêm field `submitted_date`/`approved_date` cho Phase 2
sau; (2) đổi tiêu chí "học sinh cần quan tâm" trên Admin khớp Portal;
(3) dùng mặc định Top 10/cuộn ngang khi >8 lớp.

#### 16.14.2 Đã code (đúng phạm vi Phase 1 mục 16.10)

- `gsms_core/models/gsms_dashboard.py`: thêm `_get_current_academic_year()`/
  `_resolve_academic_year()`/`_get_current_term()`; sửa
  `get_summary_counts(year_id=None)` (vá lỗi mục 16.3.1 — scope theo năm
  học); viết lại hoàn toàn `get_concern_students(year_id, level_id,
  limit=10)` theo tiêu chí đã chốt (điểm 2 mục 16.14.1); sửa
  `get_class_attendance_ranking()` thêm `level_id`; thêm mới
  `get_attendance_trend`, `get_academic_rank_distribution`,
  `get_classes_without_homeroom`, `get_sacrament_progress`,
  `get_academic_years`, `get_levels`.
- `gsms_core/static/src/components/admin_dashboard/{admin_dashboard.js,.xml,.scss}`:
  filter bar (Khối/Năm học + tháng), 6 thẻ KPI (thêm "Attendance This
  Month" kèm delta, "Weak Academic Rank"), line chart xu hướng chuyên
  cần, doughnut học lực, widget ranked-list "Students of Concern" (thanh
  ngang tỉ lệ, thay bảng trơn cũ), card cảnh báo "Classes Without
  Homeroom Teacher", widget "Sacrament Progress" (3 thanh ngang theo
  loại bí tích), nút "Export" mở pivot `gsms_core.action_gsms_attendance`
  có sẵn (mục 5.1).
- `gsms_core/tests/test_giai_doan_5_dashboard_admin.py`: viết lại hoàn
  toàn theo tiêu chí mới + thêm test cho mọi method mới (27 test, từ 18
  ban đầu).
- `gsms_core/i18n/vi.po` + `gsms_core/i18n/gsms_core.pot`: thêm nhãn mới
  cho JS/XML dashboard (đúng quy trình mục 7/15.5 — thêm cả `.pot` để
  tránh gotcha "PoFileReader bỏ qua msgid không có trong `.pot`").

#### 16.14.3 2 bug thật phát hiện trong lúc code (không chỉ vấn đề lý thuyết)

1. **`_get_current_term()` chọn nhầm học kỳ trống khi "hôm nay" nằm
   ngoài mọi học kỳ đã cấu hình ngày** — fallback cũ
   `order='date_start desc'` không loại kỳ chưa có ngày (`date_start`
   NULL); Postgres sắp NULL LÊN ĐẦU với `DESC`, nên kỳ "Học kỳ 2" chưa ai
   cấu hình ngày (tự sinh trống khi tạo năm học mới, xem
   `gsms_academic_year.py`) bị chọn nhầm thay cho kỳ thật gần nhất đã có
   ngày — ảnh hưởng `get_concern_students()` và mọi tính năng sau này
   dùng `_get_current_term()`. **Đã vá**: thêm domain loại
   `date_start = False` khỏi fallback.
2. **`gsms.student.create()` tự động tạo sẵn 3 bản ghi bí tích
   (baptism/communion/confirmation, `state='unknown'`) cho mọi học sinh
   mới** (`gsms_student.py`, hành vi có từ trước, không phải lỗi mới) —
   phát hiện lúc viết test `get_sacrament_progress`: tạo thêm bản ghi
   'communion' cho học sinh mới sẽ vi phạm unique constraint
   `(student_id, sacrament_type)`. Không phải bug cần sửa (hành vi đúng
   thiết kế), nhưng **cần biết khi dùng model này**: muốn set trạng thái
   bí tích cho học sinh, phải `write()` lên bản ghi có sẵn qua
   `student.sacrament_ids.filtered(...)`, không `create()` mới.

#### 16.14.4 Verify

- `docker compose ... -u gsms_core,gsms_portal --test-enable
  --stop-after-init`: **`1 failed, 0 error(s) of 212 tests`** — đúng 1
  test ngoài phạm vi đã biết trước (`test_vietnamese_translations_applied`,
  mục 15.0), không regression nào khác. (Tăng từ 203 → 212 tests khớp
  đúng số test mới/sửa thêm ở mục 16.14.2.)
- Đã xoá toàn bộ `__pycache__` cũ trong `gsms_core`/`gsms_portal` trước
  khi verify (phát hiện phụ: bind-mount Docker Desktop trên Windows có
  thể giữ bytecode cache cũ trên đúng thư mục host, khiến lần chạy test
  đầu không phản ánh code mới — xoá `__pycache__` nếu gặp lại tình huống
  "sửa code rồi mà test vẫn chạy như cũ" dù đã `-u`).
- Container chạy thật (`docker compose up -d gsms-odoo`), `curl` xác
  nhận `/web/login` trả `HTTP 200`; syntax JS (`node --check`) và XML
  (parse qua `python3` trong container) đều hợp lệ; SCSS đối chiếu số
  dấu `{`/`}` khớp nhau.
- **Chưa verify bằng mắt trong browser thật** (không có công cụ browser
  automation trong phiên làm việc này) — theo đúng `CLAUDE.md` mục
  "UI/frontend phải test trong browser trước khi báo hoàn thành", cần
  người dùng (hoặc phiên có browser tool) tự mở
  `http://localhost:8021/web` → Dashboard để xác nhận layout/tương tác
  (filter Khối/Năm học, line chart, ranked-list, cảnh báo lớp thiếu giáo
  lý viên, tiến độ Bí tích) hiển thị đúng trước khi coi Phase 1 là
  "Đã triển khai" hoàn tất theo đúng mục 6 `CLAUDE.md`.

#### 16.14.5 Còn lại

- **Phase 2** (mục 16.10) — đã code, xem mục 16.15.
- **Backlog** (mục 16.10) — giữ nguyên, chưa đổi.

### 16.15 Đã code Phase 2 (2026-08-28)

Toàn bộ 7 mục Phase 2 (mục 16.10) đã code, không còn điểm mở nào chặn vì
cả 3 quyết định mục 16.9 đã được xác nhận trước đó (mục 16.14.1).

#### 16.15.1 Backend (`gsms_core/models/gsms_dashboard.py`)

- `get_conduct_distribution(year_id, level_id)` — **sửa**: bản Phase 1
  không lọc theo năm học/khối (khác mọi method khác đã có filter), nay
  thêm domain `academic_year_id`/`class_id.level_id` giống các method
  còn lại (mục 16.10 điểm 1).
- `get_enrollment_yoy(year_id)` — **mới**: so sánh số học sinh (qua
  enrollment active) năm hiện tại vs năm học liền trước (theo
  `date_start`); trả `previous: None` nếu chưa đủ 2 năm dữ liệu (ẩn ở
  frontend theo đúng quyết định đã chốt mục 2, giai-doan gốc).
- `get_conclusion_distribution(year_id)` — **mới**: `read_group`
  `gsms.report.card` theo `conclusion`.
- `get_subject_average(year_id, term_id)` — **mới**: `read_group`
  `gsms.grade` theo `subject_id`, `avg(score)`; mặc định `term_id` dùng
  `_get_current_term()` sẵn có nếu không truyền.
- `get_pending_report_cards_aging(year_id)` — **mới**: cần 2 field mới
  trên `gsms.report.card` (xem 16.15.2) — bucket `<3/3-7/>7 ngày` theo
  `submitted_date`; `avg_approval_hours` = trung bình
  `approved_date - submitted_date` của học bạ đã duyệt.
- `get_teachers_without_class()` — **mới**: lọc bằng Python qua
  `class_teacher_ids` (không `search()` trực tiếp trên `class_count` vì
  field này compute suông, không store được — phát hiện lúc code, đã
  sửa ngay, xem 16.15.3).
- `get_grade_entry_rate(year_id, term_id)` — **mới**: môn kỳ vọng =
  `gsms.subject` cùng `level_id` với lớp; môn đã nhập = `subject_id` có
  ít nhất 1 `gsms.grade` của lớp đó trong kỳ; trả `{done, total, pct}`
  (`pct=None` nếu không xác định được kỳ hiện tại, cùng tinh thần
  `get_concern_students()`).

#### 16.15.2 Model — 2 field mới trên `gsms.report.card`

- `submitted_date`/`approved_date` (Datetime, readonly) — set trong
  `action_submit()`/`action_approve()` (đổi từ gán thuộc tính đơn sang
  `write({...})` để set đồng thời `state` + field mới trong cùng 1 lệnh
  ghi). Thêm vào form view (`invisible` khi rỗng). Nhãn field
  ("Ngày nộp"/"Ngày duyệt") thêm vào `FIELD_DESCRIPTION_FIXES` ở
  `hooks.py` — đã áp dụng thủ công qua `odoo shell`
  (`post_init_fix_translations(env)`) cho DB dev vì `post_init_hook` chỉ
  chạy lúc cài mới, không chạy lại khi `-u` (đúng cảnh báo có sẵn trong
  docstring `hooks.py`).

#### 16.15.3 Frontend (`admin_dashboard.{js,xml,scss}`)

- Thẻ KPI "Students" thêm dòng phụ YoY delta (tái dùng
  `.o_gsms_stat_delta` đã có từ Phase 1).
- 2 hàng card mới ngoài lưới 2x2 (class `.o_gsms_row_2col` mới, khác
  `.o_gsms_grid` — đây là 1 hàng đơn không co giãn theo viewport, mỗi
  card giữ nguyên `.o_gsms_chart_card_wide` height:280px):
  - "Conclusion Distribution" (doughnut) + "Average Score by Subject"
    (bar ngang, tái dùng pattern `.o_gsms_ranking_wrap` cuộn dọc).
  - "Report Cards Aging" (3 bucket dạng hàng, widget mới không phải
    Chart.js) + "Grade Entry Rate" (số lớn + nhãn phụ).
- Card cảnh báo mới "Teachers Without Class Assignment" (mẫu giống hệt
  "Classes Without Homeroom Teacher" đã có), ẩn khi rỗng.
- i18n: 13 nhãn JS/XML mới + 2 field label mới, verify qua
  `/web/webclient/translations` và bảng `ir_model_fields` (đúng quy
  trình mục 7/15.5, không chỉ tin `.po`).

#### 16.15.4 Bug phát hiện lúc code (đã vá ngay)

- `get_teachers_without_class()` bản nháp đầu dùng
  `search([('class_count', '=', 0)])` — lỗi `ValueError: Cannot convert
  gsms.teacher.class_count to SQL because it is not stored` vì field này
  compute suông. Đã sửa sang lọc Python qua `class_teacher_ids` (cùng
  cách `get_classes_without_homeroom()` đã làm cho field tương tự).

#### 16.15.5 Kiểm thử

- Thêm 9 test mới vào `test_giai_doan_5_dashboard_admin.py` (1 cho
  level-filter của `get_conduct_distribution`, 2 cho `get_enrollment_yoy`,
  1 cho `get_conclusion_distribution`, 1 cho `get_subject_average`, 2 cho
  `get_pending_report_cards_aging`, 1 cho `get_teachers_without_class`, 1
  cho `get_grade_entry_rate`).
- `-u gsms_core,gsms_portal --test-enable --stop-after-init`: **0
  failed, 0 error(s) of 222 tests** (chạy lại 2 lần liên tiếp để xác
  nhận ổn định — lần đầu ngay sau khi thêm test có 1 lần báo "1 failed,
  11 error(s)" nhưng toàn bộ đều là lỗi duplicate-key ở các model không
  liên quan đến thay đổi lần này, do trạng thái DB dev bị nhiễu từ 1 lần
  chạy test trước đó bị ngắt giữa chừng — chạy lại sạch, không liên quan
  code Phase 2).
- Đã verify JS (`node --check`)/XML (parse Python)/SCSS (đếm `{`/`}`)
  hợp lệ trước khi `-u`.
- **Chưa verify bằng mắt trong browser thật** (không có công cụ browser
  automation trong phiên làm việc này) — cần người dùng tự mở
  `http://localhost:8019/odoo` → Dashboard, xác nhận layout 2 hàng card
  mới + card cảnh báo giáo lý viên + delta YoY hiển thị đúng, không tràn
  ở màn hình hẹp, trước khi coi mục 16 (Phase 2) là "Đã triển khai" hoàn
  tất theo đúng mục 6 `CLAUDE.md`.
- Còn lại: **Backlog** (mục 16.10) — giữ nguyên, chưa đổi.
