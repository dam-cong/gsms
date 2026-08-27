# Giai đoạn 4' — Thông báo realtime

> **Trạng thái:** Đã triển khai (chốt phạm vi 2026-08-15) — chi tiết
> triển khai trong các cập nhật dưới đây.
>
> **Cập nhật triển khai (2026-08-15):** Bước 1 + 2 đã xong và verify
> xanh (toàn bộ suite `gsms_core,gsms_portal` 136/136 pass trên DB
> `gsms-dev`). Có 3 lệch so với plan cần ghi nhận:
> 1. `action_send()` chạy toàn bộ thao tác gửi **dưới `sudo()`** — vì env
>    Portal (Teacher) bị base rule `res.partner` chặn đọc ngoài nhánh
>    commercial partner → `guardian_ids` (phụ huynh lớp mình) đọc rỗng làm
>    thiếu recipient, và `message_post`/notification tạo trong env Portal
>    có thể AccessError. Phạm vi KHÔNG dựa vào quyền ORM mà bị chặn riêng
>    bởi `_check_teacher_scope()` nên sudo không mở lỗ hổng.
> 2. `_check_teacher_scope()` móc theo **`create_uid` (người soạn)** thay vì
>    `env.user` (mục 3 nói `self.env.user`) — vì dưới sudo `env.user` là
>    superuser; phải tính phạm vi theo Teacher đã soạn thông báo.
> 3. `create()`/`write()` trên `gsms.notification` ghi lại `partner_ids`
>    dưới `sudo()` (context key `REAPPLY_PARTNER_KEY`) — vì m2m partner_ids
>    ghi trong env Portal có thể bị bỏ lặng lẽ khi user không đọc được
>    partner đích; ghi lại chắc chắn giúp `scope='custom'` luôn lưu đủ
>    người nhận (phạm vi vẫn bị `_check_teacher_scope` chặn lúc gửi).
>    Lưu ý `create()` phải tự normalize dict→list vì Odoo có thể gọi với
>    dict đơn (không chỉ list).
>
> **Cập nhật triển khai (2026-08-15, Bước 3–6 đã xong):** Toàn bộ Bước
> 3–6 triển khai xong, toàn bộ suite **`0 failed, 0 error(s) of 152
> tests`** trên DB `gsms-dev`. Các lệch/ghi nhận bổ sung so với plan:
> 1. `notifications_new` chấp nhận thêm `scope='class'`/`'custom'` từ
>    form Portal (trong plan mục 3 chỉ nhắc class) — `_check_teacher_scope()`
>    chặn Teacher chọn `scope='company'`/`'level'` hoặc lớp ngoài phạm vi.
> 2. Danh sách thông báo `notifications_list`: `scope='custom'` kiểm tra
>    partner hiện tại nằm trong `partner_ids` thật (ngoài đếm
>    `needaction`) — Teacher soạn chỉ thấy thông báo mình gửi.
> 3. Web Push đăng ký qua route JSON riêng (`/gsms/notifications/push/*`)
>    gọi thẳng `mail.push.device` từ env Portal (không sudo — đúng như
>    plan, tránh bind nhầm partner); Service Worker Portal tự viết
>    (`static/src/js/gsms_notification_service_worker.js`), mở URL
>    `/gsms/notifications`.
> 4. **i18n (Bước 6) — đã hoàn tất, verify xanh qua
>    `get_field_translations('arch_db')`**: cập nhật `gsms_core/i18n/vi.po`
>    (+25 msgid notification), `gsms_portal/i18n/vi.po` (+~22 msgid gồm 4
>    chuỗi JS `_t()` trong `gsms_notification.js`), bổ sung
>    `gsms_core/hooks.py` (11 field description + model/menu/action name +
>    4 selection + view terms + VIEW_XMLIDS 3 view) và
>    `gsms_portal/hooks.py` (term mới + VIEW_XMLIDS 4 template), **regenerate
>    lại cả 2 file `.pot`** bằng `odoo i18n export -l pot` (trước đó stale,
>    chưa có ref notification). Đã áp dụng hook thủ công qua `odoo shell`
>    cho DB dev (hook chỉ chạy khi `-i`, không chạy khi `-u`) và verify
>    trực tiếp: field/model/menu/action/selection/arch_db của
>    `view_gsms_notification_*`, `gsms_notifications`,
>    `gsms_notification_detail`, `gsms_notification_new`, `layout` đều có
>    bản dịch vi_VN đúng (riêng breadcrumb separator
>    `<span class="o_gsms_breadcrumb_sep">/</span>` để trống — chỉ là dấu
>    "/", không cần dịch). Lưu ý: `.pot` cũ của `gsms_portal` có 1 msgid
>    tiếng Việt sót lại (`"Chưa có học sinh nào ghi danh."`) — export mới
>    đã tự bỏ (template hiện dùng tiếng Anh "No student enrolled yet.").
>
> **Cập nhật sửa lỗi (2026-08-15):** Phát hiện + sửa 2 vấn đề trên màn
> soạn thông báo Portal:
> 1. **Bug nặng — form `gsms_notification_new` thiếu input loại thông
>    báo** (Người dùng báo "chưa thấy có input Thường/Quan trọng"):
>    - Template chỉ có Title/Content/Recipients — thêm radio
>      `notification_type` (Normal/Important), giữ giá trị khi render lại
>      sau lỗi (Bước 6 bổ sung).
>    - Controller `notifications_create` chưa đọc `notification_type` từ
>      POST (luôn dùng default `normal`) — thêm param + validate
>      `('normal','important')` + đưa vào `vals` (Bước 6 bổ sung).
> 2. **Bug chặn — JS `gsms_notification.js` không load được khiến toàn bộ
>    interaction soạn thông báo/badge/push chết, checkbox chọn người nhận
>    không bao giờ hiện khi chọn "Specific students / parents"**:
>    `import { busService } from '@web/core/bus_service'` — path này
>    **không tồn tại trong Odoo 19** (bus service được đăng ký vào
>    registry `services` dưới tên `bus_service`, file nằm ở
>    `bus/static/src/services/bus_service.js`; `@web/core/bus_service` là
>    path Odoo 16/17). Module ES import fail → cả bundle frontend của
>    gsms_portal không chạy. **Sửa**: bỏ import đó, truy cập qua
>    `this.services['bus_service']` trong Interaction (đã xác minh
>    `Interaction` constructor gán `this.services = env.services` trong
>    `web/static/src/public/interaction.js:125`).
> 3. Radio "Notification Type"/"Recipients" xếp dọc — gói các label vào
>    container `.o_gsms_radio_row` (flex wrap, gap ngang) để **2 option
>    trên 1 hàng** (mobile-first, đủ rộng mới vỡ dòng).
> - Verify: full suite **`0 failed, 0 error(s) of 153 tests`** (thêm test
>   `test_teacher_send_important_notification_via_form` + assert input
>   radio trên GET page); assets bundle frontend load OK (không còn lỗi
>   import), page `/gsms/notifications/new` render đủ `notification_type`/
>   `scope`/`o_gsms_radio_row`/`data-role="partner-group"`.

Tài liệu tham khảo: [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) mục 4/6,
`CLAUDE.md` mục 3.1.

## 1. Cơ chế (đã rà soát Odoo base theo `CLAUDE.md` mục 3.1)

- **Trong-phiên (khi đang mở tab Portal)**: dùng `bus.bus` có sẵn của
  Odoo.
- **Khi đã tắt app/trình duyệt** (yêu cầu mới, xem mục 6): dùng
  **Web Push** (Push API + Service Worker + VAPID) — **tin tốt sau khi
  rà soát**: Odoo 19 Community **đã có sẵn toàn bộ cơ chế này trong
  module lõi `mail`** (không phải tự viết crypto/VAPID từ đầu, không
  cần cài thêm thư viện Python nào — xem mục 6 để biết chi tiết + phần
  cần tự làm thêm cho Portal).
- **Cách tận dụng cả 2 kênh cùng lúc mà không tự viết pipeline gửi
  riêng**: model `gsms.notification` kế thừa `mail.thread`; khi gửi,
  gọi thẳng `self.message_post(partner_ids=..., ...)` — cơ chế notify
  chuẩn của `mail.thread` **tự động** lo cả 2 việc: (a) bắn `bus.bus`
  tới từng partner, (b) gửi Web Push tới thiết bị đã đăng ký của từng
  partner (qua `mail.push.device`, xem mục 6) — không cần tự bắn
  `bus.bus`/tự gọi API webpush thủ công như bản nháp trước. Đây là thay
  đổi lớn nhất so với bản nháp đầu (bản đầu định "không dùng cơ chế
  notify của mail vì Portal không vào được Discuss Inbox" — **đúng** là
  Portal không thấy UI Discuss, nhưng **dữ liệu/cơ chế gửi** của
  `mail.thread` (`mail.message`, `mail.notification`, bus, web push) vẫn
  dùng được bình thường cho `res.partner` của user Portal, chỉ cần tự
  dựng UI hiển thị riêng trong `gsms_portal` — không cần tự viết lại
  toàn bộ đường gửi).
- **ĐIỂM NGHẼN ĐÃ XÁC MINH (2026-08-15)** — Portal users luôn có
  `notif='email'` nên `message_post` chuẩn sẽ KHÔNG gửi web push cho
  họ và còn spam email:
  - DB constraint `CHECK (notification_type = 'email' OR NOT share)`
    (`mail/models/res_users.py:70-71`) + `_compute_notification_type`
    (:76) ép mọi share user (Portal) có `notification_type='email'`.
  - `mail_followers._get_recipient_data` (`mail/models/mail_followers.py:201/240/294`)
    tính `notif = COALESCE(sub_user.notification_type, 'email')` → mọi
    recipient Portal có `notif='email'`.
  - `_notify_thread_by_email` (`mail_thread.py:3371`, filter `r['notif']=='email'`
    ở :3404) tạo `mail.mail` email thật tới mọi `notif='email'` → spam.
  - `_notify_get_recipients_for_extra_notifications`
    (`mail_thread.py:4320-4338`): với `message_type` mặc định của
    `message_post` là `'notification'` (đặt ở :2177), web push chỉ tới
    recipient có `notif='inbox'` (`notif_pids - author_ids -
    notif_pids_notinbox`) → **Portal users sẽ KHÔNG nhận web push**;
    nhánh `message_type in ('comment','whatsapp_message')` mới gửi tới
    tất cả trừ author.
  - **Giải pháp đã xác minh khả thi**: override `_notify_get_recipients`
    trên `gsms.notification` để ép `pdata['notif'] = 'inbox'` cho MỌI
    recipient trước khi thêm vào `recipients_data` (xem mục 2, mục 10
    Bước 1). Khi đó: `_notify_thread_by_inbox` tạo `mail.notification`
    type `'inbox'` cho cả Portal (→ needaction/đã đọc hoạt động), không
    còn `notif='email'` → không spam email, và web push với
    `message_type='notification'` mặc định tới tất cả (vì
    `notif_pids_notinbox` rỗng). Không cần đổi `message_type`.
- **Theo dõi đã đọc/chưa đọc** (yêu cầu mới, xem mục 9 câu hỏi mở về UI):
  tận dụng cơ chế `needaction`/`mail.notification` có sẵn của
  `mail.message` thay vì tự tạo model `gsms.notification.read` riêng —
  mỗi partner nhận thông báo sẽ có 1 `mail.notification` gắn với
  `mail.message` đó; đọc = partner đó không còn nằm trong
  `needaction_partner_ids` của message (Odoo tự có method đánh dấu đã
  đọc, cần xác minh chính xác API khi code — xem ghi chú trong mục 2).
- **Không cần model mới cho "người nhận"** vẫn đúng như bản nháp đầu —
  phạm vi nhận (toàn trường/khối/lớp/nhóm cụ thể) suy ra từ cấu trúc dữ
  liệu sẵn có, `message_post(partner_ids=...)` tự lo phần lưu trữ +
  theo dõi đọc/chưa đọc qua `mail.message`/`mail.notification` có sẵn.
- **Nguồn gửi hiển thị là "Xứ Đoàn"** = `res.company.name` hiện tại, đã
  hiển thị sẵn ở header Portal — không cần field mới.
- **Dependency**: `bus` cần khai rõ trong `depends` của cả 2 manifest
  (hiện chỉ có transitively qua `mail`) — không cần thêm thư viện Python
  nào (xem mục 6, `cryptography` đã có sẵn, không cần `pywebpush`).

## 2. Model nghiệp vụ — `gsms.notification`

- `gsms_core/models/gsms_notification.py`, `_inherit = ['mail.thread']`.
- Field:
  - `title` (Char, required, `tracking=True`).
  - `body` (Html, required).
  - `notification_type` (Selection, required, default `normal`,
    `tracking=True`) — tag mức độ chú ý, hiển thị dạng badge màu (xem
    mục 4/5). **Đã chốt với người dùng — chỉ 2 giá trị, đơn giản**:
    - `normal` = "Thường"
    - `important` = "Quan trọng"
  - `state` (Selection `draft`/`sent`, default `draft`, `tracking=True`)
    — **mới theo yêu cầu người dùng** (mục 9 bản trả lời): soạn trước ở
    trạng thái nháp, xem lại nội dung, rồi mới gửi qua `action_send()`.
    Khoá sửa `title`/`body`/`scope`/`level_id`/`class_id`/`partner_ids`
    sau khi `sent` — tái dùng đúng pattern `write()` override +
    context-key nội bộ (`ALLOW_STATE_WRITE_KEY`) đã dùng ở
    `gsms.report.card` (`docs/giai-doan-3-diem-hoc-ba.md` mục 7) thay vì
    tự nghĩ cơ chế khoá khác.
  - `scope` (Selection `company`/`level`/`class`/`custom` = "Toàn
    trường"/"Khối"/"Lớp"/"Nhóm cụ thể", required, default `company`,
    `tracking=True`) — **thêm giá trị `custom`** so với bản nháp đầu để
    khớp yêu cầu "đến lớp, **nhóm người cụ thể**" (xem câu hỏi mở mục 9
    về đúng cách chọn "nhóm cụ thể").
  - `level_id` (Many2one `gsms.level`) — required khi `scope='level'`.
  - `class_id` (Many2one `gsms.class`) — required khi `scope='class'`.
  - `partner_ids` (Many2many `res.partner`) — dùng khi `scope='custom'`,
    chọn **thẳng qua `res.partner`** (đã xác nhận với người dùng — mục
    9), không qua widget `gsms.teacher`/`gsms.student` trung gian.
  - `company_id` (Many2one `res.company`, default `self.env.company`,
    required, `tracking=True`).
  - `sent_date` (Datetime, readonly) — set khi `action_send()` chạy.
- Constraint (`@api.constrains('scope', 'level_id', 'class_id',
  'partner_ids')`): `scope='level'` bắt buộc `level_id`; `scope='class'`
  bắt buộc `class_id`; `scope='custom'` bắt buộc `partner_ids` không
  rỗng.
- Method `_get_recipient_partners()` — tính `res.partner` cần nhận theo
  `scope` (không lưu cứng ở field riêng, tính ngay lúc gửi):
  - `scope='custom'` → chính `partner_ids`.
  - `scope` khác → xác định tập `gsms.class` liên quan (company: tất cả
    lớp cùng `company_id`; level: lớp có `level_id`; class: chính
    `class_id`), rồi:
    - Giáo lý viên (`classes.class_teacher_ids.teacher_id.user_id.partner_id`)
      — **chỉ tính khi người tạo thông báo là Admin** (super_admin/
      school_admin/cha_xu/truong_xu_doan). **Khi người tạo là chính
      Giáo lý viên, KHÔNG tính thành phần này** — đã xác nhận với người
      dùng (mục 9): giáo lý viên chỉ gửi cho **học sinh + phụ huynh của
      lớp mình**, không gửi cho đồng nghiệp cùng dạy lớp đó.
    - Thiếu nhi: `res.users` có `student_id in classes.enrollment_ids.student_id`
      (search ngược, `gsms.student` không có field xuôi tới user), lấy
      `.partner_id`.
    - Phụ huynh: `classes.enrollment_ids.student_id.guardian_ids`
      (đã là `res.partner` trực tiếp).
  - Tham số hoá bằng 1 biến `is_teacher_composer` (kiểm tra
    `self.create_uid.has_group('gsms_core.group_teacher')` và **không**
    thuộc 1 trong 4 group Admin — 1 user về lý thuyết chỉ thuộc đúng 1
    trong 7 group nên không xung đột) truyền vào logic ở trên.
- Method `action_send()`:
  - Nếu `state != 'draft'` → raise `UserError` (đã gửi rồi, không gửi
    lại).
  - Nếu `scope='class'` và người gọi là Teacher → kiểm tra `class_id`
    nằm trong lớp giáo lý viên đó được giao (xem mục 3) trước khi gửi.
  - `partners = self._get_recipient_partners()`; gọi
    `self.message_post(body=self.body, subject=self.title, partner_ids=partners.ids)`
    — **không** truyền `subtype_xmlid='mail.mt_comment'` (vì sẽ đổi
    `message_type` sang `comment`, phá web push/needaction, xem mục 1);
    giữ `message_type='notification'` mặc định, nhờ override
    `_notify_get_recipients` (mục 2 dưới) mà cả inbox notification lẫn
    web push đều tới đúng recipient Portal.
  - Set `state='sent'`, `sent_date=fields.Datetime.now()`.
- Method override `_notify_get_recipients()` (xác minh 2026-08-15):
  kế thừa toàn bộ logic `super()`, rồi trong vòng lặp trước khi append
  từng `pdata` vào `recipients_data` (khớp cấu trúc `mail_thread.py:4098-4105`),
  ép `pdata['notif'] = 'inbox'` cho mọi recipient (kể cả Portal). Mục
  đích: (a) `_notify_thread_by_inbox` tạo `mail.notification` type
  `'inbox'` cho cả Portal → `needaction`/đọc-chưa đọc hoạt động; (b)
  triệt tiêu `notif='email'` → không gửi email spam qua
  `_notify_thread_by_email`; (c) web push với `message_type='notification'`
  mặc định tới tất cả (`notif_pids_notinbox` rỗng). Lưu ý: bản ghi
  recipient không có `uid` (portal) vẫn giữ `id` partner để
  `_notify_thread_by_inbox` tạo notification.
  - **Store build khi đã ép `inbox` cho Portal — đã xác minh an toàn**:
    `_notify_thread_by_inbox` (`mail_thread.py:3317-3346`) gọi
    `Store(bus_channel=user).add(message.with_user(user), ...)` → chạy
    `mail.message._to_store` (`mail_message.py:1132`): thread record
    (`gsms.notification`) chỉ được đọc qua các field trừu tượng
    `Store.Attr("display_name", sudo=True)`/`Store.Attr("module_icon", ...)`
    (discuss.py:1187-1194) — đọc bằng sudo, không chạm quyền Portal;
    `default_subject` dùng `record.sudo()._message_compute_subject()`
    (mail_message.py:1214); các field còn lại đọc trên `mail.message`
    mà Portal có đọc 1,1,1,1. → Không cần override
    `_notify_thread_by_inbox`; nếu lúc code gặp AccessError bất ngờ thì
    override method này để chỉ tạo notifications + tự `_bus_send` event
    riêng (không build Store) — ghi chú dự phòng, không làm trước.
  - **Ghi chú cần xác minh khi code** (không đoán trước, đánh dấu rõ để
    không quên): tên method/field chính xác của Odoo 19 cho việc đọc
    `needaction_partner_ids`/đánh dấu đã đọc theo từng partner trên 1
    `mail.message` cụ thể (dự kiến `set_message_done` ở
    `mail_message.py:873`, verify khi code) — đọc trực tiếp
    `odoo/addons/mail/models/mail_thread.py`/`mail_message.py` lúc bắt
    tay code, không suy đoán ở bước lập kế hoạch này.

## 3. Permission

- `ir.model.access.csv`: quản lý (super_admin/school_admin/cha_xu/
  truong_xu_doan) full CRUD trên `gsms.notification`.
- **Giáo lý viên: có quyền `create`/`write`/`read` bản ghi do chính
  mình tạo** (yêu cầu mới — Teacher cũng soạn được thông báo), **không**
  có `unlink`. `ir.rule` giới hạn Teacher chỉ thấy/sửa bản ghi
  `create_uid = user` ở trạng thái `draft` (không sửa được thông báo đã
  `sent`, không thấy thông báo do Admin/Teacher khác tạo).
- **Giới hạn phạm vi Teacher được chọn khi gửi** (đã xác nhận với người
  dùng — mục 9): Teacher chỉ được chọn `scope='class'` giới hạn trong
  các lớp mình dạy/chủ nhiệm (`class_teacher_ids.teacher_id.user_id =
  self.env.user`), hoặc `scope='custom'` với `partner_ids` chỉ được
  chọn trong tập **học sinh của lớp mình + phụ huynh của học sinh lớp
  mình** (không gồm chính mình hay đồng nghiệp dạy cùng lớp) — **không**
  cho Teacher chọn `scope='company'` hay `scope='level'`. Check bằng
  code (`_check_teacher_scope()`, cùng tinh thần `_check_is_approver()`
  ở `gsms.report.card`), không chỉ ẩn UI — cả khi validate `class_id`
  lẫn khi validate từng phần tử `partner_ids` nằm đúng trong tập
  học sinh/phụ huynh của lớp đó.
- **Student/Parent: không có quyền trực tiếp trên model** (0,0,0,0) —
  chỉ đọc thông báo của mình qua route Portal riêng dùng `sudo()` (cùng
  tinh thần các `sudo()` khác đã dùng ở Giai đoạn 3').

## 4. Admin (Web Client)

- View/menu chuẩn: `gsms_notification_views.xml`, menu "Notifications".
- Form: `scope` + field tương ứng theo scope (`level_id`/`class_id`/
  `partner_ids`, `invisible`/`required` theo `scope`), `notification_type`
  (widget `badge`/`selection_badge` — tô màu ngay trên form để người
  soạn thấy rõ đang chọn mức nào), `title`, `body` (html widget),
  `statusbar` `state`, nút `action_send` (ẩn khi đã `sent`), chatter
  (hiển thị `mail.message` đã gửi kèm — nhờ vậy Admin xem lại được đúng
  nội dung + audit trail miễn phí).
- Tree/list: cột `notification_type` hiển thị dạng badge màu (tái dùng
  `decoration-*` chuẩn của Odoo list view — `decoration-warning` cho
  `important`, mặc định/trung tính cho `normal`) để Admin lướt danh
  sách vẫn thấy ngay mức độ quan trọng.
- Smart button "Đã đọc: x/y" mở danh sách partner đã/chưa đọc (dựa trên
  `needaction_partner_ids` của `mail.message` được tạo ở `action_send`) —
  đáp ứng yêu cầu "theo dõi ai đã đọc, ai chưa đọc" (mục 9 bản trả lời).

## 5. Portal — `gsms_portal`

### 5.1 Soạn thông báo (Giáo lý viên)

- Route mới `GET/POST /gsms/notifications/new` (`auth='user',
  website=True`) — form chọn lớp mình dạy (giới hạn theo mục 3), nhập
  `title`/`body`, lưu nháp hoặc gửi luôn; dùng lại đúng convention route
  hiện có (`request.update_context(lang=...)`).
- Không có UI Portal cho Admin roles (Admin dùng Web Client như mọi
  model khác).

### 5.2 Xem thông báo (cả 3 role Portal)

- Route mới `GET /gsms/notifications` — Query `gsms.notification` (qua
  `sudo()`) khớp phạm vi hiện tại của user (company luôn thấy + khối/
  lớp đang thuộc về theo đúng vai trò, cùng logic `_get_recipient_partners()`
  nhưng theo chiều ngược) **và** đã từng thật sự nhận (partner của user
  nằm trong `partner_ids` của `mail.message` được tạo lúc gửi — vì
  `scope='custom'` không suy được từ cấu trúc khối/lớp) — sắp xếp theo
  `sent_date desc`, "mới nhất lên đầu" (đúng yêu cầu mục 9 bản trả lời).
- Mở 1 thông báo → đánh dấu đã đọc cho đúng partner hiện tại (method cụ
  thể xác minh khi code, xem ghi chú ở mục 2).
- Mỗi thông báo trong danh sách hiển thị **tag màu theo
  `notification_type`** ngay cạnh tiêu đề (tái dùng đúng pattern
  `o_gsms_badge o_gsms_badge--#{...}` đã dùng cho trạng thái điểm danh/
  học bạ — chỉ thêm modifier class mới cho từng giá trị
  `notification_type` trong `gsms_theme.scss`, không tạo cơ chế badge
  khác) — `important` màu cam nổi bật, `normal` màu trung tính.

### 5.3 Vị trí truy cập — bottom tab bar mobile

- **Thêm tab thứ 5** "Notifications" vào `o_gsms_bottom_tabbar` (yêu
  cầu mới, mục 9 bản trả lời) — **thay đổi quyết định đã chốt ở Giai
  đoạn 3' mục 5** ("Không thêm mục mới vào bottom tab bar mobile (giữ
  nguyên 4 phần tử)") — cần cập nhật lại câu đó ở tài liệu Giai đoạn 3'
  khi triển khai xong Giai đoạn này (ghi chú "đã đổi ở Giai đoạn 4'").
- Layout hiện tại (`gsms_portal.layout`, xem
  `gsms_portal/views/gsms_website_templates.xml`): 2 tab thường (Home,
  My Classes) + FAB "+" nổi giữa (quick-attendance) + 1 tab thường
  (Account) = 4 phần tử. Thêm tab thứ 5 cần bố trí lại thành 2 tab bên
  trái + FAB giữa + 2 tab bên phải (Notifications xen giữa My Classes
  và Account, hoặc đặt cạnh Account) — chi tiết CSS cụ thể để lúc code,
  đây chỉ là ghi chú không phải quyết định chặn.
- Badge số thông báo chưa đọc trên icon tab (dựa trên đếm
  `needaction_partner_ids` chứa partner hiện tại) — **làm ngay ở MVP**
  (đã xác nhận với người dùng — mục 9), không để đợt sau.

## 6. Realtime & Web Push — nghiên cứu Odoo core (2026-08-14)

Đã đọc trực tiếp source Odoo 19 Community (`odoo/addons/mail/`,
`odoo/addons/web/`) theo đúng yêu cầu `CLAUDE.md` mục 3.1 (không đoán
Odoo có sẵn hay không). Kết quả:

- **Đã có sẵn, tận dụng được, không cần cài thêm gì**:
  - `mail/tools/web_push.py` + `mail/tools/jwt.py` — cài đặt đầy đủ
    RFC 8291/8292/8188 (VAPID JWT + mã hoá AES128GCM), dùng thư viện
    `cryptography` **đã có sẵn** trong `requirements.txt` gốc của Odoo
    (không cần cài `pywebpush` hay bất kỳ thư viện webpush nào khác —
    đã kiểm tra `pip show pywebpush` → không có, và không cần).
  - `mail.push.device` (`mail/models/mail_push_device.py`) — model lưu
    thiết bị đã đăng ký nhận push (`endpoint`, `keys` — `p256dh`/`auth`)
    theo `partner_id`; `get_web_push_vapid_public_key()` tự sinh/lưu cặp
    khoá VAPID vào `ir.config_parameter`; `register_devices()`/
    `unregister_devices()`.
  - `mail.push` (`mail/models/mail_push.py`) + cron
    `ir_cron_web_push_notification` — hàng đợi gửi push thực tế.
  - `mail_thread.py`: `_notify_thread_by_web_push`,
    `_web_push_send_notification` — được gọi như 1 phần của pipeline
    notify chuẩn khi `message_post(partner_ids=...)` (xem mục 2, cần
    verify chi tiết khi code).
  - `mail/static/src/service_worker.js` — Service Worker thật, có lắng
    nghe sự kiện `push`/`notificationclick`/`pushsubscriptionchange`
    (khác hẳn `web/static/src/service_worker.js` gốc chỉ cache offline,
    **không** có `push` listener).

- **Rào cản cần tự làm thêm cho Portal** (đây là phần thật sự phát
  sinh công việc, không phải chỉ "bật lên là chạy"):
  - `mail/controllers/webmanifest.py` chỉ nhúng nội dung
    `mail/static/src/service_worker.js` (phần xử lý `push`) vào Service
    Worker khi `request.env.user._is_internal()` — tức **chỉ user nội
    bộ** (`base.group_user`, không phải Portal) mới được phục vụ Service
    Worker có khả năng nhận push, và chỉ trong phạm vi `/odoo` (backend
    webclient). Teacher/Student/Parent (`base.group_portal`) **không**
    được phục vụ nội dung này qua route gốc.
  - JS đăng ký `pushManager.subscribe()` + gọi
    `mail.push.device.register_devices` hiện chỉ nằm trong
    `web/static/src/webclient/web/webclient.js` (bundle
    `web.assets_backend`), **không** có trong `web.assets_frontend`.
  - → Cần tự làm: (1) route riêng trong `gsms_portal` phục vụ Service
    Worker cho phạm vi Portal (vd. serve nội dung
    `mail/static/src/service_worker.js` không điều kiện `_is_internal()`,
    scope theo path Portal), (2) JS mới (`gsms_notification.js`) gọi
    `Notification.requestPermission()` → đăng ký Service Worker →
    `pushManager.subscribe()` với VAPID public key → gọi
    `mail.push.device.register_devices` qua route JSON auth='user'
    (**đã xác minh 2026-08-15**: method `@api.model` public, partner
    lấy từ `self.env.user.partner_id` — gọi thẳng từ env Portal, KHÔNG
    bọc sudo như nháp cũ từng nghi ngờ; xem mục 10 Bước 5).
  - **Yêu cầu hạ tầng**: Web Push **bắt buộc HTTPS** (Push API không
    hoạt động qua HTTP thường, trừ `localhost` lúc dev) — **đã xác nhận
    với người dùng** (mục 9): môi trường production đã có HTTPS/SSL,
    không còn là rủi ro chặn triển khai.
  - Xin quyền thông báo (`Notification.requestPermission()`) là hành
    động cần tương tác người dùng rõ ràng (nút bấm "Bật thông báo"),
    không tự động xin ngay khi vào trang — cần 1 điểm chạm UI riêng
    (đề xuất: trong màn `/gsms/account`).
  - **Đã xác nhận với người dùng**: `notification_type` **không** ảnh
    hưởng hành vi Web Push (không dùng `requireInteraction` hay tuỳ
    biến gì khác ở Service Worker) — chỉ là tag hiển thị trong Admin/
    Portal UI (mục 4/5), giữ payload Web Push đơn giản như mặc định của
    `mail`.

## 7. i18n

- Nhãn mới cho model/field/view/menu Admin + route/template Portal —
  theo đúng quy trình đã rút ra ở Giai đoạn 3' (mục 6/11): cập nhật
  `.po` trước, sau đó **bắt buộc verify bằng
  `get_field_translations('arch_db')`** cho mọi view/template mới —
  không giả định `.po`/`-u` nạp đúng (gotcha 5/6).

## 8. Kiểm thử / DoD

- Model: constraint theo `scope`; `write()` khoá field sau `sent`;
  `_get_recipient_partners()` đúng cho cả 4 giá trị `scope`.
- **Notify override (`gsms.notification`)** (mấu chốt mới, đã xác minh
  kỹ thuật — test trực tiếp): gọi `message_post` từ env Admin →
  assert mọi recipient Portal có đúng 1 `mail.notification` type
  `'inbox'` được tạo (không có `'email'`), `needaction_partner_ids` của
  message chứa đúng partner đó; assert KHÔNG có `mail.mail` email nào
  được tạo cho recipient Portal; assert `mail.push.device` có device
  của recipient (nếu đã đăng ký) nằm trong payload `_web_push` —
  không cần giả lập push thật.
- Permission: Teacher tạo/gửi được thông báo cho đúng lớp mình dạy,
  bị chặn nếu chọn lớp không phải của mình hoặc chọn `scope=company/
  level`; `_get_recipient_partners()` khi Teacher gửi **không** bao gồm
  đồng nghiệp dạy cùng lớp (chỉ học sinh + phụ huynh); Student/Parent
  không có quyền trực tiếp trên model.
- Portal: Teacher soạn + gửi qua `/gsms/notifications/new`; cả 3 role
  xem đúng danh sách thông báo liên quan tới mình qua
  `/gsms/notifications`, sắp xếp mới nhất trước; đánh dấu đã đọc đúng.
- Admin: smart button "Đã đọc: x/y" hiển thị đúng.
- Web Push (**HttpCase** khó test đầy đủ browser thật — ít nhất verify
  route Service Worker/route lấy VAPID key trả đúng nội dung, và
  `register_devices` lưu đúng bản ghi `mail.push.device` khi gọi qua
  route JSON với Portal user — partner bind đúng `self.env.user.partner_id`).
- Đối chiếu DoD G4 ở `PROJECT_OVERVIEW.md` mục 7.

## 9. Đã xác nhận với người dùng (2026-08-14)

1. `scope='custom'` chọn thẳng qua `res.partner` (không qua widget
   `gsms.teacher`/`gsms.student` trung gian).
2. Giáo lý viên chỉ gửi cho **học sinh + phụ huynh của lớp mình** —
   không gửi toàn trường/khối, không gửi cho đồng nghiệp cùng lớp.
3. Badge số chưa đọc trên tab bar — làm ngay ở MVP.
4. Production đã có HTTPS/SSL — Web Push không bị chặn bởi hạ tầng.
5. `notification_type`: gộp chung 1 field, chỉ **2 giá trị đơn giản**
   — "Thường" (`normal`) và "Quan trọng" (`important`) — không có
   `system_upgrade`/`urgent` như đề xuất nháp ban đầu.
6. `notification_type` **không** ảnh hưởng hành vi Web Push — chỉ là
   tag hiển thị trong UI.
7. **Chốt phạm vi triển khai theo mục 10** (2026-08-15) — triển khai
   toàn bộ Bước 1–6.
8. **Chấp nhận bổ sung** (2026-08-15): sau `message_post` trong
   `action_send()`, chủ động `_bus_send('gsms.notification/new', ...)`
   cho từng recipient user — vì event bus chuẩn `mail.message/inbox`
   (kèm store_data) có format dành cho Discuss client, Portal không
   parse được; event riêng để Portal JS nhận và re-fetch badge/list khi
   đang mở tab.

Không còn câu hỏi mở nào — **đã chốt phạm vi triển khai 2026-08-15**;
kế hoạch triển khai chi tiết ở mục 10.

## 10. Kế hoạch triển khai chi tiết

### Context

Đây là giai đoạn lớn nhất từ trước tới nay của Portal (thêm 1 model
nghiệp vụ mới + 2 kênh gửi realtime + 1 tab bar mới), nhưng phần lớn cơ
chế lõi (bus, web push, đã đọc/chưa đọc) đã có sẵn trong module `mail`
— công sức chính nằm ở việc **nối** các cơ chế đó vào Portal (vốn chỉ
dùng `base.group_portal`, chưa từng đụng tới bus/web push trước đây)
và tự dựng toàn bộ UI hiển thị/soạn thông báo trong `gsms_portal`.

Điểm kỹ thuật quan trọng nhất đã được xác minh trước khi viết plan này
(2026-08-15, đọc trực tiếp source Odoo 19): **mọi recipient Portal luôn
mang `notif='email'`** (DB constraint bắt buộc đối với share user), nên
`message_post` chuẩn sẽ gửi email thật cho họ mà KHÔNG gửi được web push
(do `_notify_get_recipients_for_extra_notifications` chỉ chọn
`notif='inbox'` cho message_type='notification'). Do đó `gsms.notification`
**phải** override `_notify_get_recipients` để ép `notif='inbox'` — một
override ngắn (vài dòng) nhưng là mấu chốt bắt buộc, không thể thiếu.

### Phạm vi thay đổi

| File | Thay đổi |
|---|---|
| `gsms_core/__manifest__.py`, `gsms_portal/__manifest__.py` | Thêm `bus` vào `depends` (khai tường minh thay vì transitively qua `mail`). |
| `gsms_core/models/gsms_notification.py` (mới) | Model `gsms.notification` — xem mục 2. |
| `gsms_core/security/ir.model.access.csv`, `ir_rule.xml` | Quyền theo mục 3 (Admin full CRUD; Teacher create/write/read bản ghi của mình; Student/Parent không quyền trực tiếp). |
| `gsms_core/views/gsms_notification_views.xml` (mới) | Admin form/tree/search + menu — xem mục 4. |
| `gsms_core/models/__init__.py`, `views` manifest data list | Đăng ký file mới. |
| `gsms_portal/controllers/gsms_website.py` | Route `notifications_new` (GET/POST soạn — Teacher), `notifications_list` (GET xem — cả 3 role), `notification_mark_read` (đánh dấu đã đọc), route Service Worker Portal, route đăng ký push device. |
| `gsms_portal/views/gsms_website_templates.xml` | Template soạn thông báo, template danh sách/chi tiết thông báo, sửa `gsms_portal.layout` (bottom tab bar 5 mục + badge). |
| `gsms_portal/static/src/js/gsms_notification.js` (mới) | `Interaction` cho soạn/tap-to-read + JS đăng ký Service Worker/Push (`Notification.requestPermission`, `pushManager.subscribe`, gọi `register_devices`). |
| `gsms_portal/static/src/service_worker.js` (mới) | Service Worker riêng cho Portal (mở URL `/gsms/notifications`, không dùng IndexedDB của `mail`). |
| `gsms_portal/static/src/scss/gsms_theme.scss` | CSS bottom tab bar 5 mục + badge số tròn đỏ. |
| `gsms_core/i18n/vi.po`, `gsms_portal/i18n/vi.po`, `gsms_core/hooks.py`, `gsms_portal/hooks.py` | Nhãn mới + fix i18n theo đúng quy trình Giai đoạn 3'. |
| `gsms_core/tests/test_giai_doan_4_notification.py`, `gsms_portal/tests/test_giai_doan_4_notification_portal.py` (mới) | Test — xem mục 8. |

### Các bước triển khai

**Bước 1 — Model + permission (`gsms_core`)**

- Tạo `gsms.notification` đúng field/method ở mục 2. Khi code
  `action_send()`, **đã xác minh chữ ký** `message_post()`:
  `self.message_post(body=..., subject=..., partner_ids=...)` giữ
  `message_type='notification'` mặc định; **bắt buộc** override
  `_notify_get_recipients()` (xem mục 2) ép `notif='inbox'` cho mọi
  recipient — đây là mấu chốt để web push tới Portal, không spam email,
  và needaction hoạt động. Không dùng `subtype_xmlid='mail.mt_comment'`.
- `ir.model.access.csv`/`ir_rule.xml` theo mục 3; `_check_teacher_scope()`
  raise `AccessError` nếu Teacher chọn sai phạm vi.
- Đăng ký `bus` vào `depends` của cả 2 manifest.

**Bước 2 — Admin UI (`gsms_core`)**

- Form/tree/search + menu "Notifications" theo mục 4, smart button
  "Đã đọc: x/y" (đọc `needaction_partner_ids` của `mail.message` gắn
  với bản ghi, method chính xác xác minh ở Bước 1).

**Bước 3 — Portal: soạn + xem thông báo (`gsms_portal`)**

- Route `notifications_new` (GET form chọn lớp mình dạy — chỉ hiện lớp
  Teacher được giao — + `title`/`body`, POST lưu draft hoặc gọi
  `action_send` luôn tuỳ nút bấm).
- Route `notifications_list` (GET, `sudo()` sau khi tự tính phạm vi user
  hiện tại + kiểm tra partner nằm trong người nhận thật của từng
  `mail.message` khi `scope='custom'`), sort `sent_date desc`.
- Route đánh dấu đã đọc khi mở 1 thông báo cụ thể.
- Template mới theo pattern `o_gsms_list_group`/card đã dùng ở Report
  Cards.

**Bước 4 — Bottom tab bar 5 mục + badge (`gsms_portal`)**

- Sửa `gsms_portal.layout`: thêm tab "Notifications" (icon chuông),
  bố trí lại 2 tab trái + FAB + 2 tab phải.
- Badge số chưa đọc: tính trong controller (đếm thông báo còn
  `needaction` cho partner hiện tại), truyền vào `layout` qua context
  chung (cần thêm vào mọi route đang `request.render` với layout này,
  hoặc dùng 1 helper method dùng chung `_get_notification_context()`).
- Cập nhật `docs/giai-doan-3-diem-hoc-ba.md` mục 5: ghi chú quyết định
  "giữ nguyên 4 phần tử" đã bị thay đổi ở Giai đoạn 4'.

**Bước 5 — Web Push + bus realtime cho Portal (`gsms_portal`)**

- **Route Service Worker riêng cho Portal** (serve nội dung
  `mail/static/src/service_worker.js` không điều kiện `_is_internal()`,
  đúng scope path Portal, header `Service-Worker-Allowed` phù hợp).
  Cần đọc kỹ phần `push`/`notificationclick`/`pushsubscriptionchange`
  của `mail/static/src/service_worker.js` để viết SW riêng cho Portal
  (không import hẳn file `mail` vì nó dùng IndexedDB
  `odoo-mail-unread-db` + mở URL `/odoo/...` — không phù hợp Portal;
  mở URL `/gsms/notifications`).
- **VAPID public key + đăng ký thiết bị — đã xác minh Portal gọi được
  trực tiếp qua RPC (JSON-RPC `call_kw`, auth='user'), KHÔNG cần bọc
  sudo**:
  - `mail.push.device.get_web_push_vapid_public_key()`
    (`mail_push_device.py:34`) và `register_devices()`
    (`mail_push_device.py:48`, partner default `self.env.user.partner_id`
    ở :19) đều là `@api.model` public method — `call_kw`/
    `get_public_method` (`service/model.py:70`) không check ACL cho
    method `@api.model` public, và thiết bị được bind vào **chính**
    partner của user Portal gọi (`self.env.user.partner_id`). Bọc sudo
    trong route sẽ bind sai vào OdooBot/partner admin → phải gọi thẳng
    từ env Portal (hoặc từ route với `self.env.user` đúng).
  - Có thể gọi trực tiếp từ JS Portal qua `this.orm.call('mail.push.device', ...)`
    hoặc qua route controller `@http.route(auth='user', type='json')`
    gọi `request.env['mail.push.device'].get_web_push_vapid_public_key()`
    (env request đã là user Portal → partner đúng). Chọn route JSON
    riêng để tránh phụ thuộc service `mail.push.device` bị giới hạn
    theo `ir.model.access.csv` khi gọi tường minh từ client.
- **Đăng ký Service Worker + push**: JS mới `gsms_notification.js`
  (Interaction): xin quyền qua nút rõ ràng ở `/gsms/account`, đăng ký
  SW Portal, `pushManager.subscribe({userVisibleOnly:true, applicationServerKey})`
  (decode VAPID base64url→Uint8Array như `webclient.js:163-191`), gửi
  `register_devices` qua route JSON.
- **bus realtime khi đang mở tab Portal**:
  - `bus_service` đã có trong `web.assets_frontend`
    (`bus/__manifest__.py`) → Portal dùng được
    `busService.subscribe(type, callback)` + `busService.addChannel(channel)`
    (`bus/static/src/services/bus_service.js:182`).
  - Server tự subscribe kênh partner của user qua
    `_build_bus_channel_list` (`bus/models/ir_websocket.py:15`) —
    `res.users._bus_channel()` = `partner_id`
    (`bus/models/res_users.py:10-11`) → gửi `user._bus_send(...)` là
    tới kênh partner đó.
  - Kênh bus tự động tạo bởi `_notify_thread_by_inbox` là
    `mail.message/inbox` (payload `mail.message/inbox` + store_data) —
    format dành cho Discuss client, Portal không cần parse. **Chủ động
    bắn event riêng** cho Portal: trong `action_send()` sau
    `message_post`, gọi `user._bus_send('gsms.notification/new', {...})`
    cho từng recipient user (hoặc partner `._bus_send`) để Portal JS
    nhận và re-fetch số badge/list — không phụ thuộc format Discuss.
    (Verify `res.users._bus_send`/`res.partner` khi code.)

**Bước 6 — i18n**

- Theo đúng quy trình Giai đoạn 3' mục 6/11 — cập nhật `.po`, verify
  bằng `get_field_translations('arch_db')`, bổ sung `hooks.py` nếu cần.

### Kiểm thử

Xem mục 8 (đã liệt kê) — bổ sung cụ thể theo từng bước:
- Bước 1: unit test model (constraint, `write()` khoá field, quyền
  Teacher, `_get_recipient_partners()` loại đúng đồng nghiệp) +
  **test override notify**: `message_post` → recipient Portal nhận
  `mail.notification` type `inbox`, không tạo `mail.mail` email, device
  push (nếu có) nằm trong payload `_web_push`; test store build
  `_notify_thread_by_inbox` chạy được với user Portal (không AccessError).
- Bước 3: `HttpCase` Teacher soạn + gửi, cả 3 role xem đúng danh sách,
  Student/Parent bị chặn soạn.
- Bước 4: kiểm tra badge đúng số, giảm sau khi đọc.
- Bước 5: verify route Service Worker/VAPID key/`register_devices` trả
  đúng dữ liệu với user Portal (partner đúng), test `_bus_send`
  `gsms.notification/new` tới kênh partner (không thể giả lập trình
  duyệt thật trong `HttpCase`, ghi rõ giới hạn này trong test).

### Tiêu chí hoàn thành (DoD)

- Admin tạo/gửi thông báo theo 4 loại `scope`, xem được ai đã đọc.
- Giáo lý viên soạn/gửi được cho đúng học sinh + phụ huynh lớp mình qua
  Portal, bị chặn nếu vượt phạm vi.
- Recipient Portal nhận `mail.notification` type `inbox` (needaction +
  badge đọc-chưa đọc hoạt động), **không** có email `mail.mail` nào gửi
  cho họ (override `_notify_get_recipients` hoạt động đúng).
- Cả 3 role Portal xem danh sách thông báo đúng, mới nhất trước, badge
  chưa đọc đúng số, giảm khi đọc.
- Nhận được cả qua `bus.bus` (đang mở tab) và Web Push (đã tắt tab, đã
  cấp quyền trình duyệt) — verify thủ công trên trình duyệt thật vì
  không giả lập được đầy đủ trong test tự động.
- Toàn bộ test suite pass (`0 failed`), đối chiếu DoD G4 ở
  `PROJECT_OVERVIEW.md` mục 7.
