# Giai đoạn 3' — Điểm, hạnh kiểm, học bạ + duyệt

> **Trạng thái:** Mục 1–9: Đã triển khai (2026-08-12, verify 2026-08-13).
> Mục 10: Đã xác nhận (2026-08-14) — sẵn sàng triển khai, kế hoạch chi
> tiết ở mục 10.1.
> Mục 11: Đã triển khai (2026-08-14). Verify: `0 failed, 0 error(s)`/113
> tests (4 HttpCase mới + 1 assertion sửa).

Tài liệu tham khảo: [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) mục 4/6,
`CLAUDE.md` mục 3.1–3.2.

Phạm vi đã chốt với người dùng trước khi code:
1. **Admin + Portal cho Teacher nhập điểm/hạnh kiểm**; Student/Parent
   xem học bạ qua Portal để dành giai đoạn sau (access/`ir.rule` đã khai
   báo sẵn theo đúng convention, chưa có route/UI dùng tới).
2. `gsms.grade`: 1 điểm tổng kết/môn/học kỳ (không chia điểm thành
   phần).
3. `gsms.conduct`: giáo lý viên tự đánh giá, nhập tay (không tính tự
   động từ % chuyên cần).
4. `gsms.report.card`: tổng hợp theo **năm học** (`academic_year_id`).

## 1. Model nghiệp vụ

- `gsms.grade` (`gsms_core/models/gsms_grade.py`) — điểm môn học:
  `student_id`, `class_id`, `subject_id`, `term_id` (đều required, tường
  minh — không suy ra qua `enrollment`), `score` (Float),
  `academic_year_id`/`company_id` related+store. Unique
  `(student_id, class_id, subject_id, term_id)`.
- `gsms.conduct` (`gsms_core/models/gsms_conduct.py`) — hạnh kiểm:
  `student_id`, `class_id`, `term_id`, `state` (Selection
  good/fair/average/weak = Tốt/Khá/TB/Yếu). Unique
  `(student_id, class_id, term_id)`.
- `gsms.report.card` (`gsms_core/models/gsms_report_card.py`) — học bạ
  tổng hợp theo năm học, `_inherit = ['mail.thread',
  'mail.activity.mixin']`. State machine `draft → submitted →
  approved`/`rejected` (`action_submit`/`action_approve`/
  `action_reject`, đặt tên method chuẩn theo đúng yêu cầu ở
  `docs/giai-doan-1-core-admin.md` — trước đó chưa từng chốt tên, xử lý
  dứt điểm ở đây). `conclusion` (promoted/reconsider/held_back = Lên
  lớp/Xét lại/Ở lại). `grade_ids`/`conduct_ids`/`average_score` là
  computed (không stored, tính qua `search()` theo
  `student_id`+`academic_year_id` — không thêm field quan hệ ngược trên
  `gsms.grade`/`gsms.conduct` vì 1 học kỳ có thể thuộc nhiều report card
  khác nhau về mặt lý thuyết, quan hệ chỉ 1 chiều truy vấn). Unique
  `(student_id, academic_year_id)`.
- `write()` override trên `gsms.report.card`: khoá `student_id`/
  `class_id`/`academic_year_id`/`conclusion` sau khi đã `approved`
  (raise `UserError`), chỉ `state` mới đổi được qua các `action_*`.

## 2. Permission hành động đặc biệt

- `report_card.approve`/`reject` — `_check_is_approver()` code tay kiểm
  tra `self.env.user.has_group('gsms_core.group_cha_xu')` hoặc
  `group_truong_xu_doan`, raise `AccessError` nếu không đúng —
  **không** khai báo qua `ir.model.access.csv` (theo `CLAUDE.md` mục
  3.2). Nút Approve/Reject trên form còn ẩn UI qua `groups=` (chỉ để ẩn
  nút, không thay thế check server).
- `action_submit()`: `draft`/`rejected` → `submitted`, không giới hạn
  `has_group` (giáo lý viên nộp học bạ lớp mình dạy, đã giới hạn qua
  `ir.rule`); tự `activity_schedule` giao việc duyệt cho từng user thuộc
  `group_cha_xu`/`group_truong_xu_doan` trong cùng company.
- `ir.model.access.csv`/`ir_rule.xml`: cả 3 model theo đúng ma trận 7
  group hiện có (mẫu `gsms.attendance`) — quản lý (super_admin/
  school_admin/cha_xu/truong_xu_doan) full CRUD; `teacher` read/write/
  create không unlink (`1,1,1,0`), scope qua
  `class_id.class_teacher_ids.teacher_id.user_id`; `student`/`parent`
  chỉ đọc, scope qua `student_id`/`student_id.guardian_ids` (hạ tầng sẵn
  cho Portal Student/Parent giai đoạn sau).

## 3. Báo cáo học bạ

- QWeb report PDF (`gsms_core/report/gsms_report_card_report.xml`) —
  `ir.actions.report` kiểu `qweb-pdf`, template kế thừa
  `web.html_container`/`web.external_layout`, hiển thị điểm theo môn x
  học kỳ, hạnh kiểm theo học kỳ, điểm trung bình, kết luận. Đây là
  report QWeb đầu tiên của module (chưa có mẫu sẵn để tham chiếu, đã
  dựng theo chuẩn Odoo 19 core).

## 4. Admin (Web Client)

- View/menu chuẩn: `gsms_grade_views.xml`, `gsms_conduct_views.xml`,
  `gsms_report_card_views.xml` (tree/form/search/action), menu "Grades
  & Report Cards" trong `gsms_menu_views.xml`.
- Smart button `action_view_grades`/`action_view_conduct`/
  `action_view_report_cards` trên form `gsms.class` (cùng mẫu
  `action_view_sessions` có sẵn).
- Form `gsms.report.card`: `statusbar` + nút `action_submit`/
  `action_approve`/`action_reject`, notebook hiển thị `grade_ids`/
  `conduct_ids` (readonly), chatter cho luồng duyệt.

## 5. Portal (Teacher) — `gsms_portal`

- Route mới trong `gsms_website.py` (cùng convention route hiện có:
  `request.update_context(lang=...)`, `search()` thay `browse().exists()`,
  nhãn dịch sinh trong request):
  - `GET/POST /gsms/classes/<id>/grades[/save]` — bảng học sinh x môn
    theo học kỳ (chọn học kỳ qua nút tab nếu năm học có nhiều học kỳ),
    input điểm lưu ngay khi rời ô (`change`) qua `jsonrpc`.
  - `GET/POST /gsms/classes/<id>/conduct[/save]` — cùng pattern tap-to-
    save nhóm nút trạng thái như màn điểm danh (`o_gsms_state_btn`), 4
    mức Tốt/Khá/TB/Yếu tái dùng bảng màu present/late/excused/absent.
  - `GET /gsms/classes/<id>/report-cards` — danh sách học bạ của lớp
    theo năm học hiện tại (find-or-create từng học sinh qua
    `gsms.report.card.get_or_create()`, cùng pattern
    `get_or_create_for_class_today` của `gsms.session.instance`), nút
    "Submit" gọi `action_submit`.
  - `POST /gsms/report-cards/<id>/submit` (`jsonrpc`).
- Template mới: `gsms_class_grades`, `gsms_class_conduct`,
  `gsms_class_report_cards`; thêm 3 link trên `gsms_class_detail` (tách
  thành card "Actions" riêng dạng `o_gsms_list_group`, gộp cả link
  "Weekly Schedule" cũ vào đây).
- JS: `gsms_grade.js`, `gsms_conduct.js`, `gsms_report_card.js`
  (`Interaction`, cùng mẫu `gsms_attendance.js`).
- Không thêm mục mới vào bottom tab bar mobile (giữ nguyên 4 phần tử) —
  truy cập qua trang chi tiết lớp. **Đã đổi ở Giai đoạn 4'** (thông báo):
  tab bar giờ có 5 mục (Home, My Classes, FAB "+", Notifications, Account) —
  xem `docs/giai-doan-4-thong-bao.md` mục 5.3.

## 6. i18n

- Đã cập nhật `gsms_core/i18n/vi.po` và `gsms_portal/i18n/vi.po` (dùng
  `odoo i18n export` để tool tự merge/sort thay vì sửa tay — xem lệnh ở
  mục 8 dưới) với đầy đủ nhãn tiếng Việt cho field/model/view/menu/
  button/message mới.
- **Gotcha thứ 6 (mới, mở rộng gotcha thứ 5 ở
  `docs/giai-doan-2-auth-portal-diem-danh.md`)**: ngoài
  `ir.model.fields.selection.name` đã biết là không nạp đúng qua `.po`,
  lần này phát hiện thêm **`ir.model.fields.field_description`,
  `ir.model.name`, `ir.actions.act_window.name`, `ir.ui.menu.name`
  cũng có thể bị "rớt" khi nạp `.po` qua `-u`** — không phải luôn luôn,
  chỉ với một số field/model cụ thể (đã xác nhận bằng cách export lại
  `.po`, `-u`/`--i18n-overwrite` nhiều lần, và gọi thẳng
  `TranslationImporter` qua `odoo shell`, đều cho cùng kết quả thiếu).
  Đã cô lập: tách riêng từng khối `msgid` bị thiếu (`Score`, `Conduct`
  kèm comment `#. odoo-python` do trùng chuỗi nguồn với
  `_('Conduct')` trong `gsms_class.py`) ra file `.po` riêng thì parser
  đọc đúng — nghĩa là lỗi nằm ở việc xử lý file `.po` lớn (nhiều `msgid`
  trộn location `code:`/`model:`), không phải do nội dung từng khối sai
  cú pháp. **Chưa xác định được nguyên nhân gốc** (nghi ngờ bug trong
  `odoo.tools.translate.translation_file_reader`/`TranslationImporter`
  ở Odoo 19 khi file lớn), cần điều tra thêm nếu gặp lại ở giai đoạn
  sau. **Cách khắc phục đã áp dụng**: set trực tiếp qua ORM (như gotcha
  thứ 5) cho các field/model/menu/action bị thiếu — xem script mẫu:
  ```python
  env['ir.model'].search([('model', '=', 'gsms.grade')]) \
      .with_context(lang='vi_VN').write({'name': 'Điểm'})
  env['ir.model.fields'].search([
      ('model', '=', 'gsms.grade'), ('name', '=', 'score'),
  ]).with_context(lang='vi_VN').write({'field_description': 'Điểm'})
  env.ref('gsms_core.menu_galilee_conduct') \
      .with_context(lang='vi_VN').write({'name': 'Hạnh kiểm'})
  ```
  Đã áp dụng cho: 3 model name, field label cốt lõi của cả 3 model, 4
  menu item, 3 action window + 1 action report. Selection label (mục 1)
  vẫn theo đúng gotcha thứ 5 cũ.
- **Cập nhật 2026-08-13 — phạm vi bug rộng hơn nhiều so với ban đầu
  tưởng, không chỉ Giai đoạn 3'**: người dùng export thử `gsms_core` ra
  file `.po` mới từ Settings > Translations để đối chiếu, báo thiếu rất
  nhiều field. Lúc đầu nghi ngờ chính export cũng lỗi (kiểm tra 2 field
  "Galilee"/"Email" thấy DB có `vi_VN` — nhưng 2 field này **trùng chữ
  Anh-Việt nên không phải bằng chứng đại diện**, kết luận "export bị
  lỗi" ở lượt kiểm tra đó **là kết luận sai**). Sau khi người dùng báo
  trực tiếp list/form của `gsms.session`/`gsms.session.instance`/
  `gsms.attendance` vẫn tiếng Anh, audit lại toàn bộ qua `psql` mới xác
  nhận: **export đúng, field các model này thật sự chưa từng có
  `vi_VN`** — bug nạp `.po` (gotcha thứ 5/6) ảnh hưởng **từ Giai đoạn 2'
  trở đi** (mọi model thêm sau `gsms.student`/`gsms.class`), không chỉ
  3 model mới của Giai đoạn 3'. Đã audit + sửa toàn diện qua `psql`/
  `odoo shell` cho **toàn bộ `gsms.*` + field riêng của `res.partner`/
  `res.users`** (không chỉ phạm vi Giai đoạn 3'):
  - Viết script tự động: với field nào thiếu `vi_VN`, tìm field/model
    KHÁC trong toàn hệ thống (kể cả module core Odoo) đã dịch đúng
    **cùng chuỗi nguồn en_US** rồi copy lại — xử lý tự động ~124 field
    (đa số là field kế thừa chuẩn như `id`/`name`/`active`/
    `create_date`/`message_ids`...), chỉ còn ~30 field/model/menu/action
    có chữ riêng của `gsms_core` (vd. "Weekday", "Session Instances",
    "Grade Count") phải dịch tay.
  - `ir.model.fields.help`, `ir.model.constraint.message` cũng là field
    JSONB translate bị ảnh hưởng — sửa qua
    `record.with_context(lang='vi_VN').write({'help': ...})`/
    `{'message': ...}`.
  - Text trong `arch_db` của view (nút "Submit"/"Approve"/"Reject",
    tiêu đề `<strong>...</strong>` trong QWeb report, tiêu đề ô tìm
    kiếm, filter "Present"/"Planned"...) — **không set được bằng
    `write()` thường** (phải ghi đè nguyên `arch_db`), dùng API
    `record.update_field_translations('arch_db', {'vi_VN': {'Source
    text': 'Bản dịch'}})` (Odoo ≥17, dịch từng cụm mà không phải viết
    lại toàn bộ XML).
  - **8 field còn thiếu sau audit không sửa** vì thuộc `res.users` gốc
    của module `base`/`mail`/`auth_totp` (Latest Login, Out of Office,
    IM status...) — không phải field của `gsms_core`, ngoài phạm vi
    module này.
  - **Cập nhật tiếp 2026-08-13 (sau khi test lại trên UI mobile thật)**:
    `update_field_translations('arch_db', {'vi_VN': {msgid_ngắn: ...}})`
    với msgid ngắn (vd. chỉ `'Weekly Schedule'`) **âm thầm không áp dụng**
    cho một số vị trí dù không báo lỗi — **đã tìm ra nguyên nhân cụ
    thể**: gọi trực tiếp
    `view._fields['arch_db'].get_trans_terms(view.arch_db)` trong `odoo
    shell` mới thấy "term" thật Odoo trích ra **không phải chỉ đúng chữ
    hiển thị**, mà gộp cả khối nhiều dòng gồm thẻ tĩnh liền kề không có
    `t-field`/`t-esc` ở giữa (vd. `<span class="o_gsms_list_item_title">
    Weekly Schedule</span>\n<i class="fa fa-chevron-right"/>` là **1
    term duy nhất**, không phải chuỗi `"Weekly Schedule"` đơn lẻ) — khớp
    y hệt cách `xml_translate` của Odoo gộp text tĩnh liền kề, chỉ tách
    term tại ranh giới `t-field`/`t-esc`/`t-out` (giải thích vì sao
    `<strong>...</strong>` đứng trước `t-field` lại set đúng ngay từ đầu
    — nó tự tách thành 1 term riêng, không bị gộp). **Cách khắc phục
    đúng**: gọi `get_trans_terms()` lấy đúng list term thật của từng
    view, thay thế chuỗi con theo từ điển Anh→Việt ngay trên từng term
    (không đoán cấu trúc XML), rồi mới `update_field_translations()`
    với đúng term đã trích — đã áp dụng lại cho toàn bộ view đã sửa ở
    cả `gsms_core` (14 view) và `gsms_portal` (13 template, phát hiện
    qua báo lỗi thực tế của người dùng khi xem trang chi tiết lớp trên
    mobile — 4 link "Weekly Schedule/Grades/Conduct/Report Cards" vẫn
    tiếng Anh dù `.po`/DB đã có bản dịch đúng ở nơi khác).
  - Đã gộp cách làm đúng này vào `gsms_core/hooks.py`
    (`_fix_view_terms()` dùng chung) và thêm `gsms_portal/hooks.py`
    (`post_init_hook` riêng cho `gsms_portal`, vì hook chỉ chạy khi
    chính module đó được cài, không thể gộp chung vào hook của
    `gsms_core`) — đảm bảo cài mới cả 2 module đều tự có bản dịch đúng
    ngay từ đầu.
  - **Giải pháp lâu dài (durable fix)**: gộp toàn bộ script sửa (kể cả
    thuật toán tự copy) vào `gsms_core/hooks.py`
    (`post_init_fix_translations`), đăng ký `post_init_hook` trong
    `__manifest__.py` — **tự chạy 1 lần khi cài module mới** (`-i`,
    không chạy lại khi `-u`) để môi trường cài mới (staging/production)
    không lặp lại tình trạng thiếu bản dịch như trên máy dev (vốn chỉ
    được vá bằng lệnh `odoo shell` thủ công, không tự động hoá, sẽ mất
    khi cài lại từ đầu ở máy khác nếu không có hook này).
  - **Chưa khắc phục được**: các message `UserError`/`_()` gọi trực
    tiếp trong code Python (`gsms_report_card.py` — "Only draft or
    rejected...", "This report card has been approved...", "Use the
    Submit/Approve/Reject buttons...", "Review report card: %s") vẫn
    hiển thị tiếng Anh cho user vi_VN — cơ chế dịch runtime cho các
    chuỗi này (`code_translations.get_python_translations()`) đọc trực
    tiếp từ `.po` mỗi lần cần (không phải bản ghi DB có thể ORM-ghi
    đè), và bị **cùng 1 bug parser** (test trực tiếp trong `odoo shell`
    chỉ trả về 5/15+ chuỗi `_()` thật sự có của `gsms_core` — không
    liên quan riêng Giai đoạn 3, ảnh hưởng toàn bộ module). Không tìm
    được cách khắc phục an toàn trong phạm vi module (sửa sẽ phải đụng
    vào `odoo.tools.translate` lõi) — chấp nhận fallback tiếng Anh cho
    các message lỗi này, ghi nhận rõ ở đây để giai đoạn sau biết trước
    khi cần thêm message mới tương tự.
  - Phát hiện thêm 2 nhãn của Giai đoạn 1' cũng chưa từng có `vi_VN`
    ngoài phạm vi Giai đoạn 3' — "Emergency Contact" (`res.partner`/
    `res.users`) và "Father"/"Mother"/"Other Guardian" (Selection
    `relationship`) — đã hỏi và được người dùng xác nhận bổ sung luôn
    (2026-08-13), gộp vào `hooks.py` cùng đợt.

## 7. Rà soát bổ sung (code review, 2026-08-13)

Sau khi triển khai xong, chạy code review (7 hướng độc lập) trước khi
báo hoàn thành, phát hiện và đã sửa các lỗi sau (không phát sinh thêm
phạm vi ngoài Giai đoạn 3'):

- **Bảo mật/đúng phạm vi đã chốt**: link + route
  `/gsms/classes/<id>/grades`/`conduct`/`report-cards` (và các
  route `save`/`submit`) chưa chặn Student/Parent — họ vẫn xem được
  (dù không sửa được) do model `gsms.class` đã có `ir.rule` cho phép
  Student/Parent xem lớp mình/con em. Đã thêm `_can_manage_grades()`
  (chặn 2 group này) ở đầu mọi route liên quan + ẩn link tương ứng
  trên `gsms_class_detail` (`can_manage_grades` truyền vào template).
- **Vi phạm CLAUDE.md mục 3.2 (nghiêm trọng nhất)**: `ir.model.access.csv`
  cho `gsms.report.card` cấp `teacher` quyền `write=1` trên toàn model
  (kể cả field `state`), trong khi `_check_is_approver()` chỉ nằm trong
  `action_approve`/`action_reject` — nghĩa là giáo lý viên có thể tự
  duyệt học bạ bằng cách gọi thẳng `write({'state': 'approved'})`, bỏ
  qua toàn bộ action method. Đã sửa `write()` trên `gsms.report.card`:
  chặn mọi thay đổi `state` trừ khi có context key nội bộ
  (`ALLOW_STATE_WRITE_KEY`) do chính `action_submit/approve/reject` gán
  — không group nào (kể cả cha_xu/school_admin có full CRUD) ghi thẳng
  `state` được nữa. Có test xác nhận (`test_direct_state_write_bypassing_action_is_blocked`).
- **Luồng nộp học bạ bị vỡ với Teacher thật**: `action_submit()` gọi
  `activity_schedule()` bằng chính user gọi (Teacher, chỉ có
  `base.group_portal`, không có `base.group_user` mà ACL của module
  `mail` yêu cầu để tạo `mail.activity`) → `AccessError` không bắt được
  khi Teacher bấm "Submit" qua Portal thật (test cũ gọi trực tiếp bằng
  superuser nên không phát hiện ra). Đã bọc `sudo()` cho lệnh
  `activity_schedule` này.
- **Xóa điểm qua Portal bị vỡ**: xóa trắng ô điểm gọi `grade.unlink()`,
  nhưng ACL của `teacher` trên `gsms.grade` không có quyền `unlink`
  (chủ ý, theo mục 2 của tài liệu này) → lỗi khi Teacher xóa điểm đã
  nhập. Đã đổi thành `grade.sudo().unlink()` (an toàn vì `grade` đã được
  tìm qua `search()` có `ir.rule` giới hạn đúng lớp của Teacher).
- **`get_or_create` học bạ có thể vi phạm unique constraint**: tìm theo
  `(student_id, academic_year_id)` bằng env thường — nếu học sinh
  chuyển lớp giữa năm, giáo lý viên lớp mới không thấy học bạ cũ (do
  `ir.rule` theo lớp) nên `create()` mới sẽ vi phạm unique, ra
  `IntegrityError` khi tải trang. Đã sửa: tìm bằng `sudo()`, nếu thấy
  học bạ thuộc lớp khác thì cập nhật lại `class_id` (bỏ qua nếu đã
  `approved`, giữ nguyên lớp tại thời điểm duyệt).
- **Nhãn trạng thái học bạ hiển thị mã kỹ thuật thay vì nhãn dịch**:
  template portal dùng `t-esc="card.state"` (in ra `draft`/`submitted`...)
  thay vì `t-field="card.state"` (in nhãn đã dịch, đúng pattern đã dùng
  cho `session.weekday`). Đã sửa + trả thêm `state_label` từ route
  `report_card_submit` để JS cập nhật badge đúng nhãn sau khi nộp.
- **Chuỗi trạng thái lưu trong JS chưa qua i18n**: `gsms_grade.js`/
  `gsms_conduct.js` hardcode "Saving..."/"Saved"/"Save failed" (cùng
  mẫu với `gsms_attendance.js` cũ, không thuộc phạm vi sửa) — đã bọc
  `_t()` (`@web/core/l10n/translation`) cho 2 file mới này theo đúng
  CLAUDE.md mục 1.
- Thêm test: `test_giai_doan_3_report_card.py` (1 test mới cho state
  bypass) và `gsms_portal/tests/test_giai_doan_3_grades_portal.py`
  (`HttpCase` mới, 8 test — Teacher dùng được đầy đủ Grades/Conduct/
  Report Cards qua Portal thật; Student bị chặn cả trang lẫn API
  `save`, không thấy link quản lý trên `gsms_class_detail`).
- Đã chạy lại toàn bộ test suite sau mỗi lượt sửa: **0 failed, 0
  error(s) trong 96 test** (23 test mới của Giai đoạn 3' — 15 ở
  `gsms_core` + 8 ở `gsms_portal`); 1 fail còn lại
  (`TestGsmsWebsite.test_account_page_shows_teacher_name`) xác nhận
  lại vẫn là lỗi tồn tại độc lập, không liên quan Giai đoạn 3'.

## 8. Kiểm thử / DoD

- `gsms_core/tests/test_giai_doan_3_report_card.py` (15 test case, 3
  class): unique constraint 3 model; aggregate `grade_ids`/
  `conduct_ids`/`average_score` theo năm học; state machine đầy đủ
  (submit từ draft/rejected, chặn submit khi đã submitted, approve/
  reject yêu cầu đúng group, khoá field sau khi approved); `ir.rule`
  cho cả teacher/student/parent trên cả 3 model; `get_or_create` idempotent.
- Đã chạy theo đúng lệnh Docker ở `CLAUDE.md` mục 7, kể cả sau lượt sửa
  ở mục 7 (`gsms_portal/tests/test_giai_doan_3_grades_portal.py` thêm 8
  `HttpCase`): **0 failed, 0 error(s) trong 23 test của Giai đoạn 3'**
  (tổng 96 test toàn bộ 2 module), 1 fail **không liên quan** —
  `TestGsmsWebsite.test_account_page_shows_teacher_name` ở
  `gsms_portal`, đã xác nhận lỗi này tồn tại độc lập với thay đổi
  Giai đoạn 3 — mẫu test dùng `self.teacher_user.name` ("teacher_website")
  trong khi template `/gsms/account` cố ý ưu tiên hiển thị
  `gsms.teacher.name` ("Cô Yến") — cần người dùng xác nhận có muốn sửa
  cùng lúc không, ngoài phạm vi Giai đoạn 3').
- Luồng nhập điểm → nộp → duyệt/từ chối; permission chặn đúng ai được
  duyệt (giáo lý viên không tự duyệt được, chỉ Cha xứ/Trưởng xứ đoàn) —
  đã verify qua test + đọc code, DoD đạt.

## 9. Sửa thêm theo báo lỗi thực tế của người dùng (2026-08-13)

- **`<chatter/>` trên model không có `mail.thread`**: mở form
  `gsms.attendance` báo `AttributeError:
  'gsms.attendance' object has no attribute '_get_thread_with_access'`.
  Nguyên nhân: `gsms_attendance_views.xml`/`gsms_session_instance_views.xml`
  (Giai đoạn 2', không phải do thay đổi Giai đoạn 3') có `<chatter/>`
  trong form nhưng `gsms.attendance`/`gsms.session.instance` không
  `_inherit mail.thread` — mỗi lần mở form, widget chatter gọi API mail
  cho model không hỗ trợ. Đã bỏ `<chatter/>` ở cả 2 form (model đơn
  giản, không cần audit trail).
- **`_rec_name` thiếu ở nhiều model** (người dùng yêu cầu rà soát toàn
  bộ): 7 model không có field `name` và không khai `_rec_name` →
  hiển thị dạng `gsms.xxx,123` ở breadcrumb/Many2one/chatter/activity —
  `gsms.class.teacher`, `gsms.student.sacrament`, `gsms.enrollment`,
  `gsms.attendance`, `gsms.grade`, `gsms.conduct`, `gsms.report.card`.
  Đã bổ sung `_rec_name = 'name'` + field `name` computed (không lưu,
  cùng mẫu `gsms.session` có sẵn), vd. `gsms.report.card` →
  "{Học sinh} - {Năm học}" — quan trọng nhất với `gsms.report.card` vì
  activity giao việc duyệt (`action_submit`) hiển thị tên bản ghi trong
  thông báo cho Cha xứ/Trưởng xứ đoàn. Nhân tiện phát hiện + thêm dòng
  `# -*- coding: utf-8 -*-` còn thiếu ở 3 file model chưa có (theo
  CLAUDE.md mục 3.2).
  - Riêng `gsms.session.instance` đã có field `name` (Title, tự nhập
    qua đăng ký nhanh) nên `_rec_name` đúng kỹ thuật, nhưng 10/11 bản
    ghi thực tế đang để trống Title (chỉ tạo qua action_generate_instances,
    không qua đăng ký nhanh) → hiển thị trống. Người dùng xác nhận thêm
    fallback: override `_compute_display_name()` — còn Title thì dùng
    Title, không thì fallback "Lớp - Ngày".
- **Rà soát `_rec_name` phát hiện thêm gap i18n** (dẫn tới phát hiện ở
  mục 6): khi so sánh `display_name` giữa các model, phát hiện
  `gsms.session`/`gsms.session.instance`/`gsms.attendance` (Giai đoạn
  2') hiển thị tên field bằng tiếng Anh — đã audit + sửa toàn diện, xem
  mục 6.
- Đã chạy lại toàn bộ test suite sau các lượt sửa trên: **0 failed, 0
  error(s) trong 96 test** (không đổi so với trước, các fix này không
  ảnh hưởng logic nghiệp vụ).

## 10. Đề xuất cải tiến — Phiếu nhập điểm theo môn (2026-08-14)

> **Trạng thái mục này:** Đã triển khai (2026-08-14). Verify: `0 failed,
> 0 error(s)`/116 tests (3 HttpCase mới trong
> `gsms_portal/tests/test_giai_doan_3_grades_portal.py`).

### Bối cảnh / vấn đề

- Người dùng test trên mobile thật báo: màn nhập điểm hiện tại
  (`/gsms/classes/<id>/grades`) có cảm giác "chỉ nhập được của 1 môn và
  kỳ 1/kỳ 2" — thực ra route hiện tại (`class_grades`/template
  `gsms_class_grades`) đã hiển thị **1 bảng ngang**: cột là tất cả môn
  học của khối, hàng là học sinh, chọn học kỳ qua tab. Vấn đề là trên
  mobile ≤576px bảng nhiều cột phải cuộn ngang
  (`o_gsms_table_wrap`) — trải nghiệm giống bảng tính, khác hẳn màn
  điểm danh/hạnh kiểm (danh sách dọc, mỗi học sinh 1 dòng, thao tác 1
  chạm — `o_gsms_attendance_list`/`o_gsms_attendance_row`), không đúng
  tinh thần mobile-first tap-to-save đã chốt ở `CLAUDE.md` mục 5. Cuộn
  ngang qua nhiều môn tạo cảm giác "chỉ làm được từng môn một" dù về mặt
  chức năng cả lớp + tất cả môn đã hiển thị cùng lúc.
- Yêu cầu cụ thể: cho giáo viên **tự tạo phiếu nhập điểm** giống
  **phiếu điểm danh** (luồng "+" đăng ký nhanh `/gsms/quick-attendance`
  → tạo `gsms.session.instance` → vào màn điểm danh dạng danh sách dọc
  cả lớp — xem mục 5 và `docs/giai-doan-2-auth-portal-diem-danh.md` mục
  9), và nhập điểm **cho cả lớp** trong 1 phiếu.

### Phân tích — không cần model mới

- `gsms.grade` đã chốt ở mục "Phạm vi đã chốt" đầu tài liệu này: **1
  điểm tổng kết/môn/học kỳ, không chia điểm thành phần**. Khác với điểm
  danh (`gsms.session.instance` phải tạo mới cho từng buổi cụ thể theo
  ngày vì buổi thực tế rời rạc so với lịch tuần lặp lại), một "phiếu
  điểm" cho 1 môn + 1 học kỳ + 1 lớp **đã tồn tại ngầm định** ngay khi
  có `subject_id`+`term_id`+`class_id` — không có khái niệm "buổi" rời
  rạc cần sinh mới theo ngày. Vì vậy **không thêm model mới** kiểu
  `gsms.grade.sheet` tương tự `gsms.session.instance` — "phiếu nhập
  điểm" ở đây là **1 màn hình điều hướng theo (môn, học kỳ)**, không
  phải 1 bản ghi DB mới, tránh vi phạm nguyên tắc không over-engineer
  (`CLAUDE.md` mục 9).
- Cơ chế "tự tạo" kiểu `get_or_create_for_class_today` của điểm danh
  không áp dụng 1-1 được vì điểm không gắn theo ngày cụ thể — thay vì
  thêm 1 màn điều hướng trung gian (danh sách môn, đã cân nhắc nhưng
  không chọn), người dùng chốt phương án đơn giản hơn: **bộ lọc chọn
  môn ngay trên chính màn Grades hiện có** (xem Thiết kế đề xuất) —
  không cần route mới cho từng môn, không cần bước "tạo" theo nghĩa
  ghi DB.

### Thiết kế đề xuất (đã chốt với người dùng, 2026-08-14)

1. **Bộ lọc chọn môn (multi-select) ngay trên `/gsms/classes/<id>/grades`**
   — giữ nguyên tab chọn học kỳ hiện có, thêm 1 bộ chọn môn học (checkbox
   nhiều lựa chọn) ngay đầu bảng. Giáo viên chọn 1 hoặc nhiều môn muốn
   nhập điểm; bảng chỉ hiển thị cột đúng những môn đã chọn (không hiển
   thị tất cả môn mặc định như hiện tại) — giải quyết vấn đề cuộn ngang
   trên mobile: chọn 1 môn → bảng còn 1 cột, không khác gì danh sách
   dọc; chọn nhiều môn là lựa chọn chủ động của giáo viên, không bị ép
   buộc.
2. **Nút "+" trong màn Grades** (không phải ở bottom nav) — bấm vào mở
   bộ chọn môn ở mục 1 (coi như hành động "tạo phiếu nhập điểm": chọn
   môn xong bấm "Áp dụng" để tải lại bảng theo đúng môn đã chọn). Truy
   cập màn này vẫn theo đúng luồng hiện có: **My Classes → chọn lớp →
   Grades** (không thêm lối tắt ở bottom tab bar, giữ nguyên 4 phần tử
   theo mục 5 — đã đổi thành 5 mục ở Giai đoạn 4', vẫn không có lối tắt
   tới Grades).
3. **Không thêm badge/cột tiến độ** ("x/y học sinh đã có điểm", cột số
   thứ tự...) — giáo viên tự nhìn ô trống/đã điền trong bảng là biết,
   không cần thêm chỉ báo trạng thái.
4. Route `/gsms/classes/<id>/grades` (GET) nhận thêm tham số
   `subject_ids` (danh sách id môn, qua query string) bên cạnh `term_id`
   hiện có; nếu chưa chọn môn nào, hiển thị trạng thái rỗng mời bấm "+"
   để chọn môn — không tự động hiển thị tất cả môn như hành vi cũ.
5. Route lưu `grades/save` **giữ nguyên logic hiện tại** (không cần thu
   hẹp còn 1 môn/lần gọi như phương án cũ đã bỏ) — vẫn nhận nhiều cặp
   student+subject trong 1 lần lưu, chỉ khác là số cột hiển thị theo
   đúng môn đã lọc.
6. JS (`gsms_grade.js`): thêm xử lý bộ chọn môn (submit GET để đổi query
   string `subject_ids`), giữ nguyên phần tap-to-save hiện có.

### Đã xác nhận với người dùng (2026-08-14)

1. Chọn môn qua **input multi-select ở đầu trang**, không phải danh
   sách phiếu điều hướng riêng từng môn.
2. **Không** hiển thị badge/cột trạng thái tiến độ — giáo viên tự biết
   qua việc nhìn ô trống/đã điền.
3. Nút "+" để "tạo phiếu nhập" nằm **trong màn Grades** (sau khi vào
   My Classes → chọn lớp → Grades), không phải lối tắt riêng ở bottom
   nav. Không còn câu hỏi mở nào — sẵn sàng code.

### 10.1 Kế hoạch triển khai chi tiết

#### Context

Chỉ thay đổi **Portal (gsms_portal)** — không đổi model `gsms.grade`
hay logic nghiệp vụ, không đổi ACL/`ir.rule`. Mục tiêu: giải quyết trải
nghiệm mobile kém (bảng ngang nhiều môn phải cuộn ngang) bằng cách để
giáo viên **tự chọn môn muốn nhập điểm** thay vì hệ thống hiển thị tất
cả môn cùng lúc. Fix lỗi chọn nhiều môn bị bỏ đi: form checkboxes submit
dạng multi-param (`?subject_ids=1&subject_ids=2`) không khớp controller
parse comma-separated → dùng hidden input + JS collect values.

#### Phạm vi thay đổi

| File | Thay đổi |
|---|---|
| `gsms_portal/controllers/gsms_website.py` | `class_grades()`: nhận thêm `subject_ids` (query string, danh sách id, phân cách bởi dấu phẩy); lọc `subjects`/`grades` theo đúng môn đã chọn; nếu rỗng trả về trạng thái "chưa chọn môn". |
| `gsms_portal/views/gsms_website_templates.xml` | Template `gsms_class_grades`: thêm nút "+" mở bộ chọn môn (checkbox multi-select) submit qua GET; bảng chỉ render cột theo `selected_subjects`; thêm trạng thái rỗng khi chưa chọn môn. |
| `gsms_portal/static/src/js/gsms_grade.js` | Thêm xử lý mở/đóng bộ chọn môn (thuần CSS toggle hoặc JS tối thiểu), giữ nguyên phần tap-to-save `blur` hiện có. |
| `gsms_portal/i18n/vi.po` + `gsms_portal/hooks.py` | Nhãn mới ("Select Subjects", "Apply", "No subject selected yet.") — áp dụng đúng quy trình `get_trans_terms()`/`update_field_translations()` như mục 6/11 nếu `.po`/`-u` không nạp đúng. |
| `gsms_portal/tests/test_giai_doan_3_grades_portal.py` | Cập nhật/thêm test cho tham số `subject_ids`, trạng thái rỗng khi chưa chọn môn. |

#### Các bước triển khai

**Bước 1 — Controller: lọc theo `subject_ids`**

```python
@http.route('/gsms/classes/<int:class_id>/grades', type='http', auth='user', website=True, sitemap=False)
def class_grades(self, class_id, term_id=None, subject_ids=None, **kwargs):
    ...
    all_subjects = request.env['gsms.subject'].search([('level_id', '=', klass.level_id.id)])
    selected_ids = [int(s) for s in (subject_ids or '').split(',') if s.strip()]
    selected_subjects = all_subjects.filtered(lambda s: s.id in selected_ids)
    students = klass.enrollment_ids.filtered('active').student_id
    grades = request.env['gsms.grade'].search([
        ('class_id', '=', klass.id), ('term_id', '=', term.id),
        ('subject_id', 'in', selected_subjects.ids),
    ]) if term and selected_subjects else request.env['gsms.grade']
    ...
    return request.render('gsms_portal.gsms_class_grades', {
        ..., 'all_subjects': all_subjects, 'selected_subjects': selected_subjects,
    })
```

- Giữ nguyên `_get_class_term()`, `_can_manage_grades()` như hiện tại.
- `grades/save` không đổi logic (vẫn nhận nhiều cặp student+subject).

**Bước 2 — Template: bộ chọn môn + nút "+"**

- Thêm nút tròn "+" (cùng phong cách nút "+" quick-attendance ở bottom
  nav, nhưng đặt trong card header của Grades, không phải bottom nav)
  mở 1 panel/form nhỏ: checkbox cho từng `all_subjects`, giá trị hiện
  tại lấy theo `selected_subjects`; nút "Áp dụng" submit **GET** tới
  cùng URL với query string `term_id` (giữ nguyên) + `subject_ids` nối
  bằng dấu phẩy.
- Nếu `selected_subjects` rỗng: hiển thị trạng thái rỗng "Chưa chọn môn
  học nào — bấm nút + để chọn môn cần nhập điểm." thay cho bảng.
- Nếu có `selected_subjects`: render bảng như cũ nhưng cột chỉ gồm
  đúng các môn đã chọn (tái dùng đúng markup `o_gsms_table`/
  `o_gsms_grade_input` hiện có, không đổi cấu trúc ô nhập điểm).
- Không thêm cột STT hay badge tiến độ.

**Bước 3 — i18n**

- Nhãn mới cần dịch: "Select Subjects" (tiêu đề panel chọn môn), "Apply"
  (nút áp dụng), "No subject selected yet. Tap + to choose subjects."
- Thêm vào `.po`; nếu sau khi `-u` vẫn không nạp đúng (đúng gotcha 5/6 đã
  ghi ở mục 6), bổ sung vào `gsms_portal/hooks.py` theo đúng quy trình
  `get_trans_terms()` + `update_field_translations()`, verify lại bằng
  `get_field_translations()`.

#### Kiểm thử

**HttpCase** (`gsms_portal/tests/test_giai_doan_3_grades_portal.py`):
- Chưa truyền `subject_ids` → thấy trạng thái rỗng, không thấy bảng.
- Truyền `subject_ids` 1 môn → bảng chỉ có 1 cột đúng môn đó.
- Truyền `subject_ids` nhiều môn (vd. 2 môn) → bảng có đúng 2 cột theo
  đúng thứ tự đã chọn.
- Lưu điểm qua `grades/save` với payload nhiều môn vẫn hoạt động đúng
  như trước (không regression).
- Student/Parent vẫn bị chặn hoàn toàn route này (giữ nguyên test cũ).

**Manual verify**: đăng nhập Teacher thật (`giaovien`/`123456`), vào
My Classes → Thêm Sức 1 → Grades → bấm "+" → chọn 1 môn → xác nhận bảng
hiển thị dạng 1 cột không cần cuộn ngang trên khung hình 375px.

#### Tiêu chí hoàn thành (DoD)

- Màn Grades có nút "+" mở bộ chọn môn multi-select, hoạt động đúng với
  1 hoặc nhiều môn được chọn.
- Không còn hiển thị mặc định tất cả môn khi chưa chọn gì.
- Không có badge/cột tiến độ nào được thêm.
- Toàn bộ test cũ + test mới pass (`0 failed`).

### 10.1 Kế hoạch triển khai chi tiết

Đã triển khai theo đúng kế hoạch (2026-08-14). Tóm tắt thay đổi:
- Controller `class_grades()`: thêm `subject_ids` (query string, comma-separated), parse an toàn (`isdigit`), lọc `subjects`/`grades` theo môn đã chọn; nếu rỗng trả về empty state.
- Template `gsms_class_grades`: thêm nút "+" (`o_gsms_fab--sm`) mở bộ chọn môn (checkbox multi-select + nút Apply submit GET); term tab cũ giữ nguyên `subject_ids`; bảng chỉ render cột `selected_subjects`; empty state "No subject selected yet." khi chưa chọn; selected tags hiển thị tên môn đã chọn trong header; fix form submit dùng hidden input + JS collect checkboxes (tránh lỗi multi-param).
- JS `gsms_grade.js`: thêm `GsmsGradeSelector` Interaction (toggle + onApply collect checkboxes → hidden input → submit).
- SCSS: thêm `.o_gsms_fab`, `.o_gsms_header_actions` (position relative), `.o_gsms_selected_tag`, `.o_gsms_subject_selector` dropdown-style, `.o_gsms_subject_selector_item`.
- `hooks.py`: bổ sung "Select subjects", "Apply", "No subject selected yet. Tap + to choose subjects." vào `VIEW_TERM_REPLACEMENTS`.
- Test: sửa `test_teacher_can_open_grades_conduct_report_cards_pages` (mở grades với `subject_ids`), thêm 3 test mới (empty state, single/multi subject filter, save works with filter).

**Bổ sung — Nút "+" Grades mở popup modal (2026-08-15)**: theo yêu cầu
người dùng ("tương tự popup quick-attendance"), bộ chọn môn trên trang
Grades chuyển từ dropdown (`o_gsms_subject_selector`) sang **Bootstrap
modal `#gsms_subject_modal`** cùng pattern với popup quick-attendance:
- Nút "+" (`aria-label="Select subjects"`) giờ là trigger Bootstrap
  (`data-bs-toggle="modal" data-bs-target="#gsms_subject_modal"`), bỏ
  `data-role="subject-selector-toggle"` + JS `onToggle` dropdown cũ.
- Form chọn môn (hidden `term_id` + `subject_ids_comma` + checkbox list +
  nút Apply) chuyển vào trong modal; `GsmsGradeSelector` chỉ còn `onApply`
  (collect checkboxes → hidden input → submit GET giữ nguyên route).
- SCSS: xóa block `.o_gsms_subject_selector` (dropdown cũ); gộp style
  modal dùng chung `.o_gsms_modal` (đổi từ `.o_gsms_qa_modal`) cho cả
  `#gsms_qa_modal` lẫn `#gsms_subject_modal`; giữ lại
  `.o_gsms_subject_selector_list`/`.o_gsms_subject_selector_item` trong
  modal body.
- i18n: thêm reference `gsms_class_grades` cho "Close" trong `vi.po`;
  verify qua `get_field_translations('arch_db', langs=['vi_VN'])` —
  "Select subjects"/"Apply"/"Close"/"Grades" đều đã dịch, không MISS.
- Test: thêm `test_grades_page_has_subject_selector_modal` (HttpCase) —
  assert `id="gsms_subject_modal"`, `data-bs-target`, hidden input, danh
  sách môn trên trang grades. Full suite: `0 failed, 0 error(s)`/121 tests.
  Verify served JS: bundle `web.assets_frontend_lazy.min.js` (hash
  `e11f402`) chứa `gsms_subject_modal` + `subject-apply`, không còn
  `subject-selector-toggle`.

## 11. Đề xuất cải tiến — Trang chi tiết lớp: lưới icon 2 cột + header mã lớp/GVCN + fix i18n (2026-08-14)

> **Trạng thái mục này:** Đã triển khai (2026-08-14). Verify: `0 failed,
> 0 error(s)`/113 tests (4 HttpCase mới trong
> `gsms_portal/tests/test_giai_doan_3_grades_portal.py` + sửa 1 assertion
> trong `test_gsms_website.py`).

### Vấn đề 1 — 4 nhãn chức năng vẫn tiếng Anh dù giao diện tiếng Việt

- Người dùng test bằng tài khoản Teacher (giao diện `vi_VN`) báo card
  "Actions" trên trang chi tiết lớp (`gsms_class_detail`) vẫn hiển thị
  "Weekly Schedule"/"Grades"/"Conduct"/"Report Cards" bằng tiếng Anh.
- Đã kiểm tra trực tiếp qua `odoo shell`
  (`view.get_field_translations('arch_db')` trên
  `gsms_portal.gsms_class_detail`): cả 4 term này có bản ghi `vi_VN`
  nhưng **`value` rỗng** — trong khi các term khác cùng view ("No
  student enrolled yet.", "Student ID No.", "Student") đã có bản dịch
  đúng. Xác nhận đây là bug thật, không phải do chọn sai ngôn ngữ.
- Mục 6 của chính tài liệu này (2026-08-13) từng ghi nhận đã sửa **đúng
  4 nhãn này** bằng `update_field_translations()` qua `get_trans_terms()`
  sau khi phát hiện qua báo lỗi thực tế trên mobile — nhưng kiểm tra vừa
  rồi cho thấy bản dịch **không có trong DB dev hiện tại**. Chưa rõ
  nguyên nhân hồi quy (có thể DB dev đã bị khôi phục/cài lại sau thời
  điểm vá thủ công đó, hoặc lần vá trước bỏ sót đúng view này) —
  **không cần điều tra thêm nguyên nhân cũ** vì phần UI này sắp viết lại
  hoàn toàn theo yêu cầu bên dưới. Khi code lại, phải áp dụng lại đúng
  quy trình fix (`get_trans_terms()` + `update_field_translations()`,
  gộp vào `gsms_portal/hooks.py` để không mất khi cài lại môi trường
  mới) cho nội dung mới, và **verify lại bằng
  `get_field_translations()` trước khi báo hoàn thành** — không chỉ tin
  vào `.po`/`-u` như gotcha 5/6 đã cảnh báo.

### Vấn đề 2 — Sắp xếp lại "Actions" thành lưới icon 2 cột

- Hiện tại 4 chức năng hiển thị dạng danh sách dọc (`o_gsms_list_group`/
  `o_gsms_list_item`, mỗi dòng có mũi tên `>`).
- Yêu cầu: đổi thành **lưới 2 cột, nhiều hàng**, mỗi ô là 1 chức năng
  gồm **Icon + tên chức năng** (bỏ mũi tên `>`, cả ô là vùng bấm). Với
  việc gộp thêm ô "Student List" ở Vấn đề 4, lưới này có **5 ô = 2 cột x
  3 hàng** (hàng cuối còn 1 ô lẻ).
- Đề xuất: thêm 2 class CSS mới trong `gsms_theme.scss` —
  `o_gsms_action_grid` (`display:grid; grid-template-columns: repeat(2,
  1fr)`) và `o_gsms_action_tile` (icon phía trên + label, cả thẻ `<a>`
  là vùng bấm) — **chỉ áp dụng cho card "Actions"** trên
  `gsms_class_detail`; các danh sách dạng list khác (Weekly Schedule
  liệt kê buổi, Report Cards liệt kê học bạ...) giữ nguyên
  `o_gsms_list_group` như hiện tại, không đổi.
- Icon (đã xác nhận, giữ nguyên đề xuất ban đầu — Font Awesome có sẵn
  trong theme, không thêm thư viện icon mới): Weekly Schedule →
  `fa-calendar`; Grades → `fa-list-ol`; Conduct → `fa-heart-o`; Report
  Cards → `fa-file-text-o`; Student List (Vấn đề 4) → `fa-users`.
- Giữ nguyên điều kiện hiển thị `can_manage_grades` cho 3 ô
  Grades/Conduct/Report Cards (Student/Parent không thấy, theo đúng
  chốt ở mục 7 tài liệu này). Ô Weekly Schedule và Student List hiển
  thị cho mọi role như hiện tại (không có điều kiện `can_manage_grades`).
- Responsive: 2 cột áp dụng xuyên suốt từ mobile (≥375px theo
  `CLAUDE.md` mục 5) tới desktop — không cần đổi số cột theo breakpoint,
  tránh phức tạp không cần thiết.

### Vấn đề 3 — Header: mã lớp - tên lớp + tên giáo viên chủ nhiệm

- Hiện tại header chỉ hiển thị `klass.name` (vd. "Thêm Sức 1").
- Yêu cầu: dòng 1 = **mã lớp - tên lớp**, dòng 2 = **tên giáo viên chủ
  nhiệm**.
- Mã lớp: tái dùng field có sẵn `gsms.class.ms_lop` (Class Code, tự
  sinh dạng `GX01.KT.26.01` — xem `gsms_class.py`) — **không thêm field
  mới**.
- Giáo viên chủ nhiệm: lấy từ `class_teacher_ids` đã có sẵn, lọc
  `role == 'homeroom'` (field `role` Selection `homeroom`/`assistant`
  trên `gsms.class.teacher`) — tính trong controller (`class_detail()`)
  và truyền thêm biến `homeroom_teacher` vào template (QWeb không hỗ
  trợ lọc bằng lambda tiện lợi như Python) — **không thêm field mới**
  trên model.
- Nếu lớp chưa gán giáo viên chủ nhiệm (`role='homeroom'`) — ẩn dòng 2,
  không hiển thị trống hoặc lỗi.

### Vấn đề 4 — Danh sách Thiếu nhi trở thành 1 ô riêng, điều hướng sang trang riêng

- Hiện tại bảng danh sách học sinh (cột "Mã số Thiếu nhi"/"Thiếu nhi")
  hiển thị **trực tiếp, nhúng sẵn** ngay dưới card "Actions" trên
  `gsms_class_detail` — không phải 1 link điều hướng.
- Yêu cầu (đã xác nhận): đưa vào lưới Actions thành **1 ô "Student
  List"** (icon `fa-users`, cùng kiểu ô với 4 chức năng còn lại — xem
  Vấn đề 2); bấm vào ô này mới điều hướng sang **trang riêng** hiển thị
  đúng bảng đang có hiện tại (cùng 2 cột "Mã số Thiếu nhi"/"Thiếu nhi",
  cùng thông báo trống "Chưa có học sinh nào ghi danh." khi chưa ai ghi
  danh) — không đổi nội dung/bố cục bảng, chỉ đổi chỗ hiển thị.
- Route mới `/gsms/classes/<id>/students` (GET, cùng convention
  `request.update_context(lang=...)`/`search()` như các route khác) —
  render template mới `gsms_class_students`, tái dùng đúng breadcrumb
  pattern hiện có (My Classes / Tên lớp / Student List).
- Bỏ đoạn bảng học sinh hiện đang nhúng trực tiếp trong template
  `gsms_class_detail` (chuyển toàn bộ sang template mới).
- Không thêm điều kiện quyền hạn mới: hiển thị cho mọi role như bảng
  hiện tại đang làm (không gọi `_can_manage_grades()` — Student/Parent
  vẫn xem được danh sách lớp mình/con em, đúng theo `ir.rule` đã có).
- Cùng lưu ý i18n như Vấn đề 1: 3 chuỗi "No student enrolled
  yet."/"Student ID No."/"Student" đã có bản dịch `vi_VN` đúng trên
  view `gsms_class_detail` hiện tại — khi tách sang view mới
  (`gsms_class_students`), `arch_db` là bản ghi độc lập theo từng view
  nên **phải verify lại bản dịch có tự áp dụng đúng không** (không mặc
  định là có), cùng quy trình `get_trans_terms()` +
  `update_field_translations()`/`get_field_translations()` nêu ở Vấn đề
  1.

### Phạm vi thay đổi dự kiến

- `gsms_portal/controllers/gsms_website.py`:
  - `class_detail()`: thêm biến `homeroom_teacher`; bỏ việc truyền
    `students` cho template này (không còn nhúng bảng trực tiếp).
  - Route mới `class_students()` (`/gsms/classes/<id>/students`).
- `gsms_portal/views/gsms_website_templates.xml`:
  - Template `gsms_class_detail`: đổi header + đổi card "Actions" từ
    list sang grid (5 ô), bỏ bảng học sinh nhúng trực tiếp.
  - Template mới `gsms_class_students`: bảng học sinh (chuyển nguyên
    nội dung từ `gsms_class_detail` hiện tại sang).
- `gsms_portal/static/src/scss/gsms_theme.scss` — thêm
  `o_gsms_action_grid`/`o_gsms_action_tile`.
- `gsms_portal/hooks.py` — bổ sung fix i18n cho `gsms_class_detail`
  (nội dung mới) và `gsms_class_students` (view mới) — cùng cơ chế
  `get_trans_terms()`/`update_field_translations()` đã dùng ở mục 6.
- `gsms_portal/i18n/vi.po` — cập nhật nếu có nhãn mới phát sinh (vd.
  "Student List").

### Đã xác nhận với người dùng (2026-08-14)

- Icon ở Vấn đề 2: giữ nguyên đề xuất ban đầu, không đổi.
- Card danh sách học sinh: **không** giữ nhúng trực tiếp như hiện tại —
  chuyển thành 1 ô trong lưới Actions, bấm vào mới điều hướng sang
  trang riêng (xem Vấn đề 4). Không còn câu hỏi mở nào — sẵn sàng code.

### 11.1 Kế hoạch triển khai chi tiết

Đã triển khai theo đúng kế hoạch (2026-08-14). Tóm tắt thay đổi:
- Controller: thêm `homeroom_teacher` vào `class_detail()`, bỏ `students`
  khỏi context; thêm route `class_students()` mới.
- Template `gsms_class_detail`: header mới (`ms_lop - name` + GVCN), card
  Actions đổi sang `o_gsms_action_grid` 5 ô; bỏ bảng học sinh nhúng.
- Template mới `gsms_class_students`: bảng danh sách học sinh, breadcrumb
  đúng pattern.
- SCSS: thêm `o_gsms_class_header`, `o_gsms_action_grid`,
  `o_gsms_action_tile`.
- `hooks.py`: bổ sung `gsms_class_detail` (nội dung mới) và
  `gsms_class_students` vào `_fix_view_terms()`.
- Test: 4 HttpCase mới + sửa 1 assertion cũ (`test_gsms_website.py`).

## 12. Vá lỗ hổng bảo mật — IDOR khi ghi điểm/hạnh kiểm (2026-08-29)

> **Trạng thái mục này:** Đã triển khai (2026-08-29). Verify: `0 failed,
> 0 error(s)` / 321 tests (2 test mới trong
> `gsms_portal/tests/test_giai_doan_3_grades_portal.py`).

Phát hiện qua đợt rà soát bảo mật toàn dự án: route
`POST /gsms/classes/<class_id>/grades/save` và
`POST /gsms/classes/<class_id>/conduct/save`
(`gsms_portal/controllers/gsms_website.py`) resolve `class_id` đúng qua
`ir.rule` (chỉ lớp giáo viên phụ trách), nhưng **`student_id` lấy trực
tiếp từ key dict client gửi qua jsonrpc mà không kiểm tra học sinh đó có
thuộc enrollment active của đúng lớp hay không** — `ir.rule` của
`gsms.grade`/`gsms.conduct` chỉ lọc theo `class_id`, không lọc theo
`student_id`. Hệ quả: một giáo lý viên hợp lệ có thể tự soạn request để
ghi điểm/hạnh kiểm cho học sinh bất kỳ trong hệ thống, kể cả khác lớp
hoặc khác company (vi phạm cách ly multi-tenant).

**Đã sửa**: cả 2 route giờ tính `allowed_student_ids` từ
`klass.enrollment_ids.filtered('active').student_id.ids` và từ chối
(`{'ok': False, 'error': 'forbidden'}`) toàn bộ request nếu có bất kỳ
`student_id` nào không thuộc tập này, trước khi ghi bất kỳ bản ghi nào.
Đã thêm 2 test regression xác nhận: `test_teacher_grades_save_rejects_student_outside_class`,
`test_teacher_conduct_save_rejects_student_outside_class`.
