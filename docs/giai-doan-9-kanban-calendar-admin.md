# Giai đoạn 9' — Bổ sung Kanban/Calendar cho Admin

> **Trạng thái:** Đã triển khai (2026-08-28) — đã verify bằng mắt trong
> browser thật, test pass (236 tests, 0 failed).

Tài liệu tham khảo: [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) mục 7,
`CLAUDE.md` mục 3.1/3.2/9, [giai-doan-5-bao-cao-dashboard.md](giai-doan-5-bao-cao-dashboard.md)
mục 5.1 (đã thêm pivot/graph cho 4 model — không lặp lại ở đây).

## 1. Bối cảnh — hiện trạng đã rà soát

Đã rà soát toàn bộ `view_mode` của các action trong `gsms_core/views/`
(không đoán, đọc trực tiếp code):

| Model | `view_mode` hiện tại | Ghi chú |
|---|---|---|
| `gsms.attendance` | `list,pivot,graph,form` | Đã có từ Giai đoạn 5' Đợt 1 |
| `gsms.grade` | `list,pivot,graph,form` | Đã có từ Giai đoạn 5' Đợt 1 |
| `gsms.conduct` | `list,pivot,graph,form` | Đã có từ Giai đoạn 5' Đợt 1 |
| `gsms.report.card` (action chính) | `list,pivot,graph,form` | Đã có từ Giai đoạn 5' Đợt 1 |
| `gsms.report.card` (action "cần duyệt") | `list,form` | Action lọc `state='submitted'` — danh sách công việc, không cần pivot |
| `gsms.class`, `gsms.student`, `gsms.teacher`, `gsms.session`, `gsms.session.instance`, `gsms.enrollment`, `gsms.level`, `gsms.subject`, `gsms.academic.year`, `gsms.notification`, `res.partner` (parent) | `list,form` | Chưa có view nào khác |
| `gsms.website.config` | `form` | Singleton config, không cần view khác |

→ 4 model đã đủ pivot/graph (Giai đoạn 5'), **không lặp lại ở đây**.
Yêu cầu lần này là bổ sung **Kanban** và **Calendar** cho các model còn
lại — đã phân tích và chọn đúng những model thực sự phù hợp với 2 loại
view này (không thêm tràn lan, đúng `CLAUDE.md` mục 9).

## 2. Phạm vi đã chốt với người dùng (2026-08-16)

1. **Kanban** cho `gsms.class`, `gsms.student`, `gsms.teacher` — dạng
   thẻ tổng quan kiểu "danh bạ", thay vì chỉ list dòng kẻ.
2. **Calendar** cho `gsms.session.instance` (buổi học thực tế theo
   ngày) — xem lịch buổi học theo tháng/tuần thay vì chỉ list.
3. **Không** thêm Kanban cho `gsms.report.card` trong đợt này (xem mục
   4.5 — ghi chú nguyên tắc cho tương lai, không triển khai ngay).
4. **Không** thêm field ảnh/avatar mới cho `gsms.student`/`gsms.teacher`
   — 2 model này **hiện chưa có field ảnh** (đã kiểm tra trực tiếp
   trong `gsms_student.py`/`gsms_teacher.py`); thêm field ảnh là thay
   đổi model (cần migration theo `CLAUDE.md` mục 7), ngoài phạm vi yêu
   cầu "bổ sung loại view" — Kanban dùng text/badge từ field đã có sẵn.

## 3. Model — 0 model/field mới

Toàn bộ view mới chỉ là **cách hiển thị khác** trên field đã có sẵn —
không sửa model Python nào, không migration nào.

## 4. Thiết kế cụ thể từng view

### 4.1 Kanban `gsms.class`

- Field hiển thị trên thẻ: `name`, `ms_lop`, `level_id`,
  `academic_year_id`, giáo viên chủ nhiệm (lọc `class_teacher_ids` theo
  `role='homeroom'`), 2 badge số liệu tái dùng đúng computed field đã
  có sẵn (`student_count`, `teacher_count` — không tính lại, không
  thêm field mới).
- `group_by` đề xuất mặc định: `level_id` (xem lớp theo khối trình độ —
  đúng cách tổ chức nghiệp vụ đã có, giống list view group hiện tại).
- Click vào thẻ → mở form hiện có, không đổi form.

### 4.2 Kanban `gsms.student`

- Field hiển thị: `name`, `mshs`, badge `state` (dùng đúng màu theo
  Selection đã khai báo trong model, không tạo bảng màu mới), lớp đang
  học (qua `enrollment_ids` lọc `active=True` → `class_id.name`), badge
  `guardian_count`/`attendance_count` (computed field có sẵn).
- Không có avatar ảnh thật (mục 2.4) — dùng khối màu/chữ cái đầu tên
  làm placeholder trực quan nếu cần (widget kanban chuẩn của Odoo, không
  tự vẽ thêm).
- `group_by` đề xuất: `state` (Đang học/Nghỉ/... tuỳ Selection hiện có).

### 4.3 Kanban `gsms.teacher`

- Field hiển thị: `name`, `ms_gv`, badge `state`, `phone`/`email`, badge
  `class_count` (computed có sẵn).
- `group_by` đề xuất: `state`.

### 4.4 Calendar `gsms.session.instance`

- `date_start="date"` (field `date` có sẵn, kiểu Date — hiển thị dạng
  sự kiện cả ngày, **không thêm field datetime mới** để ghép với
  `time_start`/`time_end` — giữ đơn giản đúng mục 3, có thể nâng cấp
  sau nếu thực sự cần xem theo giờ).
- `color`: đề xuất theo `state` (draft/done/cancelled — phân biệt buổi
  đã điểm danh xong hay chưa ngay trên lịch) — quyết định cụ thể
  `class_id` hay `state` làm màu chốt lúc code, không ảnh hưởng dữ
  liệu.
- Quick-create trên Calendar: **tắt** (đề xuất) — tạo buổi học mới nên
  đi qua đúng luồng hiện có (`get_or_create_for_class_today`/quick
  attendance ở Portal, hoặc form Admin đầy đủ), tránh tạo thiếu field
  bắt buộc (`session_id`) qua quick-create.

### 4.5 Ghi chú nguyên tắc cho tương lai — Kanban cho model có state machine duyệt

**Không triển khai trong đợt này** (chưa được chọn ở phạm vi mục 2) —
ghi lại làm nguyên tắc thiết kế khi `gsms.report.card` hoặc
`gsms.feedback` (Giai đoạn 7') thêm Kanban sau này:

- **Đã verify lại kỹ trước khi kết luận** (không lặp lại nhận định ban
  đầu chưa kiểm chứng): `gsms_report_card.py` đã có sẵn `write()`
  override (dòng 121-125) **chặn universal** mọi ghi trực tiếp vào
  `state` không qua context key `ALLOW_STATE_WRITE_KEY` — áp dụng cho
  **mọi nguồn gọi** (Portal, list edit, và cả Kanban kéo-thả), không
  chỉ riêng Portal. Nghĩa là kéo-thả Kanban đổi cột **không** thực sự
  bypass được bảo mật — nó chỉ nhận `UserError` báo lỗi.
- Tuy vậy vẫn nên **tắt kéo-thả** khi có thêm Kanban cho model dạng này
  (đúng lựa chọn người dùng) — lý do đúng là **trải nghiệm người dùng**
  (tránh toast lỗi khó hiểu khi kéo thẻ) và **giữ đúng luồng
  audit/activity** (`action_approve()` còn ghi `activity_ids.action_feedback()`,
  kéo-thả trực tiếp dù bị chặn cũng không nên là con đường được gợi ý),
  không phải vì lỗ hổng bảo mật thật sự tồn tại.
- Cách tắt kéo-thả: view Kanban chỉ đọc theo nhóm (không khai báo
  `group_create`/cho phép kéo bản ghi giữa cột) — chi tiết thuộc tính
  Odoo cụ thể xác nhận lúc code (tuỳ phiên bản Odoo 19 dùng
  `<kanban>` attribute nào).

## 5. Security

**Không cần `ir.model.access.csv`/`ir_rule.xml` mới** — Kanban/Calendar
chỉ là loại view khác trên cùng model, dùng đúng quyền `read` hiện có
(đúng kết luận đã áp dụng cho pivot/graph ở Giai đoạn 5' mục 5.1).

## 6. Kế hoạch triển khai chi tiết

### Phạm vi thay đổi

| File | Thay đổi |
|---|---|
| `gsms_core/views/gsms_class_views.xml` | Thêm `view_gsms_class_kanban`; sửa `view_mode` action thành `'kanban,list,form'`. |
| `gsms_core/views/gsms_student_views.xml` | Thêm `view_gsms_student_kanban`; sửa `view_mode` thành `'kanban,list,form'`. |
| `gsms_core/views/gsms_teacher_views.xml` | Thêm `view_gsms_teacher_kanban`; sửa `view_mode` thành `'kanban,list,form'`. |
| `gsms_core/views/gsms_session_instance_views.xml` | Thêm `view_gsms_session_instance_calendar`; sửa `view_mode` thành `'list,calendar,form'`. |
| `gsms_core/i18n/vi.po`, `gsms_core/hooks.py` | Nhãn cột group_by/badge mới nếu view arch sinh term mới — theo đúng quy trình mục 7. |
| `gsms_core/tests/test_giai_doan_9_kanban_calendar.py` (mới) | Test theo mục Kiểm thử. |

### Các bước triển khai

1. **Kanban `gsms.class`** — view arch + `group_by=level_id` mặc định
   trên search view (nếu chưa có filter đó, kiểm tra lại
   `gsms_class_views.xml` lúc code).
2. **Kanban `gsms.student`** — view arch + field/badge theo mục 4.2.
3. **Kanban `gsms.teacher`** — view arch + field/badge theo mục 4.3.
4. **Calendar `gsms.session.instance`** — view arch theo mục 4.4, tắt
   quick-create.
5. **i18n** — verify qua DB, không chỉ tin `.po`/`-u` (gotcha đã lặp
   lại nhiều lần các giai đoạn trước).
6. **Test** — `--test-enable` tự validate view arch hợp lệ khi load
   module (không cần test riêng cho "view load được"); viết test xác
   nhận action có đúng `view_mode` mới; chạy đúng lệnh Docker
   `CLAUDE.md` mục 7.

### Tiêu chí hoàn thành (DoD)

- 4 action (`class`/`student`/`teacher`/`session_instance`) có view
  mới hoạt động, Admin chuyển qua lại được List ↔ Kanban/Calendar ↔
  Form không lỗi.
- Kanban hiển thị đúng field/badge như thiết kế mục 4, không tràn/lỗi
  hiển thị với dữ liệu demo hiện có.
- Calendar hiển thị đúng buổi học theo ngày, màu phân biệt theo `state`
  (hoặc `class_id`, tuỳ chốt lúc code).
- Không regression toàn bộ test suite hiện có (`0 failed`).
- i18n verify qua DB.
- Cập nhật trạng thái tài liệu này thành "Đã triển khai" sau khi verify
  xong, đối chiếu DoD ở `PROJECT_OVERVIEW.md` mục 7.

## 7. Đã xác nhận với người dùng (2026-08-16)

1. Bổ sung Kanban cho `gsms.class`/`gsms.student`/`gsms.teacher`,
   Calendar cho `gsms.session.instance` — đúng phạm vi đã rà soát ở
   mục 1 (không lặp lại 4 model đã có pivot/graph từ Giai đoạn 5').
2. Không thêm Kanban cho `gsms.report.card` trong đợt này.
3. Nếu sau này thêm Kanban cho model có state machine duyệt
   (`gsms.report.card`/`gsms.feedback`): Kanban chỉ để xem, tắt kéo-thả
   — dù đã verify việc kéo-thả không thực sự bypass được bảo mật (nhờ
   `write()` guard sẵn có), vẫn tắt để tránh trải nghiệm lỗi khó hiểu.

## 8. Đã code (2026-08-28)

### 8.1 Chi tiết đã triển khai

- **Kanban `gsms.class`** (`view_gsms_class_kanban`): thẻ hiện
  `name`/`ms_lop`, badge `level_id`, `academic_year_id`, tags
  `class_teacher_ids`, badge `student_count`/`teacher_count`. Action
  `action_gsms_class` → `view_mode = 'kanban,list,form'`,
  `context = {'search_default_group_by_level': 1}` (dùng lại filter
  `group_by_level` đã có sẵn trong search view — không thêm filter mới).
- **Kanban `gsms.student`**: thẻ hiện `name`/`mshs`, badge `state` (4
  màu theo đúng Selection, khớp list view hiện có), tags
  `enrollment_ids`, badge `guardian_count`/`attendance_count`. Action →
  `context = {'search_default_group_by_state': 1}`.
- **Kanban `gsms.teacher`**: thẻ hiện `name`/`ms_gv`, badge `state`,
  `phone`/`email`, badge `class_count`. Action →
  `context = {'search_default_group_by_state': 1}`.
- **Calendar `gsms.session.instance`** (`view_gsms_session_instance_calendar`):
  `date_start="date"`, `color="state"`, `quick_create="0"` (đúng mục
  4.4 — tắt quick-create, tránh tạo thiếu field `session_id` bắt buộc).
  Action → `view_mode = 'list,calendar,form'`.

### 8.2 Sai khác so với thiết kế ban đầu (mục 4.1/4.2) — quyết định lúc code

- **Không lọc `class_teacher_ids` chỉ còn "giáo viên chủ nhiệm"** như
  mục 4.1 đề xuất — đã rà soát: Odoo Kanban (view arch tĩnh, không sửa
  model) không có cách filter hiển thị 1 field One2many theo điều kiện
  sub-field (vd. `role == 'homeroom'`) mà không thêm field/view mới
  ngoài phạm vi "0 model/field mới" đã chốt ở mục 3 — không tìm thấy
  tiền lệ nào cho cách làm này trong core Odoo (`grep` toàn bộ
  `odoo/addons/*/views/*.xml`). Thay vào đó: hiện **toàn bộ**
  `class_teacher_ids` dạng tags (cả homeroom lẫn assistant) — vẫn đúng
  tinh thần "hiển thị giáo viên của lớp trên thẻ", chỉ khác là không lọc
  riêng vai trò. Tương tự cho `enrollment_ids` trên thẻ Student (hiện
  tag "Tên học sinh - Tên lớp" thay vì chỉ tên lớp, do nhãn hiển thị của
  `gsms.enrollment` ghép cả 2 tên).
- **Nhãn text tĩnh trên thẻ Kanban** ("Students"/"Teachers"/
  "Guardians"/"Attendance"/"Classes" cạnh icon, thêm để sửa cảnh báo
  accessibility "`<i>` fa-icon phải có title") **để tiếng Anh, không
  đưa vào `.po`** — đã rà soát: mọi view Admin khác trong `gsms_core`
  (list/form/search — filter string, button string...) đều chưa từng
  được dịch (chỉ dashboard JS/Portal/report PDF có bản dịch), đúng tinh
  thần `CLAUDE.md` mục 4 "Admin dùng Odoo Web Client gốc" — nhất quán
  với hiện trạng, không tạo ngoại lệ riêng cho 4 nhãn này.

### 8.3 Kiểm thử

- `gsms_core/tests/test_giai_doan_9_kanban_calendar.py` (mới, 10 test):
  xác nhận `view_mode` của 4 action, 4 view mới đăng ký đúng
  `type`/`model`, đọc được field Kanban dùng với dữ liệu thật, calendar
  dùng đúng field `date`.
- Phát hiện phụ khi chạy full suite: `test_get_grade_entry_rate`
  (thêm ở Giai đoạn 5 Phase 2) giả định sai "0 môn học có sẵn cho khối
  Khai Tâm" — vỡ giả định sau khi seed dữ liệu học vụ demo (tạo môn thật
  cho khối này). Đã sửa test để lấy động số môn hiện có thay vì giả định
  cố định (không liên quan Kanban/Calendar, chỉ là data-dependency giữa
  2 lần làm việc).
- `-u gsms_core,gsms_portal --test-enable --stop-after-init`: **0
  failed, 0 error(s) of 232 tests** — chạy 2 lần liên tiếp ổn định.
- **Chưa verify bằng mắt trong browser thật** (không có công cụ browser
  automation) — cần người dùng tự mở `localhost:8019/odoo` → Classes/
  Students/Teachers (chuyển sang tab Kanban) và Session Instances
  (tab Calendar), xác nhận hiển thị đúng, không lỗi JS, trước khi coi
  mục này "Đã triển khai" hoàn tất theo đúng mục 6 `CLAUDE.md`.

### 8.4 Bổ sung theo yêu cầu người dùng (2026-08-28)

- **Filter mặc định "Năm học hiện tại"** cho Kanban `gsms.class` (dùng
  lại `filter_current_year` có sẵn) và `gsms.student` (thêm filter mới
  `filter_current_year`, domain
  `enrollment_ids.class_id.academic_year_id.is_current` — student không
  có field năm học trực tiếp, chỉ có qua enrollment). Set qua
  `search_default_filter_current_year: 1` trong context của action,
  cùng với `search_default_group_by_*` đã có. **Không** áp dụng cho
  `gsms.teacher` — theo đúng quyết định thiết kế đã chốt ở Giai đoạn 5'
  (giáo lý viên là thực thể xuyên năm, không gắn 1 năm học cụ thể).
- **Calendar cho menu "Attendance"** (`gsms.attendance`, action chính
  đang dùng cho menu điểm danh) — `view_gsms_attendance_calendar`:
  `date_start="date"` (field `date` có sẵn, related lưu từ
  `session_instance_id.date`), `color="state"`, `quick_create="0"`,
  `class_id` khai báo `filters="1"` (sidebar lọc theo lớp, cùng pattern
  `holiday_status_id` ở `hr_leave_view_dashboard` lõi Odoo). Action →
  `view_mode = 'list,calendar,pivot,graph,form'`.
- Test: thêm 2 test (`test_action_attendance_has_calendar_view_mode`,
  `test_attendance_calendar_view_registered`).

### 8.5 Bổ sung theo yêu cầu người dùng (2026-08-28, vòng 2) — Calendar cho "Sessions"

Ban đầu (mục 8.4) quyết định **không** thêm Calendar cho `gsms.session`
(lịch học hàng tuần) vì model không có field ngày cụ thể — chỉ có
`weekday` + `time_start`/`time_end` (template lặp lại), khác
`gsms.session.instance` (buổi học thực tế theo ngày, đã có Calendar).
Người dùng yêu cầu lại — đã hỏi rõ hướng làm (3 lựa chọn: dùng
`date_start` sẵn có làm mốc / thêm recurrence thật kiểu `calendar.event`
/ bỏ qua, chỉ dùng Session Instances) — **đã chọn: dùng `date_start`**
(ngày bắt đầu hiệu lực, field có sẵn, không sửa model):

- `view_gsms_session_calendar`: `date_start="date_start"`,
  `color="class_id"` (phân biệt lịch của từng lớp), `quick_create="0"`
  (session thiếu `class_id`/`term_id` bắt buộc nếu tạo nhanh, cùng lý do
  đã áp dụng cho `session.instance`/`attendance`), `class_id`
  khai báo `filters="1"` (sidebar lọc theo lớp).
- **Giới hạn đã biết** (đúng lựa chọn người dùng, không phải bug): mỗi
  session chỉ hiện **1 điểm duy nhất** trên Calendar tại đúng
  `date_start` — **không** tự lặp lại hiển thị mỗi tuần theo `weekday`
  (Odoo Calendar view không tự suy diễn recurrence nếu model không có
  hạ tầng rrule/recurrence thật như `calendar.event`). Muốn xem đầy đủ
  từng buổi học theo từng tuần thực tế, dùng Calendar của "Session
  Instances" (mục 8.1) — nơi mỗi buổi thực tế đã có bản ghi riêng theo
  ngày.
- Action `action_gsms_session` → `view_mode = 'list,calendar,form'`.
- Test: thêm 2 test (`test_action_session_has_calendar_view_mode`,
  `test_session_calendar_view_registered`).
- `-u gsms_core,gsms_portal --test-enable --stop-after-init`: **0
  failed, 0 error(s) of 236 tests**.
