# Giai đoạn 9' — Bổ sung Kanban/Calendar cho Admin

> **Trạng thái:** Đã xác nhận (2026-08-16) — sẵn sàng triển khai, kế
> hoạch chi tiết ở mục 6. **Chưa code.**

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
