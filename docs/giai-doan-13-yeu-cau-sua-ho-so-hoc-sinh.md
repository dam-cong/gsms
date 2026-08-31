# Giai đoạn 13 — Yêu cầu sửa hồ sơ học sinh (Phụ huynh đề xuất, GLV/Trưởng xứ đoàn duyệt)

> **Trạng thái:** Đã triển khai (2026-08-31). Tính năng đã được code
> phần lớn trước khi tài liệu này được tạo (không qua đúng quy trình
> "plan trước" ở `CLAUDE.md` mục 6) — tài liệu này ghi lại thiết kế thực
> tế đã có trong working tree, checklist hoàn thiện phần còn thiếu, và
> kết quả verify ở mục 4/4.1/5 dưới.

## 1. Bối cảnh

Portal Học sinh/Phụ huynh (Giai đoạn 10) chỉ cho Phụ huynh xem hồ sơ con
đọc-only (`/student/profile`). Trong lúc phát triển tiếp, đã phát sinh
nhu cầu: Phụ huynh cần **đề xuất sửa** một số thông tin hồ sơ con (ngày
sinh, giới tính, địa chỉ, ghi chú sức khoẻ, nguồn gốc giáo xứ, bí
tích...) — nhưng không được ghi thẳng vào `gsms.student` (dữ liệu nhạy
cảm, cần kiểm soát) mà phải qua **luồng duyệt**: Giáo lý viên chủ nhiệm
lớp của học sinh đó, hoặc Trưởng xứ đoàn (toàn trường), duyệt/từ chối.

Phát hiện khi audit lại (2026-08-31): code đã tồn tại đầy đủ ở working
tree (model, security, route Portal 2 chiều — phụ huynh nộp + GLV/Trưởng
xứ đoàn duyệt) nhưng **thiếu**: file kế hoạch, test, view/menu Admin
backend, một số bản dịch `i18n`, và vài chỗ chưa chuẩn (xử lý lỗi, 1 kwarg
sai). Tài liệu này + phần code bổ sung sau đây là để hoàn thiện đúng
tiêu chuẩn `CLAUDE.md` mục 6/7.

## 2. Model & Security (đã có, giữ nguyên thiết kế)

- **Model mới** `gsms.student.edit.request`
  (`gsms_core/models/gsms_student_edit_request.py`), kế thừa
  `mail.thread`/`mail.activity.mixin`.
  - `student_id` (m2o `gsms.student`, required), `company_id` (related,
    store), `state` (`submitted`/`approved`/`rejected`),
    `requested_by_id` (m2o `res.partner`), `requested_changes`
    (`fields.Json`, dict `{field: new_value}` + khoá đặc biệt
    `sacraments`), `note`, `approver_id`, `approval_date`,
    `rejected_date`, `feedback`.
  - **Whitelist bắt buộc** `PARENT_EDITABLE_FIELDS` — chỉ các field mô
    tả (không đụng `mshs`/`state`/`active`/`guardian_ids`).
  - `create()`: chỉ tạo được cho con của chính phụ huynh (kiểm tra qua
    `gsms.student.search([])` đã bị `ir.rule` lọc theo guardian),
    validate `requested_changes` theo whitelist + kiểu dữ liệu.
  - `write()`: khoá không cho sửa lại sau khi tạo (trừ qua
    `action_approve`/`action_reject` với context guard
    `ALLOW_STATE_WRITE_KEY`, đúng pattern `gsms.report.card`).
  - `action_approve()`: chỉ Giáo lý viên đúng lớp (theo `ir.rule` scope
    lại tại thời điểm duyệt) hoặc Trưởng xứ đoàn; áp `requested_changes`
    lên `gsms.student` bằng `sudo()` (chủ ý vượt
    `TEACHER_EDITABLE_FIELDS` vì đây là luồng duyệt có audit riêng);
    gửi `gsms.notification` cho phụ huynh; đánh dấu activity done.
  - `action_reject(feedback)`: bắt buộc có lý do, tương tự.
  - `_get_approvers()`/`_schedule_approval_activities()`: tạo
    `mail.activity` (`mail_activity_data_todo`) cho GLV chủ nhiệm +
    Trưởng xứ đoàn khi có yêu cầu mới.
- **`ir.model.access.csv`** (`gsms_core/security/`): Super Admin (full),
  Trưởng xứ đoàn + Giáo lý viên (đọc + duyệt, không tạo/xoá), Phụ huynh
  (đọc + tạo, không sửa/xoá trực tiếp — sửa chỉ qua action).
  **Bổ sung ở giai đoạn hoàn thiện này**: School Admin + Cha xứ được cấp
  quyền **đọc-only** (giống pattern `gsms.report.card`/`gsms.feedback` —
  đã hỏi và được người dùng xác nhận 2026-08-31) để xem qua Admin
  backend, không có quyền duyệt (việc duyệt vẫn khoá cứng trong
  `_check_is_approver()`, không phụ thuộc ACL).
- **`ir_rule.xml`**: scope theo company (Trưởng xứ đoàn/Super Admin),
  theo lớp chủ nhiệm (Teacher, qua
  `student_id.enrollment_ids.class_id.class_teacher_ids.teacher_id.user_id`),
  theo `guardian_ids` (Parent).

## 3. Route Portal (đã có, giữ nguyên thiết kế)

- **Phụ huynh nộp yêu cầu** (`gsms_portal/controllers/gsms_student_portal.py`):
  - `GET /student/profile/edit` — render form nhồi sẵn giá trị hiện tại
    của học sinh đang chọn (child switcher dùng chung `_get_current_student`).
  - `POST /student/profile/edit` — build `requested_changes` = diff giữa
    input mới và giá trị hiện tại (bỏ qua field không đổi/rỗng), tạo
    `gsms.student.edit.request`; lỗi validate từ model hiển thị lại form.
  - Chỉ `group_parent` (Học sinh chỉ xem, không được đề xuất sửa hồ sơ
    của chính mình).
- **GLV/Trưởng xứ đoàn duyệt** (`gsms_portal/controllers/gsms_website.py`):
  - `GET /gsms/student-edit-requests` — danh sách chờ duyệt + 50 bản đã
    xử lý gần nhất.
  - `POST /gsms/student-edit-requests/<id>/approve`.
  - `POST /gsms/student-edit-requests/<id>/reject` (yêu cầu `feedback`).
  - Badge số lượng chờ duyệt trên trang chủ `/gsms` (`gsms_home`).
- Template: `gsms_portal.student_profile_edit`
  (`gsms_student_portal_templates.xml`), `gsms_portal.gsms_student_edit_requests`
  (`gsms_website_templates.xml`).

## 4. Việc hoàn thiện (checklist giai đoạn này)

1. [x] Viết tài liệu này (thay cho việc thiếu plan trước khi code).
2. [x] Sửa lỗi nhỏ trong model: kwarg sai `Tracking=False` (phải là
   `tracking`, viết thường) trên field `approver_id` — đã bỏ hẳn vì giá
   trị mặc định của `tracking` vốn đã là `False`.
3. [x] Bổ sung xử lý lỗi thân thiện cho 2 route approve/reject
   (`gsms_website.py`): bắt `UserError`/`AccessError` từ
   `action_approve()`/`action_reject()`, redirect kèm `error=<message
   thật>` (url-encoded) thay vì để lộ trang lỗi 500 mặc định của Odoo;
   template `gsms_student_edit_requests` đổi từ hiện chuỗi tĩnh sang
   `t-esc="error"`. Nhân tiện dọn bỏ nhánh `tag=done` chết (không có UI
   nào tạo query param này) trong `student_edit_requests()`.
4. [x] Bổ sung quyền đọc-only cho School Admin + Cha xứ trong
   `ir.model.access.csv` + `ir_rule.xml` (gộp chung rule "management"
   theo company với Trưởng xứ đoàn, đúng pattern `gsms.report.card`) —
   theo xác nhận của người dùng ở mục 2.
5. [x] Thêm **view Admin backend** (list/form/search) + `ir.actions.act_window`
   + menu cho `gsms.student.edit.request`
   (`gsms_core/views/gsms_student_edit_request_views.xml`, đăng ký vào
   `__manifest__.py` + `gsms_menu_views.xml`, menu "Student Edit
   Requests" sequence 45) — không có nút Approve/Reject trên form backend
   (giữ đúng luồng duyệt chính thức qua Portal, tránh cần wizard riêng
   cho `feedback` bắt buộc khi reject).
6. [x] Bổ sung `i18n` đầy đủ, theo đúng quy trình an toàn đã biết
   (regenerate `.pot` bằng `odoo i18n export -l pot`, thêm `msgid`/
   `msgstr` mới vào `vi.po` — không export thẳng đè `.po`):
   - `gsms_core/i18n/gsms_core.pot`/`vi.po`: 34 msgid mới (field label,
     message lỗi `UserError`, tên action/menu/model). Việc regenerate
     `.pot` cũng "vô tình" phát hiện `gsms_core.pot` đã lỗi thời từ
     trước (thiếu ~40 msgid của `gsms.feedback` — Giai đoạn 7, không
     thuộc phạm vi giai đoạn này, **không sửa**, chỉ ghi nhận).
   - `gsms_portal/i18n/gsms_portal.pot`/`vi.po`: 23 msgid mới (toàn bộ
     UI 2 template `student_profile_edit`/`gsms_student_edit_requests`).
   - `ir.model.fields.selection` (`state`: Submitted/Approved/Rejected)
     **không đi qua `.po`** (gotcha đã biết) — set qua ORM trong
     `gsms_core/hooks.py` (`SELECTION_FIXES`); tương tự
     `MODEL_NAME_FIXES`/`MENU_NAME_FIXES`/`ACTION_WINDOW_NAME_FIXES` cho
     model/menu/action mới. Thêm 1 pass `_fix_view_terms()` **riêng**
     (`STUDENT_EDIT_REQUEST_VIEW_XMLIDS`/`_REPLACEMENTS`) chỉ áp dụng
     cho `view_gsms_student_edit_request_search` (nhãn filter
     "Submitted"/"Approved"/"Rejected") — tách khỏi
     `VIEW_TERM_REPLACEMENTS` dùng chung để tránh trùng khoá ảnh hưởng
     view khác.
   - **Verify qua DB thật** (không chỉ tin `.po`, theo `odoo shell`):
     đã xác nhận đúng cho cả 3 selection label, menu/action/model name,
     6 field label, 5 filter/group-by term trong search view, và 1
     `UserError` dịch đúng khi gọi với `context={'lang': 'vi_VN'}`.
     Verify tiếp qua HTTP thật `/vi/student/profile/edit` (Phụ huynh) và
     `/vi/gsms/student-edit-requests` + `/vi/gsms` (Giáo lý viên): toàn
     bộ label/tiêu đề/trạng thái rỗng hiển thị đúng tiếng Việt.
   - **Lưu ý môi trường**: DB đã cài `gsms_core` từ trước nên
     `post_init_hook` không tự chạy lại — phải gọi thủ công
     `from odoo.addons.gsms_core.hooks import post_init_fix_translations;
     post_init_fix_translations(env); env.cr.commit()` qua `odoo shell`
     sau mỗi lần `-u` có thêm `SELECTION_FIXES`/`MENU_NAME_FIXES`/...
     mới (đã làm, xem `post_init_hook` docstring).
7. [x] Viết test — phát hiện thêm 2 bug thật qua chính các test này
   (xem mục "Bug phát hiện" bên dưới):
   - `gsms_core/tests/test_giai_doan_13_student_edit_request.py`
     (`TransactionCase`, 13 test): validate whitelist (từ chối field
     ngoài whitelist/giá trị rỗng/sai kiểu), `create()` chặn phụ huynh
     tạo cho học sinh không phải con mình, `action_approve()` áp đúng
     thay đổi lên `gsms.student` (kể cả bí tích) bằng sudo + gửi
     notification, `action_reject()` bắt buộc `feedback`, không duyệt
     được 2 lần, `_check_is_approver()` chặn Teacher ngoài lớp chủ
     nhiệm, không cho sửa lại record sau khi submit (trừ qua action).
   - `gsms_portal/tests/test_giai_doan_13_student_edit_request_portal.py`
     (`HttpCase`, 9 test): phụ huynh nộp form tạo đúng
     `gsms.student.edit.request`; Teacher đúng lớp thấy + duyệt qua route
     POST; Teacher khác lớp không thấy/không ảnh hưởng được (ir.rule);
     phụ huynh khác/Học sinh không truy cập được `/student/profile/edit`
     hoặc `/gsms/student-edit-requests` (404); reject thiếu `feedback` →
     lỗi hiển thị trên trang, giữ nguyên trạng thái `submitted`.
   - **Cả 2 file test đều thiếu import trong `tests/__init__.py`** lúc
     mới viết — Odoo không tự động discover file test, phải thêm dòng
     `from . import test_giai_doan_13_...` thủ công (đã sửa, đã verify
     lại bằng cách chạy suite và thấy log "Starting TestGiaiDoan13...").
8. [x] Chạy test suite `gsms_core,gsms_portal` theo lệnh chuẩn
   (`CLAUDE.md` mục 7) — **`0 failed, 0 error(s) of 359 tests`** (tăng từ
   337 baseline trước giai đoạn này).
9. [x] Kiểm tra bằng mắt qua HTTP thật (curl + DB thật, tương đương cách
   verify "bằng mắt" đã dùng xuyên suốt các giai đoạn trước của dự án
   này — không có công cụ chụp màn hình trình duyệt thật trong môi
   trường này): phụ huynh (`phuhuynh_an`/`8888`) nộp yêu cầu qua
   `/vi/student/profile/edit` hiện đúng dữ liệu + label tiếng Việt; GLV
   (`giaovien_khaitam`/`8888`) xem `/vi/gsms/student-edit-requests` +
   badge trang chủ `/vi/gsms` hiện đúng tiếng Việt; ACL Admin backend
   xác nhận qua `odoo shell` (mục 6). **Chưa verify được responsive
   375px/1024px bằng trình duyệt thật** — CSS tái dùng nguyên `o_gsms_card`/
   `o_gsms_form_group`/`o_gsms_list_group`/`o_gsms_field_row` có sẵn
   trong `gsms_theme.scss` (đã responsive-tested ở các giai đoạn trước),
   không thêm class CSS mới nào cho 2 template này nên rủi ro tràn ngang
   thấp, nhưng nên xác nhận lại bằng mắt trên trình duyệt thật khi có
   điều kiện.
10. [x] Cập nhật trạng thái tài liệu này thành `Đã triển khai`.

## 4.1 Bug thật phát hiện khi hoàn thiện (không có trong kế hoạch gốc)

Ngoài các mục checklist trên, quá trình viết test và verify phát hiện
thêm 2 lỗi runtime thật sự (không phải thiếu sót quy trình) trong phần
code đã có sẵn trước khi tôi bắt đầu:

1. **`gsms_student_portal_templates.xml`** (`student_profile_edit`):
   `<label t-att-for="spe_#{row['key']}" .../>` dùng nhầm `t-att-for`
   (chỉ nhận biểu thức Python) thay vì `t-attf-for` (cú pháp format-string
   `#{...}`) — render trang `/student/profile/edit` sẽ lỗi ngay từ vòng
   lặp field đầu tiên. Đã sửa thành `t-attf-for`.
2. **`gsms_student_portal.py`** (`_render_student_profile_edit`):
   `state_options = dict(student.sacrament_ids._fields['state']
   ._description_selection(request.env))` — convert list `(value, label)`
   thành `dict` rồi `t-foreach` trong template lặp qua **key string**
   thay vì tuple, khiến `opt[0]`/`opt[1]` lấy nhầm ký tự đầu/thứ 2 của
   key (vd. dropdown "State" của bí tích hiện `d`/`o`, `n`/`o`, `u`/`n`
   thay vì "Done"/"Not Done"/"Unknown"). Đã sửa bỏ `dict(...)`, giữ
   nguyên list tuple.
3. **`gsms_student_portal.py`** (`_render_student_profile_edit`) và
   **`gsms_student_edit_request.py`** (`_changes_rows`): nhãn field động
   (Address/Gender/Date of Birth...) lấy qua `f.string` (thuộc tính field
   Python — luôn là chuỗi nguồn tiếng Anh cố định, **không bao giờ** dịch
   theo `lang` hiện tại, khác hẳn `_description_selection()` dùng cho
   Selection đã dịch đúng) — khiến 14 nhãn field trên form
   `/student/profile/edit` và trang duyệt luôn tiếng Anh dù trang đã ở
   `/vi/...` (người dùng phát hiện 2026-08-31). Đã sửa dùng
   `student.fields_get([...])[field]['string']` (API chính thức trả
   `field_description` đã dịch theo context) ở cả 2 nơi.
4. **`gsms_student_edit_request.py`** (`_class_teacher_users`): không
   `sudo()` khi truy vấn `res.users` — Phụ huynh (không có quyền đọc
   `res.users`) tạo yêu cầu sẽ luôn gặp `AccessError` ngay tại `create()`
   (do `_schedule_approval_activities()` gọi `_get_approvers()` chạy
   dưới quyền Phụ huynh). Đã thêm `self.sudo()` vào đầu chuỗi truy vấn —
   an toàn vì hàm này chỉ dùng để xác định người cần thông báo, không
   phải quyết định cấp quyền duyệt (quyết định đó vẫn ở
   `_check_is_approver()`, không đổi).

## 5. Kiểm thử (DoD)

- Phụ huynh chỉ đề xuất sửa được hồ sơ con mình, chỉ field trong
  whitelist, không xoá rỗng được field.
- GLV chỉ duyệt được yêu cầu của học sinh lớp mình chủ nhiệm; Trưởng xứ
  đoàn duyệt được toàn trường.
- Approve áp đúng thay đổi lên `gsms.student` (kể cả bí tích), gửi
  thông báo cho phụ huynh qua `gsms.notification` chuẩn (hiện ở tab
  Thông báo Portal).
- Reject bắt buộc lý do, gửi thông báo kèm lý do.
- Super Admin/School Admin/Cha xứ/Trưởng xứ đoàn xem được danh sách qua
  Admin Web Client; School Admin/Cha xứ không sửa/xoá được.
- Test suite `gsms_core`/`gsms_portal` chạy `0 failed` — đạt: `0 failed,
  0 error(s) of 359 tests`.
- i18n verify qua DB thật — đạt (mục 4 khoản 6).
- Đã kiểm tra qua HTTP thật (curl + tài khoản demo) + `odoo shell` —
  đạt; **chưa** kiểm tra bằng mắt trên trình duyệt thật (mobile 375px/
  desktop 1024px) do môi trường này không có công cụ trình duyệt/chụp
  màn hình — nên làm khi có điều kiện, xem mục 4 khoản 9.

## 6. Follow-up (2026-08-31, theo phản hồi người dùng sau khi verify thật)

- **Bug nhãn field chưa dịch trên `/vi/student/profile/edit`**: xem chi
  tiết ở mục 4.1 khoản 3 — nguyên nhân gốc là dùng `f.string` (chuỗi
  nguồn Python, không dịch) thay vì `fields_get()[field]['string']`
  (field_description đã dịch theo `lang`). Sửa ở `_render_student_profile_edit`
  (`gsms_student_portal.py`) và `_changes_rows` (`gsms_student_edit_request.py`).
  Verify qua HTTP thật (`phuhuynh_an`/`8888` → `/vi/student/profile/edit`):
  đủ 14/14 nhãn field tiếng Việt ("Tên thiếu nhi", "Ngày sinh", "Giới
  tính", "Nơi sinh", "Số giấy khai sinh / CCCD", "Địa chỉ", "Thông tin
  sức khỏe", "Hoàn cảnh đặc biệt", "Giáo xứ gốc", "Giáo họ gốc", "Giáo
  phận gốc", "Địa chỉ giáo xứ gốc", "Cha giới thiệu", "SĐT Cha giới
  thiệu"), cả nhãn bí tích ("Trạng thái"/"Ngày"/"Giáo xứ"/"Giáo phận") và
  "Ghi chú".
- **Đưa "Sửa thông tin" lên đầu danh sách** ở trang chủ `/student`
  (`gsms_student_portal_templates.xml`, template `student_home`): trước
  đứng cuối cùng (sau Schedule/Attendance/Grades/Report Card), giờ đứng
  **đầu tiên** — vẫn giữ điều kiện chỉ hiện với `group_parent`. Verify
  qua HTTP thật: thứ tự đúng "Sửa thông tin → Lịch học → Điểm danh →
  Điểm → Học bạ".
- Verify lại: test suite `gsms_core`/`gsms_portal` chạy `0 failed, 0
  error(s) of 359 tests` (không đổi số lượng test, chỉ sửa logic hiển
  thị/thứ tự).
