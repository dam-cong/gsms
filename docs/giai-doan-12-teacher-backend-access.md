# Giai đoạn 12' — Giáo lý viên vào Odoo Web Client backend

> **Trạng thái:** Đã triển khai (2026-08-29)

Tài liệu tham khảo: `CLAUDE.md` mục 2 (Kiến trúc),
[giai-doan-2-auth-portal-diem-danh.md](giai-doan-2-auth-portal-diem-danh.md)
mục 1 (quyết định gốc bị sửa đổi một phần ở giai đoạn này),
`docs/mobile-app.md` mục 8 (phân tích link điều hướng chéo
Backend↔Portal, dùng theo chiều ngược lại ở đây).

## 1. Context

Quyết định 2026-08-11 (giai-doan-2) chốt Giáo lý viên (Teacher) chỉ
dùng Portal (Website Odoo), `group_teacher.implied_ids = base.group_portal`,
không vào được backend Odoo. Sau khi cân nhắc lại nhu cầu thực tế của
Teacher khi dùng máy tính/laptop (nhập điểm nhanh + nhiều thông tin
hơn, xem báo cáo điểm danh tổng quan theo khoảng thời gian tùy chọn,
quản lý được thông tin lớp/thiếu nhi, trải nghiệm màn hình rộng), người
dùng quyết định **đảo ngược quyết định này cho riêng Teacher**: cho
Teacher vào thẳng Odoo Web Client backend, tận dụng list/form view gốc
của Odoo (filter, group by, export, editable list) thay vì tự xây thêm
route/template Portal riêng cho 4 nhu cầu trên.

Phạm vi: **chỉ Teacher**. Student/Parent không đổi, vẫn Portal-only
(`base.group_portal`) theo đúng nguyên tắc gốc.

Quyết định kèm theo:
- Giữ cả 2 kênh cho Teacher — Portal (điện thoại, điểm danh tap-to-save
  nhanh) + Backend (máy tính, thao tác nhiều/hàng loạt).
- Đăng nhập vẫn mặc định vào Portal `/gsms` (không đổi đường đi ở
  `gsms_login.py` — từ 2026-08-31 role `teacher` đổi thành `mobile`, xem
  `docs/giai-doan-10-portal-hoc-sinh-phu-huynh.md` mục 4.1) — không dùng
  User-Agent sniffing để đoán thiết bị. Thêm 1 nút "Open Management
  Interface" trong màn "Cá nhân" (`gsms_account_menu`) trỏ `/odoo`, chỉ
  hiện khi `has_group('base.group_user')`.
- Chấp nhận rủi ro multi-company của `res.partner` (1 guardian có thể
  dùng chung cho học sinh nhiều trường nếu dữ liệu trùng) — không thêm
  ràng buộc kỹ thuật.

## 2. Phạm vi thay đổi

### 2.1 Đổi group

`gsms_core/security/gsms_groups.xml`: `group_teacher.implied_ids` đổi
từ `base.group_portal` → `base.group_user`. Hệ quả tự động: Teacher vào
được `/web`/`/odoo` ngay (Odoo phân quyền theo group, không theo thiết
bị/route); route Portal `auth='user'` hiện có vẫn hoạt động bình thường
cho Internal User.

### 2.2 Menu backend bị giới hạn cho Teacher

Thêm `groups="gsms_core.group_super_admin,gsms_core.group_school_admin,
gsms_core.group_cha_xu,gsms_core.group_truong_xu_doan"` (loại Teacher)
vào 3 menuitem đang mở cho mọi internal user:
- `menu_galilee_teachers` (Teachers — danh sách toàn trường,
  `gsms_menu_views.xml`).
- `menu_galilee_configuration` (Levels/Subjects/Academic Years,
  `gsms_menu_views.xml`) — ẩn cha ẩn luôn 3 menu con.
- `menu_galilee_parents` (**phát hiện khi triển khai, ngoài phạm vi plan
  ban đầu**: menu "Parents" trong `gsms_res_partner_views.xml` mở toàn
  bộ `res.partner` loại `parent` company-wide qua form Contact gốc của
  Odoo — nếu để mở cho Teacher sẽ vô hiệu hóa hoàn toàn phạm vi
  "chỉ guardian lớp mình" ở mục 2.4, nên ẩn theo cùng nguyên tắc).

`menu_galilee_enrollments` giữ nguyên (không giới hạn), theo đúng yêu
cầu người dùng.

Menu Dashboard (`menu_galilee_dashboard`), Website Config
(`menu_galilee_website_config`), Report Cards to Approve
(`menu_galilee_report_cards_pending`) đã bị chặn sẵn từ trước, không
đổi.

**Cần verify thủ công sau khi cài đặt**: instance Odoo có thể có thêm
app khác (Contacts, Calendar, Discuss, Settings...) mặc định mở cho mọi
Internal User. Khi Teacher thành Internal User, cần rà soát trên
môi trường dev/staging thực tế xem có app nào cần ẩn thêm không — việc
này nằm ngoài phạm vi sửa code của `gsms_core`/`gsms_portal`.

### 2.3 Quyền ghi mới trên `gsms.student`

- `ir.model.access.csv`: `access_gsms_student_teacher` đổi
  `perm_write` 0 → 1 (giữ `perm_create=0`).
- `ir_rule.xml`: không cần rule mới — `rule_gsms_student_teacher` sẵn
  có áp dụng cho mọi thao tác.
- View backend: `view_gsms_student_form_teacher`
  (`gsms_student_views.xml`) — view kế thừa `groups=
  "gsms_core.group_teacher"`, đặt `readonly="1"` lên mọi field định
  danh/hồ sơ gốc (`name`, `state`, `mshs`, `company_id`,
  `date_of_birth`, `gender`, `place_of_birth`, `identity_number`, và
  toàn bộ field "Origin Parish"); giữ editable: `address`,
  `health_note`, `special_circumstance_note`. Tab "Guardians": giữ
  `guardian_ids` editable (link/unlink), thêm `options="{'no_create':
  True, 'no_create_edit': True}"` (không tạo `res.partner` mới); trong
  list nhúng: `name`/`relationship`/`is_emergency_contact` readonly,
  thêm cột `email` cạnh `phone` (cả hai editable).
- Model hardening (`gsms_student.py`): override `write()` — nếu user
  chỉ có `group_teacher` (không có group quản lý nào), chặn
  `AccessError` khi `vals` chứa field ngoài `{address, health_note,
  special_circumstance_note, guardian_ids}`. Lý do: `ir.rule`/ACL chỉ
  chặn theo record, view readonly chỉ là rào UI — cần rào ở tầng model
  để không bypass được qua request thô/devtools.

### 2.4 Quyền ghi mới trên `res.partner` (phone/email guardian)

- `ir.model.access.csv`: thêm `access_res_partner_gsms_teacher` (read=1,
  write=1, create=0, unlink=0) cho `group_teacher`.
- `ir_rule.xml`: thêm `rule_gsms_partner_teacher_guardian`, domain
  `[('gsms_student_ids.enrollment_ids.class_id.class_teacher_ids.teacher_id.user_id', '=', user.id)]`.
  `res.partner.gsms_student_ids` (thêm ở Giai đoạn 1', `res_partner.py`)
  là field nghịch đảo thật của `gsms.student.guardian_ids` (cùng bảng
  quan hệ tự sinh `gsms_student_res_partner_rel`).
  Vì Teacher không còn `base.group_portal`, rule mới **không** OR với
  `res_partner_portal_public_rule` của Odoo base (rule đó chỉ áp dụng
  cho `base.group_portal`/`base.group_public`) — rule mới AND với rule
  toàn cục `res_partner_rule` (company-scope) của Odoo base, thu hẹp
  đúng phạm vi "chỉ guardian lớp mình".
- Không thêm view/action riêng cho `res.partner` — tái dùng đúng list
  nhúng "Guardians" đã có sẵn trên form `gsms.student` (mục 2.3), chỉ
  patch field readonly/thêm cột `email` qua view kế thừa.
- Model hardening (`res_partner.py`): override `write()` — nếu user chỉ
  có `group_teacher`, chặn `AccessError` khi `vals` chứa field ngoài
  `{phone, email}` **trừ khi partner đang ghi chính là
  `self.env.user.partner_id`** (Teacher tự sửa hồ sơ mình qua
  `/gsms/account/info` — không phải guardian, không giới hạn field;
  phát hiện qua test `test_account_update_writes_teacher_profile_and_lang`
  bị fail lúc đầu vì thiếu ngoại lệ này).

### 2.4b Phát hiện thêm khi triển khai (ngoài phạm vi thiết kế ban đầu)

- **Menu "Parents"** (`gsms_res_partner_views.xml`, `menu_galilee_parents`)
  mở toàn bộ `res.partner` loại `parent` company-wide qua form Contact
  gốc — không nằm trong 2 menu đã thống nhất ẩn (Teachers/Configuration)
  nhưng phải ẩn theo cùng nguyên tắc, nếu không sẽ vô hiệu hóa hoàn toàn
  phạm vi "chỉ guardian lớp mình" ở ir.rule mục 2.4.
- **`/gsms/messages` hiện thêm kênh Discuss nội bộ "general"**: Teacher
  giờ là Internal User nên tự động là member kênh chung company (hành vi
  gốc của module `mail`) — kênh này lẫn vào danh sách "cuộc trò chuyện"
  của GSMS (vốn chỉ dành cho chat Teacher-Student-Parent-Admin). Đã lọc
  thêm `('channel_type', '!=', 'channel')` ở route `messages_list`
  (`gsms_website.py`) — GSMS chỉ tự tạo kênh loại `chat`/`group`, không
  bao giờ tạo loại `channel`, nên lọc này không ảnh hưởng tính năng chat
  hiện có, chỉ loại kênh broadcast nội bộ kiểu "general".
- **View kế thừa giới hạn theo group cho `ir.ui.view` phải dùng
  `mode="primary"`**: đặt `group_ids` trực tiếp trên 1 view có
  `inherit_id` (mode mặc định `extension`) bị Odoo chặn cứng
  (`ValidationError` "Inherited view cannot have 'Groups' defined on the
  record..." — `_check_groups()` trong `ir_ui_view.py`). Phải thêm
  `<field name="mode">primary</field>` (biến view thành 1 view gốc độc
  lập, không merge patch vào view cha) + `priority` thấp hơn view mặc
  định để Odoo ưu tiên chọn đúng view này cho user thuộc `group_teacher`.
- **Bug phát hiện 2026-08-30 khi đăng nhập thật (đã sửa)**: `ir.rule`
  `rule_gsms_partner_teacher_guardian` (mục 2.4) mặc định (không khai
  `perm_read`/`perm_write`/...) áp domain "guardian lớp mình" lên **cả
  READ lẫn WRITE**. Hậu quả: mở form `gsms.student` bất kỳ (chatter/
  "Người theo dõi" cần đọc `res.partner` của tác giả message/follower —
  vd. OdooBot, School Admin đã tạo record — không chỉ guardian/chính
  Teacher) bị chặn ngay bởi `AccessError` trên `res.partner`. Bộ test
  HttpCase ở mục 3 không bắt được vì chỉ `GET /web`/các route portal
  kiểm tra status code, không mở form `gsms.student` thật kèm chatter
  như trình duyệt thật. **Lần sửa đầu (thêm OR `user.partner_id`) chưa
  đúng gốc** — chỉ giải quyết được self, vẫn chặn đọc partner của người
  khác (vẫn lỗi khi mở form có chatter). **Sửa đúng**: rule này chỉ nên
  giới hạn **WRITE**, không giới hạn **READ** — thêm
  `<field name="perm_read">0</field>` (+ `perm_create`/`perm_unlink` =0
  cho rõ ý, dù ACL đã chặn create/unlink) vào rule, giữ domain
  `['|', ('id', '=', user.partner_id.id), ('gsms_student_ids...user_id', '=', user.id)]`
  chỉ áp cho write — Teacher (Internal User) đọc `res.partner` tự do
  trong company giống các role quản lý khác (Cha xứ/Trưởng xứ đoàn vốn
  không có rule giới hạn đọc trên model này), còn ghi vẫn chỉ giới hạn
  ở chính mình + guardian lớp mình. Verify bằng `odoo shell` (đọc được
  partner của chính mình VÀ của người khác/admin; ghi vào partner không
  liên quan vẫn bị chặn) + sửa test trong `test_giai_doan_1_core.py`:
  giữ `test_teacher_can_read_own_partner`, đổi
  `test_teacher_cannot_read_unrelated_partner` thành
  `test_teacher_can_read_unrelated_partner` (đọc được, đúng hành vi
  mới) và thêm `test_teacher_cannot_write_unrelated_partner`. Đã chạy
  lại toàn suite: `0 failed, 0 error(s) of 335 tests`.
- **Tên field đổi trong Odoo 19**: `ir.ui.view`/`ir.ui.menu` dùng
  `group_ids` (không phải `groups`/`groups_id` như style cũ hay đoán
  theo tên XML attribute `groups=`) — chỉ menuitem mới có xử lý đặc biệt
  cho attribute XML `groups="..."` (tự map sang field thật), còn
  `<record model="ir.ui.view">`/`<field name="...">` phải khớp đúng tên
  field Python.
- **`group_teacher.implied_ids` phải dùng lệnh thay thế `(6, 0, [...])`,
  không dùng `(4, ref(...))`**: vì đây là UPDATE giá trị đã tồn tại (từ
  `base.group_portal` sang `base.group_user`), lệnh `(4, ...)` chỉ THÊM
  phần tử mới mà không xóa `base.group_portal` cũ — khiến Teacher đồng
  thời thuộc 2 category độc quyền User/Portal, Odoo chặn ngay khi nạp
  `gsms_groups.xml` với lỗi rõ ràng (đã xác minh qua chạy test thật, xem
  mục 3). Không cần migration script cho việc này — quan hệ
  `implied_ids` không lưu trực tiếp theo user, đổi 1 lần trong module
  data là đủ, không có dữ liệu cũ nào cần dọn ở cấp user.

### 2.5 Đăng nhập & điều hướng

`gsms_portal/controllers/gsms_login.py`: không đổi — từ 2026-08-31
`role=mobile` (thay cho `role=teacher`, xem mục 1 ở trên) vẫn redirect
`/gsms`. Từng thêm nút "Open Management Interface" (`href="/odoo"`,
`t-if="request.env.user.has_group('base.group_user')"`) vào template
`gsms_account_menu` (`gsms_website_templates.xml`), giữa "Feedback &
Suggestions" và "Log out". Chuỗi nguồn tiếng Anh + bản dịch
`i18n/vi.po` ("Chuyển sang giao diện quản lý").
> **Cập nhật 2026-08-31 (yêu cầu người dùng):** đã **xóa bỏ** nút này khỏi
> hub Account `/gsms/account`. Teacher/Admin có `base.group_user` vẫn vào
> backend được bằng cách truy cập trực tiếp `/odoo` bằng URL (không cần
> nút). Verified: `0 failed, 0 error(s) of 333 tests`.

## 3. Kiểm thử

- `gsms_core/tests/test_giai_doan_1_core.py` (`TestGiaiDoan1Rbac`):
  - Sửa `test_teacher_student_parent_get_portal_not_internal_user` →
    tách thành `test_student_parent_get_portal_not_internal_user`
    (Student/Parent, không đổi) + `test_teacher_gets_internal_user_not_portal`
    (Teacher, đảo ngược kỳ vọng).
  - Mới: quyền ghi `gsms.student` (field cho phép/field chặn/học sinh
    lớp khác), link/unlink guardian, quyền ghi `res.partner`
    (phone+email cho phép/field khác chặn/guardian lớp khác chặn),
    regression role quản lý vẫn full quyền, menu Teachers/Configuration/
    Parents bị ẩn còn Enrollments vẫn mở.
  - Bổ sung 2026-08-30 (fix bug rule `res.partner` giới hạn nhầm cả
    READ — xem mục 2.4b): `test_teacher_can_read_own_partner`,
    `test_teacher_can_read_unrelated_partner`,
    `test_teacher_cannot_write_unrelated_partner`.
- `gsms_portal/tests/test_gsms_website.py`:
  - Sửa `test_teacher_login_redirects_to_my_not_backend` → tách thành
    `test_teacher_role_login_still_redirects_to_gsms_portal` (hành vi
    Portal không đổi) + `test_teacher_can_access_backend_directly`
    (Teacher vào thẳng `/web` thành công, không còn bị đẩy ra `/my`).
- Chạy lại toàn bộ suite theo lệnh ở `CLAUDE.md` mục 7 trước khi báo
  hoàn thành, xác nhận không có regression ở test Portal hiện có
  (attendance/grade/conduct/report-card).

## 4. DoD

- [x] Toàn bộ test cũ + mới pass qua `--test-enable`: **0 failed, 0
      error(s) of 335 tests** (`gsms_core` 255, `gsms_portal` 154 — có
      trùng lặp giữa 2 bộ đếm module do tag chung, tổng thực tế in ra
      335; cập nhật 2026-08-30 sau khi thêm 3 test regression ở mục 3).
- [x] Xác nhận trên chính DB dev thật (không chỉ test): tài khoản
      Teacher có sẵn (`giaovien`) sau khi `-u gsms_core,gsms_portal` có
      `res.users.share = false` (Internal User thật, không còn Portal)
      — verify qua SQL trực tiếp, không suy đoán.
- [x] Đăng nhập thử bằng trình duyệt thật với tài khoản Teacher
      (`giaovien`, 2026-08-30) — phát hiện bug `AccessError` trên
      `res.partner` khi mở form `gsms.student` (chatter cần đọc partner
      ngoài phạm vi guardian/chính Teacher), do HttpCase ở mục 3 không
      mở form thật kèm chatter như trình duyệt (xem mục 2.4b). Đã sửa
      `ir_rule.xml` (giới hạn WRITE, không giới hạn READ), verify lại
      qua `odoo shell` + test suite. Còn lại: người dùng tự xác nhận
      thêm bằng mắt đúng menu/field/nút "Open Management Interface"
      hiển thị đúng chỗ, và mở lại form học sinh không còn báo lỗi.
- [x] Rà soát app khác đã cài trên instance: chỉ 3 module
      `application=True` — `gsms_core` (Galilee), `mail` (Discuss),
      `website`. Discuss/Website là app chuẩn mọi Internal User (kể cả
      Admin hiện tại) đã thấy sẵn — không có app nhạy cảm nào khác
      (không có Kế toán/Nhân sự/Bán hàng...) cần ẩn thêm cho Teacher.
- [x] Cập nhật trạng thái file này thành "Đã triển khai".
