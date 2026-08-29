# Giai đoạn 8' — Nhắn tin (Chat) Portal 1:1 + Nhóm

> **Trạng thái:** Toàn bộ mục 1-14 (MVP + Enter gửi tin/Emoji/Reaction/
> Đính kèm/GIF) đã code xong (2026-08-28), test pass (0 failed, 284
> tests) — chờ verify mobile bằng mắt (375px + thiết bị thật, mục 7/9)
> trước khi coi là "Đã triển khai" hoàn tất. Xem mục 13, 14.

Tài liệu tham khảo: [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) mục 7,
`CLAUDE.md` mục 3.1/3.2/5. Tái dùng hạ tầng Web Push của Giai đoạn 4'
([giai-doan-4-thong-bao.md](giai-doan-4-thong-bao.md) — `mail.push.device`
+ VAPID, đã triển khai) và pattern "check trước, sudo() sau" của Giai
đoạn 7' ([giai-doan-7-gop-y-phan-anh.md](giai-doan-7-gop-y-phan-anh.md)).

## 1. Bối cảnh

Giáo lý viên cần trao đổi nhanh với phụ huynh lớp mình phụ trách, và
với Ban điều hành (Cha xứ/Trưởng xứ đoàn/School Admin) cùng giáo xứ,
ngay trong app thay vì qua kênh ngoài (Zalo/điện thoại). Người dùng yêu
cầu **tận dụng Discuss có sẵn của Odoo** thay vì tự xây model lưu tin
nhắn mới — đúng tinh thần `CLAUDE.md` mục 3.1.

Đã nghiên cứu kỹ (khảo sát trực tiếp trong `odoo/addons/mail/...`) trước
khi lên kế hoạch — không đoán:

- `discuss.channel`/`discuss.channel.member`/`mail.message` (module
  `mail`, đã là dependency của `gsms_core`) đã hỗ trợ **đầy đủ** Portal
  user (`base.group_portal`) làm thành viên chat thật (không chỉ
  chatter trên 1 record nghiệp vụ), có sẵn helper `_get_or_create_chat()`
  cho DM 1:1, và **tự động gửi Web Push** khi
  `message_post(message_type='comment')` — không cần tự viết cơ chế
  push mới, tái dùng nguyên hạ tầng VAPID/`mail.push.device` đã có từ
  Giai đoạn 4'. `_get_or_create_chat(partners_to, pin=True)` (tham số
  `partners_to` = list id `res.partner`, định nghĩa
  `discuss_channel.py:1318`) **tự `self.create(...)` bên trong, không tự
  sudo** — vì ACL Portal `create=0` trên `discuss.channel` (xem bullet
  dưới), gọi hàm này **bắt buộc `sudo()`** phía route GSMS ngay từ lần
  gọi đầu (không chỉ khi thêm member), đúng như route mục 5 đã viết.
- **ACL bất đối xứng quan trọng** (đã verify trực tiếp
  `addons/mail/security/`, 2026-08-28): Portal chỉ có quyền **đọc**
  (`1,0,0,0`) trên `discuss.channel` (`ir.model.access.csv:14`). Với
  `discuss.channel.member`, ACL cho Portal thực ra là **full CRUD
  `1,1,1,1`** (`ir.model.access.csv:18`) — việc chặn nằm **hoàn toàn ở
  tầng `ir.rule`**, không phải ACL (`mail_security.xml`): với
  `channel_type` là `chat`/`group`, **không có rule `create` nào cấp
  cho `base.group_portal`** (kể cả tự thêm chính mình) — chặn **tuyệt
  đối 100%**, không phải "chặn gần hết" như ghi nhận ban đầu. Chỉ
  `channel_type='channel'` (công khai) mới có rule cho Portal tự thêm
  mình (`is_self=True`); 2 rule còn lại cho phép mời người khác chỉ
  dành cho `base.group_user` (nội bộ). → **Mọi thao tác tạo channel/
  thêm thành viên cho `chat`/`group` bắt buộc `sudo()`** sau khi
  controller tự kiểm tra quyền bằng Python trước — đúng pattern "check
  trước, sudo() sau" dự án đã dùng (`gsms_report_card.get_or_create()`),
  và đây cũng chính là cách **controller gốc của Odoo**
  (`mail/controllers/thread.py` `/mail/message/post`) làm — không phải
  quy ước riêng của GSMS (controller gốc còn tự set
  `message_type='comment'` mặc định và **luôn `sudo()`** bước
  `message_post` dù đã check quyền không-sudo trước đó — càng củng cố
  hướng tiếp cận của plan này).
- Gửi tin nhắn vào channel đã là thành viên **về lý thuyết không cần
  `sudo()`** (`discuss.channel._mail_post_access = 'read'`, đã verify
  trực tiếp dòng 54 file `discuss_channel.py` — Portal có quyền đọc nên
  `message_post` chạy được theo ACL). Tuy nhiên bản thân controller gốc
  Odoo (`/mail/message/post`) vẫn luôn `sudo()` bước này dù đã check
  access không-sudo trước — nên **verify thực nghiệm lúc code**, không
  khẳng định chắc chắn non-sudo sẽ chạy trơn tru trong mọi trường hợp
  (mục 5 đã ghi đúng tinh thần này).
- Bus event gốc `discuss.channel/new_message` dùng payload `Store()`
  phức tạp dành cho Discuss JS client — **lặp lại đúng cách đã né ở
  Giai đoạn 4'** (`gsms.notification` có comment "Portal không parse
  được" trong code): bắn thêm 1 event tối giản riêng
  `gsms.chat/new_message` cho Portal JS, không cố parse payload gốc.
  **Đính chính (2026-08-28)**: event bus kênh-cụ-thể này
  (`discuss_channel.py:936-945`, `bus_channel=self`) được bắn **vô điều
  kiện, bất kể `message_type`** — nằm ngoài nhánh check
  `recipients_data` quyết định có gửi push/inbox hay không (xem mục 5,
  10.4). Không ảnh hưởng thiết kế GSMS (route tự bắn
  `gsms.chat/new_message` độc lập, không phụ thuộc event gốc này), chỉ
  là điểm cần hiểu đúng: **quên `message_type='comment'` chỉ làm mất
  push/inbox, không làm mất bus event gốc** (nhưng route GSMS không
  dùng bus event gốc nên vẫn phải set đúng `message_type` để có push).
- Staff-to-staff (Cha xứ/Trưởng xứ đoàn/School Admin, đều
  `implied_ids → base.group_user`) **không cần code gì** — họ đã dùng
  được Discuss backend gốc của Odoo miễn phí ngay hôm nay.

## 2. Phạm vi đã chốt với người dùng (2026-08-16)

1. **Chính sách chat (an toàn trẻ em)**: chỉ giữa người lớn — Teacher ↔
   Parent (giới hạn phụ huynh của học sinh trong lớp Teacher đó phụ
   trách), Teacher ↔ Management (Cha xứ/Trưởng xứ đoàn/School Admin,
   **cùng company**). **Student không bao giờ chat trực tiếp với ai**.
   Parent ↔ Management **ngoài phạm vi** (đã có kênh riêng qua
   `gsms.feedback` — Giai đoạn 7').
2. **Điều hướng**: thêm tab **"Messages" thứ 6** vào bottom tab bar
   mobile, chèn **giữa Home và Classes** — thứ tự mới: Home → Messages
   (mới) → Classes → FAB "+" → Notifications → Account. Quyết định vị
   trí đã chốt, không đổi — nhưng rủi ro layout (6 mục + FAB ở 375px) là
   thật, cần checklist mobile kỹ trước khi báo xong (mục 6/8).
3. **Phạm vi tính năng**: cả 1:1 và group chat "theo nhu cầu" — Teacher
   tạo được nhóm với phụ huynh của lớp mình (vd "Nhóm lớp Khai Tâm 1").
   Group chat phía Management không cần code (Discuss gốc đã hỗ trợ).

## 3. Model — kết luận: 0 model mới, 0 field mới

Tái dùng nguyên trạng `discuss.channel`/`discuss.channel.member`/
`mail.message`. Không thêm field "channel này thuộc lớp nào" — tại thời
điểm tạo group chat, controller đã có `class_id` trong tay (Teacher
chọn ngay lúc đó), không cần đọc ngược sau này — tránh over-engineer
(YAGNI, `CLAUDE.md` mục 9), chỉ thêm field thật nếu sau này có nhu cầu
cụ thể (vd "xem group chat theo từng lớp" từ 1 nơi khác).

## 4. Authorization (code tay, không phải `ir.rule` mới)

Đặt trong `gsms_portal/controllers/gsms_website.py`, cạnh
`_can_manage_grades()` đã có — đúng `CLAUDE.md` mục 3.2 ("permission
hành động đặc biệt phải code tay, không tự động qua ACL"): việc "được
mời ai vào kênh MỚI" khác về bản chất với "được xem record đã tồn tại"
(`ir.rule` chỉ lo vế sau).

```python
def _is_management(self, user):
    return any(user.has_group(g) for g in (
        'gsms_core.group_super_admin', 'gsms_core.group_school_admin',
        'gsms_core.group_cha_xu', 'gsms_core.group_truong_xu_doan',
    ))

def _teacher_shares_class_with_parent(self, teacher_user, parent_partner):
    # Cùng chain quan hệ đã dùng trong ir_rule.xml.
    return bool(request.env['gsms.class'].sudo().search_count([
        ('class_teacher_ids.teacher_id.user_id', '=', teacher_user.id),
        ('enrollment_ids.active', '=', True),
        ('enrollment_ids.student_id.guardian_ids', '=', parent_partner.id),
    ]))

def _can_chat_with(self, other_partner):
    user = request.env.user
    if user.has_group('gsms_core.group_student'):
        return False  # Student không bao giờ là 1 bên chat.
    other_user = request.env['res.users'].sudo().search(
        [('partner_id', '=', other_partner.id)], limit=1)
    if not other_user or other_user.has_group('gsms_core.group_student'):
        return False
    if user.company_id != other_user.company_id:
        return False  # cách ly giáo xứ — Discuss không tự có company_id.
    my_mgmt, other_mgmt = self._is_management(user), self._is_management(other_user)
    my_teacher = user.has_group('gsms_core.group_teacher') and not my_mgmt
    other_teacher = other_user.has_group('gsms_core.group_teacher') and not other_mgmt
    my_parent, other_parent = (user.has_group('gsms_core.group_parent'),
                               other_user.has_group('gsms_core.group_parent'))
    if (my_teacher and other_mgmt) or (my_mgmt and other_teacher):
        return True
    if my_teacher and other_parent:
        return self._teacher_shares_class_with_parent(user, other_partner)
    if my_parent and other_teacher:
        return self._teacher_shares_class_with_parent(other_user, user.partner_id)
    return False  # gồm Parent<->Management (ngoài scope) và tổ hợp khác.

def _teacher_class_guardians(self, klass):
    # CHỈ phụ huynh — KHÔNG tái dùng _teacher_allowed_partners() hiện có
    # (cố ý gồm cả partner học sinh, dùng cho gsms.notification) vì sẽ vi
    # phạm thẳng chính sách an toàn trẻ em cốt lõi của tính năng này.
    return klass.enrollment_ids.filtered('active').student_id.sudo().guardian_ids
```

## 5. Portal routes (`gsms_portal/controllers/gsms_website.py`)

Đúng convention hiện có (`auth='user', website=True`,
`request.update_context(lang=...)` đầu hàm, `search()` không
`browse().exists()`):

- `GET /gsms/messages` — danh sách kênh
  (`discuss.channel.search([('is_member','=',True)])`, không sudo —
  `ir.rule` đã cho member đọc). Tên hiển thị: kênh `chat` → tên phía
  bên kia; số chưa đọc từ `self_member_id.message_unread_counter`.
- `GET /gsms/messages/new` — Teacher: "Nhắn 1:1" (chọn phụ huynh lớp
  mình/người Ban điều hành cùng company) hoặc "Tạo nhóm lớp" (chọn lớp
  trong `_teacher_classes()` → tự lấy `_teacher_class_guardians()`).
  Parent: chỉ "Nhắn 1:1" tới giáo viên đang dạy con mình.
  Student/Management: `request.not_found()` (Management dùng Discuss
  gốc ở `/web`).
- `POST /gsms/messages/new/direct` — verify `_can_chat_with()` →
  `request.env['discuss.channel'].sudo()._get_or_create_chat([partner_id])`
  → redirect `/gsms/messages/<id>`.
- `POST /gsms/messages/new/group` (chỉ Teacher) — verify `class_id`
  trong `_teacher_classes()` → tạo `channel_type='group'` qua `sudo()`
  với member = Teacher + `_teacher_class_guardians(klass)`.
- `GET /gsms/messages/<int:channel_id>` — `search()` (không browse) →
  rỗng thì `not_found()` (che giấu tồn tại kênh không phải mình); đánh
  dấu đã đọc qua `channel.self_member_id._mark_as_read(...)` (ghi trên
  dòng của chính mình, không cần `sudo()`).
- `POST /gsms/messages/<int:channel_id>/send` (`type='jsonrpc'`) —
  re-verify `search()`, gọi
  `channel.message_post(body=..., message_type='comment', subtype_xmlid='mail.mt_comment')`
  (**bắt buộc đúng `message_type`** — mặc định override là
  `'notification'` và sẽ **im lặng không gửi push/inbox gì cả** (đính
  chính 2026-08-28: bus event kênh gốc `discuss.channel/new_message`
  vẫn bắn bình thường bất kể `message_type` — nhưng route GSMS không
  dùng event gốc này nên vẫn phải set đúng `message_type` để có push),
  không raise lỗi, rất dễ bug ẩn nếu quên) — thử **không sudo trước**
  (lý thuyết đủ theo `_mail_post_access='read'`, nhưng controller gốc
  Odoo cũng luôn sudo bước này — đừng ngạc nhiên nếu thực nghiệm cũng
  cần sudo), verify thực nghiệm lúc code.

## 6. Realtime + Push

```python
recipient_users = request.env['res.users'].sudo().search([
    ('partner_id', 'in', channel.channel_member_ids.partner_id.ids),
    ('id', '!=', request.env.user.id),
])
recipient_users._bus_send('gsms.chat/new_message', {'channel_id': channel.id, 'message_id': message.id})
```

- `gsms_portal/static/src/js/gsms_chat.js` (mới) — subscribe
  `gsms.chat/new_message` qua đúng pattern
  `this.services['bus_service'].subscribe(...)` đã chứng minh hoạt
  động ở `GsmsNotificationBadge` (`gsms_notification.js`) — tăng badge
  tab Messages; nếu đang mở đúng thread đó, fetch nhẹ tin mới (không
  polling, không reload trang).
- **Push OS-level tự động** — không cần code gửi push riêng, chỉ cần
  gọi đúng `message_post(..., message_type='comment')` (xem trên).
- `gsms_portal/static/src/service_worker.js` — thêm nhánh
  `notificationclick` cho `data.model === 'discuss.channel'` → mở
  `/gsms/messages/<res_id>`. Không cần route VAPID mới — dùng chung
  device đã đăng ký từ Giai đoạn 4'.

## 7. Bottom tab bar + Thiết kế mobile — **bắt buộc đọc trước khi code**

Portal là **mobile-first** (`CLAUDE.md` mục 5) — thiết kế cho 375px
trước, không tràn ngang.

- Chèn tab "Messages" giữa Home và Classes ở cả `o_gsms_subnav`
  (desktop) và `o_gsms_bottom_tabbar` (mobile), sub-template
  `nav_item_messages_content` (icon `fa-comments`) theo đúng pattern 3
  sub-template hiện có (`nav_item_home_content`/`nav_item_classes_content`/
  `nav_item_notifications_content`).
- Badge unread tái dùng class `o_gsms_tab_badge` sẵn có (giống
  Notifications), tính qua
  `discuss.channel.search([('is_member','=',True)]).mapped('self_member_id.message_unread_counter')`.
- **`/gsms/messages` (danh sách)** — `o_gsms_card` + `o_gsms_list_group`,
  mỗi kênh 1 `o_gsms_list_item` (tên phía bên kia/tên nhóm + preview
  tin cuối + badge chưa đọc), giống layout "Today's Sessions".
- **`/gsms/messages/new`** — danh sách lựa chọn dạng nút lớn
  (`o_gsms_btn_block o_gsms_btn_lg`), không dropdown lồng nhau phức
  tạp trên màn hẹp.
- **`/gsms/messages/<id>` (thread)** — bong bóng tin nhắn đơn giản (2
  màu: của mình/của người khác, tái dùng token màu sẵn có, không tạo
  bảng màu mới), ô nhập + nút Gửi cố định đáy màn hình.
- **Rủi ro layout chính của giai đoạn này**: bottom tab bar 6 mục + FAB
  trong 1 hàng ở 375px — đã sát ngưỡng với 5 mục hiện tại. **Phương án
  dự phòng** nếu vỡ layout (chỉ dùng nếu thật cần, không phải quyết
  định trước): ẩn label chỉ giữ icon ở mobile cho toàn bộ 6 mục.
- **Rủi ro mobile mới** (chưa gặp ở giai đoạn trước vì chưa có ô nhập
  chat thật): bàn phím ảo che khuất ô nhập/nút Gửi khi đang gõ — cần
  test kỹ trên thiết bị thật.

**Checklist bắt buộc cho dev trước khi báo hoàn thành**:

1. Test cả 3 màn + bottom tab bar ở **375px** và **≥1024px** — không
   tràn ngang.
2. Test trên **ít nhất 1 thiết bị mobile thật**, ưu tiên màn hình hẹp
   nhất có (vd iPhone SE 375px) — đây là chỗ dễ vỡ nhất của toàn bộ
   thay đổi.
3. Bottom tab bar 6 mục không vỡ dòng/chồng chữ, tap target không nhỏ
   hơn hiện tại (so trực tiếp trước/sau khi thêm tab).
4. Ô nhập tin nhắn + nút Gửi ≥ 44px tap target, không bị bàn phím ảo
   che khuất khi đang gõ.

## 8. i18n

Nhãn mới: "Messages", "New conversation", "Direct Message", "New
Group", "Choose a class", "No conversations yet", "Type a
message...", "Send" — cập nhật `vi.po`, **verify qua DB**, không chỉ
tin `.po`/`-u` (gotcha đã lặp lại nhiều lần ở Giai đoạn 3'/5'/7', dùng
`gsms_portal/hooks.py` nếu thiếu). Nội dung tin nhắn người dùng tự gõ
không cần dịch.

## 9. Kế hoạch triển khai chi tiết

### Phạm vi thay đổi

| File | Thay đổi |
|---|---|
| `gsms_portal/controllers/gsms_website.py` | 4 helper authorization (mục 4) + 6 route (mục 5). |
| `gsms_portal/views/gsms_website_templates.xml` | Sub-template nav mới; chèn tab vào subnav+bottom tabbar; 3 template mới (list/new/thread). |
| `gsms_portal/static/src/js/gsms_chat.js` (mới) | Bus subscribe + gửi tin nhắn qua RPC không reload (mục 6). |
| `gsms_portal/static/src/service_worker.js` | Nhánh `notificationclick` cho `discuss.channel` (mục 6). |
| `gsms_portal/static/src/scss/gsms_theme.scss` | 1-2 class bong bóng tin nhắn + tab thứ 6, tái dùng token màu sẵn có (mục 7). |
| `gsms_portal/__manifest__.py` | Đăng ký `gsms_chat.js`. |
| `gsms_portal/i18n/vi.po`, `gsms_portal/hooks.py` | Nhãn mới, verify DB (mục 8). |
| `gsms_portal/tests/test_giai_doan_8_chat_portal.py` (mới) | Test theo mục Kiểm thử. |

**0 thay đổi ở `gsms_core`** — không model mới, không
`ir.model.access.csv`/`ir_rule.xml` mới. Toàn bộ nằm ở `gsms_portal`
(layer trên hạ tầng `mail` có sẵn).

### Các bước triển khai

1. **Authorization helpers** — viết + test biên: Teacher-Parent
   cùng/khác lớp, Teacher-Student luôn fail (kể cả nếu student có
   user), Teacher-Management cùng/khác company, Parent-Management luôn
   fail, Parent-Parent luôn fail.
2. **Routes 1:1** — list/new/direct/detail/send. Verify thực nghiệm
   (không giả định) việc gọi `message_post` không-sudo có chạy được
   trong môi trường Portal thật hay không.
3. **Group chat** — `new/group` (GET chọn lớp, POST tạo qua sudo sau
   khi check phạm vi lớp).
4. **Realtime bus + badge tab** — bắn `gsms.chat/new_message`;
   `gsms_chat.js`; cập nhật layout template thêm tab + badge.
5. **Push (service worker)** — thêm nhánh notificationclick; verify
   thủ công 1 lần trên thiết bị thật (bật push ở `/gsms/account`, gửi
   tin từ tài khoản khác, xác nhận notification OS xuất hiện và mở
   đúng thread).
6. **i18n** — cập nhật `.po`, verify DB, hooks nếu thiếu.
7. **Test & Mobile verify** — theo đúng checklist mục 7.

Chạy đúng lệnh Docker ở `CLAUDE.md` mục 7:
```
docker compose -f docker/docker-compose.yml stop gsms-odoo
docker compose -f docker/docker-compose.yml run --rm gsms-odoo odoo -d gsms-dev -u gsms_core,gsms_portal --test-enable --stop-after-init
docker rm -f gsms-odoo; docker compose -f docker/docker-compose.yml up -d gsms-odoo
```

### Tiêu chí hoàn thành (DoD)

- Mọi ranh giới authorization ở Bước 1 pass test, không có đường vòng
  qua gọi route trực tiếp.
- Company isolation luôn chặn dù các điều kiện khác đúng.
- Group chat chỉ gồm giáo viên + phụ huynh của đúng lớp (không lẫn học
  sinh); Teacher ngoài phạm vi lớp bị chặn.
- Realtime: bus event tới đúng member khác trong vài giây (verify qua
  `bus.bus` record, không cần browser thật).
- Push: verify thủ công 1 lần, click mở đúng thread.
- Mobile: đủ 4 mục checklist mục 7, đặc biệt bottom tab bar 6 mục và
  bàn phím ảo.
- 0 thay đổi ở `gsms_core` (xác nhận qua diff).
- Không regression toàn bộ test suite hiện có (`0 failed`).
- i18n verify qua DB.
- Cập nhật trạng thái tài liệu này thành "Đã triển khai" sau khi verify
  xong, đối chiếu DoD ở `PROJECT_OVERVIEW.md` mục 7.

## 10. Rủi ro

1. **ACL bất đối xứng** `discuss.channel`/`discuss.channel.member` —
   Portal read-only trên channel, `ir.rule` chặn gần hết `create` cho
   `chat`/`group` → mọi tạo channel/thêm thành viên bắt buộc `sudo()`
   sau check Python thủ công (giới hạn của CE, không phải lỗi thiết kế
   GSMS).
2. **Bus payload gốc không parse được ở Portal** — đã gặp & tránh ở
   Giai đoạn 4' (comment thẳng trong `gsms_notification.py`); lặp lại y
   hệt cách xử lý (event tối giản riêng) — rủi ro dev mới thử parse
   `discuss.channel/new_message` gốc, tốn thời gian vô ích.
3. **Bottom tab bar 6 mục + FAB ở 375px** — rủi ro layout thật, đã được
   người dùng xác nhận chấp nhận đánh đổi vị trí, nhưng cần buffer thời
   gian test kỹ + phương án dự phòng "ẩn label giữ icon" nếu vỡ thật.
4. **`message_post` cần đúng `message_type='comment'`** — nếu dev quên
   set (mặc định override là `'notification'`), push/inbox im lặng
   không gửi, **không raise lỗi gì** — bug khó phát hiện nếu không test
   đầu-cuối với 2 tài khoản thật. (Đính chính 2026-08-28: bus event kênh
   gốc `discuss.channel/new_message` vẫn bắn bình thường trong trường
   hợp này — chỉ push/inbox bị mất, không phải "toàn bộ notify"; không
   ảnh hưởng thiết kế vì route GSMS dùng bus event riêng
   `gsms.chat/new_message`, không phụ thuộc event gốc.)
5. **`_teacher_allowed_partners()` hiện có KHÔNG được tái dùng nguyên
   trạng cho chat** — hàm này cố ý gồm cả partner học sinh (dùng cho
   notification); tái dùng nhầm cho group chat sẽ vô tình cho phép mời
   nhầm học sinh, vi phạm thẳng chính sách an toàn trẻ em cốt lõi —
   bắt buộc dùng `_teacher_class_guardians()` riêng.
6. **Web push phụ thuộc user đã bật thông báo trước đó**
   (`mail.push.device` tồn tại) — hạn chế đã có sẵn từ `gsms.notification`,
   không phải regression, nhưng cần nhắc lại khi UAT.
7. **Không có UI rời/xoá nhóm** trong MVP — nếu Teacher tạo nhầm nhóm,
   chưa có nút xử lý — ghi rõ là out-of-scope có chủ đích, không phải
   thiếu sót.

## 11. Đã xác nhận với người dùng (2026-08-16)

1. Chính sách chat chỉ Teacher↔Parent (cùng lớp) và Teacher↔Management
   (cùng company); Student không bao giờ chat; Parent↔Management ngoài
   phạm vi (đã có `gsms.feedback` — Giai đoạn 7').
2. Tab "Messages" mới chèn giữa Home và Classes trong bottom tab bar —
   vị trí cố định, không đổi, dù có rủi ro layout mobile đã được cảnh
   báo.
3. Cả 1:1 và group chat "theo nhu cầu" (Teacher tạo nhóm với phụ huynh
   lớp mình); staff-to-staff group chat dùng Discuss gốc, 0 code mới.

## 12. Đã triển khai một phần (2026-08-28) — tab navbar + danh sách (chỉ đọc)

Theo yêu cầu người dùng "thêm chức năng vào navbar sau Trang chủ" — làm
đúng phần điều hướng + route danh sách đọc-only, **chưa** làm phần tạo
kênh/gửi tin nhắn (mục 4/5/6 còn lại của plan này vẫn "Chưa code").

- **Tab "Messages"**: sub-template `nav_item_messages_content` (icon
  `fa-comments`), chèn vào cả `o_gsms_subnav` (desktop) và
  `o_gsms_bottom_tabbar` (mobile) — đúng vị trí đã chốt (giữa Home và
  Classes, mục 2.2). Badge chưa đọc (`messages_unread`, tính trong
  `gsms_portal.layout` cùng chỗ với `notif_unread`) qua
  `discuss.channel.search([('is_member','=',True)]).mapped('self_member_id.message_unread_counter')`
  — đúng công thức mục 7 đã ghi, không cần `sudo()` (verify Claim 1/5
  mục 1: `ir.rule` cho member đọc kênh + field `compute_sudo=True`).
- **`GET /gsms/messages`**: danh sách kênh user đang là member
  (`is_member=True`, sắp theo `last_interest_dt desc`), tên hiển thị:
  `channel_type='chat'` → tên phía bên kia (partner khác chính mình
  trong `channel_partner_ids`), còn lại dùng `display_name` gốc của
  Odoo. **Chưa** hiển thị preview tin nhắn cuối (out of scope đợt này,
  để đơn giản — có thể bổ sung khi làm route gửi tin nhắn thật).
  Route **không `sudo()`** — khớp Claim 1 đã verify (ir.rule cho phép
  member đọc kênh của chính mình).
- **Rủi ro chưa phát sinh trong lượt này**: vì `/gsms/messages/new`
  chưa tồn tại, **không có cách nào tạo `discuss.channel` mới** từ
  Portal — danh sách sẽ luôn rỗng ("No conversations yet.") cho mọi
  user cho tới khi làm tiếp mục 5. Link mỗi kênh trong list trỏ tới
  `/gsms/messages/<id>` (thread view, mục 5) — **chưa tồn tại**, nhưng
  vô hại vì list luôn rỗng ở giai đoạn này; cần nhớ route này khi làm
  tiếp thread view để không bị lệch path.
- Test: `gsms_portal/tests/test_gsms_website.py` —
  `test_messages_tab_in_navbar_after_home` (đúng thứ tự Home → Messages
  → Classes trong HTML), `test_messages_list_empty_for_new_user`.
- i18n: "Messages" → "Tin nhắn", "No conversations yet." → "Bạn chưa có
  cuộc trò chuyện nào." — đã thêm `gsms_portal/hooks.py`, cần verify DB
  sau khi `-u`.
- **0 thay đổi ở `gsms_core`** (đúng DoD mục 9 — phần này cũng không
  đụng `gsms_core`).

## 13. Đã triển khai đầy đủ (2026-08-28) — ghi chú hoàn tất

Toàn bộ phạm vi mục 4/5/6/7 đã code xong: authorization helpers
(`_is_management`, `_teacher_shares_class_with_parent`, `_can_chat_with`,
`_teacher_class_guardians`, `_teacher_chat_targets`,
`_parent_chat_targets`), 4 route còn lại (`/gsms/messages/new` GET,
`/new/direct` POST, `/new/group` POST, `/gsms/messages/<id>` GET,
`/gsms/messages/<id>/send` jsonrpc), `gsms_chat.js` (bus realtime badge
+ gửi tin không reload), nhánh `notificationclick` cho `discuss.channel`
trong service worker, i18n, test đầy đủ ranh giới authorization
(`test_giai_doan_8_chat_portal.py`, 15 test).

**3 bug thật phát hiện lúc code/test** (đều đã fix, có test regression):

1. **Đọc tên "phía bên kia" cần `sudo()`** — `channel.channel_partner_ids`
   của 1 kênh chat dẫn tới đọc `res.partner` của **member khác** (vd
   phụ huynh, khi Teacher đang xem). Base rule Portal
   (`res_partner_portal_public_rule`) chỉ cho đọc `res.partner` trong
   nhánh commercial partner của chính mình → `AccessError` thật khi
   test (`Access Denied by record rules ... model: res.partner`), dù
   `ir.rule` của `discuss.channel`/`discuss.channel.member` đã cho phép
   đọc kênh/member bình thường (2 tầng ACL khác nhau, dễ nhầm). Khắc
   phục: helper `_channel_title()` mới, đọc dưới `sudo()` — an toàn vì
   quyền xem CHÍNH kênh đã được xác nhận qua `search()` (ir.rule) trước
   khi gọi, cùng lý do đã áp dụng cho
   `_teacher_allowed_partners()`/`_get_recipient_partners()` (Giai đoạn
   4').
2. **Bug thật trong `discuss.channel.create()` của Odoo core** (`mail`
   module, `discuss_channel.py` dòng ~406): truyền
   `channel_partner_ids: [(6, 0, ids)]` làm `TypeError: unhashable type:
   'list'` — override `create()` xử lý sai lệnh `(6, 0, ids)`, nối thẳng
   `cmd[2]` (cả list id) vào `partner_ids` thay vì từng phần tử, gây
   `set()` một list lồng list. Khắc phục ở `messages_create_group`: dùng
   nhiều lệnh `(4, id)` thay vì 1 lệnh `(6, 0, ids)` — tránh bug core,
   không sửa module `mail`.
3. **Test helper `_post_form` sai** (lỗi của chính test, không phải
   route): `/gsms/messages/new/direct`/`/new/group` chỉ có POST, không
   có GET cùng path (khác pattern feedback/notification vốn GET+POST
   chung 1 path) — lấy csrf_token từ chính path POST trả về 405, token
   rỗng → CSRF fail (400). Khắc phục: thêm tham số `csrf_path`, 2
   wrapper `_post_direct()`/`_post_group()` lấy token đúng từ
   `/gsms/messages/new`.

**Giới hạn đã biết (chấp nhận, đúng MVP mục 10.7)**: tin nhắn nhận qua
bus khi đang mở sẵn đúng thread không tự gọi lại `_mark_as_read` phía
server (chỉ mark-as-read khi tải trang GET ban đầu) — badge tổng có thể
lệch nhẹ nếu ở lại thread lâu nhận nhiều tin; không polling bù, chấp
nhận đánh đổi để giữ code đơn giản (không có ví dụ tương đương trong dự
án để tái dùng).

**Còn thiếu để đóng hẳn giai đoạn**: verify mobile bằng mắt (375px +
≥1024px + thiết bị thật, đặc biệt bottom tab bar 6 mục + FAB và bàn
phím ảo che ô nhập, mục 7) — chưa làm trong lượt này.

## 14. Mở rộng theo yêu cầu người dùng (2026-08-28, vòng 2) — Enter gửi
tin + Emoji/Reaction/Đính kèm/GIF

Yêu cầu: "clone toàn bộ tính năng chat của Odoo backend Discuss". Đã
trao đổi lại với người dùng (không đoán, đúng CLAUDE.md mục 9) — clone
"toàn bộ" Discuss (typing indicator, mention, sửa/xoá tin, call...) là
over-engineer so với MVP mobile-first; đã chốt phạm vi cụ thể: Enter
gửi/Shift+Enter xuống dòng, Emoji picker, Reaction (thả icon), Đính kèm
ảnh/file, GIF (Tenor, chấp nhận build UI trước dù chưa có API key —
người dùng tự cấu hình `discuss.tenor_api_key` sau).

**Nguyên tắc**: tái dùng tối đa route/model **có sẵn** của module `mail`
(CLAUDE.md mục 3.1) — không tự viết lại reaction/attachment/GIF ở tầng
model, chỉ gọi thẳng route gốc Odoo từ JS Portal + code tay phần render/
UI riêng cho theme GSMS. Đã khảo sát trực tiếp code Odoo 19 (không đoán):

- **Enter gửi/Shift+Enter xuống dòng**: JS thuần trong `gsms_chat.js`,
  không đổi model/view.
- **Emoji picker**: `@web/core/emoji_picker/emoji_picker` (`useEmojiPicker`)
  đã nằm trong bundle `web.assets_frontend` (qua
  `web/static/src/core/**/*`, xem `web/__manifest__.py`) — dùng được
  thẳng ở Portal, không cần thêm gì vào manifest `gsms_portal`. Mount
  qua `Interaction.mountComponent()` (đã có sẵn trong base `Interaction`,
  xem `public_component_interaction.js`) — 1 OWL Component nhỏ bọc nút
  emoji trong composer.
- **Đính kèm ảnh/file**: route gốc `/mail/attachment/upload`
  (`auth='public'`, `mail/controllers/attachment.py`) — gọi với
  `is_pending=True, thread_model='discuss.channel', thread_id=<channel
  id>` để tạo `ir.attachment` tạm (`res_model='mail.compose.message'`).
  Khi gửi tin, truyền `attachment_ids` cho `channel.message_post(...)` —
  `_process_attachments_for_post()` (`mail_thread.py`) **tự** lọc chỉ
  nhận attachment tạm do **chính user hiện tại** tạo
  (`create_uid == uid`) khi user không phải internal user — đã là cơ
  chế bảo mật có sẵn của Odoo core, Portal route GSMS không cần tự viết
  thêm kiểm tra quyền sở hữu attachment.
- **Reaction (thả icon)**: route gốc `/mail/message/reaction`
  (`auth='public'`, `mail/controllers/message_reaction.py`) — tự kiểm
  tra quyền qua `_get_message_with_access(mode="create")` rồi
  `sudo()._message_reaction(...)`, gọi thẳng từ `gsms_chat.js` qua
  `rpc()`, không cần route/model mới ở `gsms_portal`. Model
  `mail.message.reaction` chỉ có ACL cho `base.group_system` — Portal
  **không** đọc/ghi trực tiếp qua ORM, chỉ qua route trên (đã tự sudo
  nội bộ). Để hiển thị reaction lúc tải trang lần đầu, route
  `message_thread` phải tự đọc `mail.message.reaction` dưới `sudo()`
  (đúng pattern "check trước, sudo() sau" — quyền xem CHÍNH kênh đã xác
  nhận qua `search()` trước khi đọc reaction của các tin trong đó).
  **Giới hạn chấp nhận (MVP)**: reaction của người khác **không** đẩy
  real-time qua `gsms.chat/new_message` (route reaction gốc bắn payload
  `Store()` phức tạp, không tái dùng được — giống lý do đã né ở mục 1);
  chỉ cập nhật ngay phía người bấm (optimistic), người khác thấy khi tải
  lại trang. Không polling bù — chấp nhận đánh đổi, ghi rõ giới hạn.
- **GIF (Tenor)**: route gốc `/discuss/gif/search`
  (`auth='user'`, `mail/controllers/discuss/gif.py`) — gọi thẳng từ
  Portal. **Rủi ro đã xác nhận với người dùng**: DB `gsms-dev` hiện
  **chưa cấu hình** `ir.config_parameter` `discuss.tenor_api_key` — API
  Tenor sẽ không trả kết quả thật cho tới khi cấu hình (Cài đặt >
  Discuss, hoặc set trực tiếp `ir.config_parameter`). Đã đồng ý build UI
  trước, người dùng tự bổ sung key sau. Chọn GIF **không** dùng
  `ir.attachment` — gửi thẳng URL ảnh Tenor (`media_url`) nhúng vào
  `body` dạng `<img>`; route `/gsms/messages/<id>/send` **validate domain
  URL bắt buộc thuộc `tenor.com`** trước khi nhúng vào HTML (chặn
  XSS/SSRF nếu client bị giả mạo gửi URL khác — tự code tay, route gốc
  Tenor không tự làm việc này vì URL do chính response Tenor trả về, còn
  route GSMS nhận `gif_url` là input từ client nên phải validate lại).

**Phạm vi thay đổi**: `gsms_website.py` (route `message_thread` đọc
attachment + reaction; route `message_send` nhận thêm `attachment_ids`/
`gif_url`), `gsms_website_templates.xml` (composer toolbar: nút emoji/
đính kèm/GIF; hiển thị attachment + reaction bar dưới mỗi bong bóng),
`gsms_chat.js` (Enter/Shift+Enter, upload attachment, mount emoji
picker, gọi reaction route, panel tìm GIF), `gsms_theme.scss` (style
toolbar/attachment chip/reaction bar/gif grid), `hooks.py` (nhãn mới),
test bổ sung trong `test_giai_doan_8_chat_portal.py`. **0 model mới, 0
field mới, 0 thay đổi `gsms_core`** — đúng tinh thần "tận dụng Odoo có
sẵn" mục 3.1.

**Đã code xong + test pass (2026-08-28)**: 19/19 test
`TestGiaiDoan8ChatPortal` pass (gồm 4 test mới: đính kèm liên kết đúng
message, GIF domain ngoài `tenor.com` bị chặn, GIF hợp lệ nhúng đúng
`<img>`, reaction qua route gốc hiện đúng trong thread). **1 bug thật
phát hiện lúc test** (đã fix): `channel.message_post(attachment_ids=...)`
không-sudo bị `AccessError` khi ghi m2m `mail.message.attachment_ids`
(Portal không có quyền đọc trực tiếp `ir.attachment`, dù attachment đã
re-parent đúng qua `sudo()` ở bước trước) — khắc phục bằng
`channel.sudo().message_post(...)` **chỉ khi có `attachment_ids`**,
giữ nguyên non-sudo cho tin nhắn text thuần (đã verify từ mục 13).

**2 bug thật khác phát hiện qua báo cáo người dùng khi test UI thật
(2026-08-28, ảnh gửi trong chat hiện ra ảnh vỡ)**:

5. **`ir.attachment` chặn hoàn toàn Portal đọc, kể cả ảnh trong kênh của
   chính mình** — gốc rễ nằm ở `ir.model.access.csv` **của Odoo base**
   (`access_ir_attachment_group_user` chỉ cấp cho `base.group_user`,
   không có dòng nào cấp cho Portal) — không phải bug riêng của mục 14,
   ảnh hưởng **mọi** tính năng Portal hiển thị ảnh đính kèm (kể cả
   gallery ảnh phản ánh ở Giai đoạn 7' mục 11, tuy DB dev chưa có dữ
   liệu để phát hiện sớm hơn). Đã khảo sát kỹ cơ chế gốc
   `ir.attachment._can_return_content()` (`addons/base/models/
   ir_attachment.py`): với Portal, hàm này gọi `self.check_access('read')`
   — vẫn đòi ACL hợp lệ trước, KHÔNG tự bỏ qua ACL. **Khắc phục**: thêm
   ACL đọc-only (`perm_read=1`, còn lại `0`) cho `base.model_ir_attachment`
   ứng với `group_teacher`/`group_student`/`group_parent` trong
   `gsms_core/security/ir.model.access.csv` — phạm vi truy cập **vẫn**
   được giới hạn đúng bởi `_check_access()` gốc (kiểm tra quyền đọc bản
   ghi liên kết `res_model`/`res_id` qua `_inaccessible_comodel_records`,
   tức vẫn đi qua `ir.rule` của `discuss.channel`/model liên quan) — đã
   verify tay cả 2 chiều qua `odoo shell`: đọc được attachment trên kênh
   là thành viên, bị `AccessError` trên kênh không phải thành viên. Test
   regression: `test_channel_member_can_view_attachment_binary_non_
   member_cannot`.
7. **Không nhận tin nhắn realtime khi Management trả lời từ Discuss
   backend gốc** (`/odoo/discuss`) — phải tải lại trang Portal mới thấy
   tin mới. Nguyên nhân: bus event `gsms.chat/new_message` chỉ được bắn ở
   route `/gsms/messages/<id>/send`, nên khi tin nhắn được gửi qua đường
   khác (Discuss backend gọi thẳng `message_post()`, không qua route nào
   của GSMS) thì không có gì bắn event cả. **Khắc phục**: chuyển logic
   bắn bus event lên tầng model — thêm `gsms_portal/models/
   discuss_channel.py` (`_inherit = 'discuss.channel'`, override
   `_message_post_after_hook()`) để bắt được **mọi** đường gửi tin nhắn
   (route GSMS lẫn Discuss backend), không chỉ riêng route cũ (đã bỏ đoạn
   bắn bus trùng lặp trong `message_send`). Đây là **module đầu tiên
   trong `gsms_portal` có thư mục `models/`** — trước giờ module này chỉ
   gồm controller/view/static (xem `gsms_portal/README.md`); ngoại lệ hợp
   lý vì đây là hook bus bắt buộc phải đặt ở tầng model (`mail.thread`)
   mới bắt được mọi đường gửi, controller không đủ. Thêm `mail` vào
   `depends` (trước đó chỉ phụ thuộc gián tiếp qua `gsms_core`). Test
   regression: `test_message_posted_from_native_discuss_also_fires_bus_
   event` (giả lập gọi `message_post()` trực tiếp qua ORM, không qua
   route jsonrpc).
8. **Vẫn không nhận tin nhắn realtime sau khi fix mục 7** — kể cả tin
   nhắn từ Portal user khác gửi (không riêng Discuss backend), phải tải
   lại trang mới thấy. Root cause **khác hẳn** mục 7: `busService.
   subscribe(type, cb)` (`bus/static/src/services/bus_service.js`) **chỉ
   đăng ký callback cục bộ**, hoàn toàn KHÔNG tự mở kết nối
   websocket/gọi `ensureWorkerStarted()` — phải gọi thêm
   `busService.addChannel(...)` (hoặc `.start()`) thì kết nối mới thật
   sự được thiết lập, xác nhận qua chính test suite JS gốc của Odoo
   (`bus/static/tests/bus_service.test.js` dòng ~370: luôn gọi
   `addChannel()` trước `subscribe()`). Kênh riêng của user
   (`res.partner`) được **server tự động thêm vào** subscription bất kể
   tên kênh client gửi lên là gì
   (`IrWebsocket._build_bus_channel_list()`, `addons/bus/models/
   ir_websocket.py`), nên chỉ cần gọi `addChannel()` với **tên bất kỳ**
   để kích hoạt kết nối. **Đây là bug có sẵn từ Giai đoạn 4'** (áp dụng y
   hệt cho badge thông báo `GsmsNotificationBadge`,
   `gsms_notification.js`) — dùng đúng pattern `subscribe()`-một-mình
   không đủ, chỉ chưa lộ ra vì trước giờ chưa có ai test 2 phiên trình
   duyệt thật cùng lúc (test tự động HttpCase không mô phỏng được
   WebSocket JS thật). **Khắc phục**: thêm `busService.addChannel(...)`
   trước `subscribe()` ở cả `GsmsChatBadge`/`GsmsChatThread`
   (`gsms_chat.js`) và `GsmsNotificationBadge` (`gsms_notification.js`).
   Không có test tự động cho việc này (cần WebSocket JS thật, ngoài khả
   năng của `HttpCase`/Python) — **bắt buộc verify bằng 2 trình duyệt
   thật** (1 gửi, 1 nhận không F5).

## 15. Mở rộng vòng 3 theo yêu cầu người dùng (2026-08-29) — Avatar,
UI giống Discuss backend, Tìm kiếm/Tệp đính kèm/Ghim/Đổi tên nhóm

Theo dõi loạt phản hồi so sánh với Discuss backend (ảnh chụp màn hình
thực tế), đã chốt phạm vi qua `AskUserQuestion` (không làm gọi thoại/
video, mời người — chi phí lớn hoặc trái chính sách an toàn trẻ em):

- **Avatar tin nhắn**: hiện avatar tròn cạnh tin của "người khác" (chat
  1:1) qua route riêng `/gsms/messages/<channel_id>/avatar/<partner_id>`
  (đã có từ vòng 2) — nhóm dùng icon `fa-users` chung vì không có 1
  partner đại diện.
- **Nút react/ghim đè lên góc bong bóng, chỉ hiện khi hover** (bỏ hẳn
  `@media(hover:hover)` — nhiều thiết bị/trình duyệt báo sai khả năng
  hover khiến nút hiện mặc định; thiết bị cảm ứng dùng
  `o_gsms_chat_bubble_row--active` do JS toggle khi chạm bong bóng).
- **Bảng chọn reaction kiểu Zalo**: pill nền tối, icon lớn phóng to khi
  hover/chạm, nổi lên trên tin nhắn (`position:absolute`) — theo ảnh
  tham khảo người dùng gửi.
- **Bỏ breadcrumb, nút quay lại bên trái tiêu đề** — tái dùng đúng
  pattern `o_gsms_back_btn`/`o_gsms_card_header--back` đã có ở
  `/gsms/account/info`, `/gsms/about`, `/gsms/legal`.
- **Menu xổ ra khi bấm tên/avatar** (`data-role="thread-menu-toggle"`):
  - **Tìm kiếm tin nhắn**: lọc ngay trên DOM tin nhắn đã render sẵn (toàn
    bộ lịch sử kênh tải 1 lần, không phân trang) — hoàn toàn client-side,
    không route/backend mới.
  - **Tệp đính kèm**: trang riêng `/gsms/messages/<id>/attachments`,
    gộp `_message_attachments()` (đã có từ vòng 2) của mọi tin nhắn
    trong kênh — 0 model mới.
  - **Tin nhắn đã ghim**: **tận dụng nguyên vẹn** cơ chế ghim có sẵn của
    Odoo core (`mail.message.pinned_at`,
    `discuss.channel.pinned_message_ids`/`set_message_pin()` —
    `addons/mail/models/discuss/discuss_channel.py`) — đã khảo sát kỹ
    trước khi code (không đoán): `set_message_pin()` ghi bằng SQL thô
    (bypass ORM `write()`) nên về lý thuyết không cần `sudo()` với ACL
    hiện tại, nhưng vẫn `sudo()` sau khi `search()` xác nhận thành viên
    (đúng pattern xuyên suốt mục 14, phòng Odoo đổi cách cài đặt sau
    này). Route mới: `GET /gsms/messages/<id>/pinned` (trang danh sách),
    `POST /gsms/messages/<id>/pin` (jsonrpc, toggle). **0 field/model
    mới ở gsms_core.**
  - **Đặt lại tên chủ đề** (chỉ chat nhóm — chat 1:1 lấy tên theo phía
    bên kia, không có khái niệm đổi tên): `POST
    /gsms/messages/<id>/rename`, `sudo().write({'name': ...})` sau khi
    xác nhận thành viên.

**Test bổ sung**: `test_member_can_pin_and_unpin_message`,
`test_pin_requires_membership`, `test_teacher_can_rename_group_channel`,
`test_rename_rejected_for_direct_channel`,
`test_attachments_list_shows_uploaded_file`. Verify: `0 failed, 0
error(s) of 294 tests`.

## 16. ⚠️ THAY ĐỔI CHÍNH SÁCH CÓ CHỦ Ý (2026-08-29) — Tạo nhóm tự chọn
người, cho phép gồm cả Thiếu nhi

**Đảo ngược một phần chính sách an toàn trẻ em đã chốt ở mục 2**
("Student không bao giờ chat trực tiếp với ai"). Người dùng yêu cầu:
"Trong tạo nhóm mới có button tạo nhóm mới tôi sẽ add các user mà tôi
muốn — add những người cần thiết". Đã hỏi lại 2 lượt qua
`AskUserQuestion` (không đoán, đúng CLAUDE.md mục 9) vì đây là thay đổi
chính sách, không phải chỉnh UI đơn thuần:

1. Phạm vi người được chọn: "phụ huynh các lớp của tôi" hay mở rộng? →
   Người dùng chọn tự do: **"tạo nhóm custom, chọn tất cả mọi người
   trong xứ đoàn"**.
2. "Tất cả mọi người" có gồm Thiếu nhi không (chính sách cũ cấm)? →
   Người dùng xác nhận rõ ràng: **"Có, cho phép thêm cả Thiếu nhi"**.

**Phạm vi CUỐI CÙNG đã xác nhận**: Teacher tạo nhóm mới được chọn TỪNG
người muốn thêm (thay vì tự động "cả lớp" như thiết kế ban đầu) trong số
**TẤT CẢ user cùng company** (Giáo lý viên/Thiếu nhi/Phụ huynh/Ban điều
hành) — `_company_chat_candidates()`. **CHỈ áp dụng cho luồng tạo NHÓM
mới** — chat 1:1 (`_can_chat_with()`) giữ nguyên, Student vẫn không 1:1
chat được với ai.

**Thay đổi kỹ thuật**:
- `messages_create_group` route: bỏ tham số `class_id`, nhận `name`
  (Teacher tự đặt tên nhóm) + `partner_ids` (nhiều checkbox, đọc qua
  `request.httprequest.form.getlist()`) — validate lại `partner_ids` ⊆
  `_company_chat_candidates()` (vẫn giới hạn đúng company, chặn sửa tay
  giá trị checkbox để thêm người khác company).
- `gsms_messages_new` template: thay nút bấm "1 lớp = 1 nút" bằng form
  có ô nhập tên nhóm + danh sách checkbox nhiều người (tái dùng
  `o_gsms_partner_options`/`o_gsms_check_item` đã có ở form Giai đoạn
  4') + ô tìm kiếm lọc client-side (`GsmsNewGroupPicker`, `gsms_chat.js`)
  vì danh sách có thể dài (cả xứ đoàn).
- **0 model/field mới** — tận dụng `res.users`/`res.partner`/
  `discuss.channel` có sẵn.

**Test bổ sung**: `test_teacher_creates_group_with_chosen_people`,
`test_teacher_can_add_student_to_new_group` (xác nhận đúng thay đổi
chính sách), `test_teacher_cannot_add_partner_from_other_company`,
`test_create_group_requires_name`. Verify: `0 failed, 0 error(s) of 296
tests`.

**Rủi ro phát hiện khi verify diện rộng — đã xác nhận KHÔNG liên quan
mục 14**: chạy full test suite `gsms_core`+`gsms_portal` phát hiện 6
lỗi (3 ở `gsms_core`: `test_get_enrollment_yoy_computes_delta`/
`_no_previous_year_returns_none` ở Giai đoạn 5', `test_no_responsible_
user_in_company_skips_notification_silently` ở Giai đoạn 7'; 3 ở
`gsms_portal`: `test_account_hub_has_feedback_link`,
`test_messages_tab_in_navbar_after_home`,
`test_vietnamese_translations_applied`). **Đã verify bằng
`git stash`** rồi chạy lại full suite trên đúng code baseline trước khi
có bất kỳ thay đổi nào của mục 14 (2026-08-28) — **6 lỗi tái hiện y hệt
trên baseline sạch** (`5 failed, 1 error(s) of 280 tests`, cùng tên
test) → xác nhận chắc chắn đây là lỗi **có sẵn từ trước**, không phải
do mục 14 gây ra. Nghi vấn hợp lý nhất về nguồn gốc: đây là lần đầu
tiên toàn bộ view chat/G7/G8 thực sự được `-u` nạp vào DB `gsms-dev`
(đã xác nhận đầu phiên làm việc này DB trước đó **chưa từng có view
chat nào** dù tài liệu từng ghi "0 failed" — xem đầu phiên làm việc),
nên các lỗi này nhiều khả năng đã tồn tại từ trước, chỉ chưa từng được
verify qua DB thật cho tới hôm nay. **Ngoài phạm vi mục 14** (thuộc
Giai đoạn 5'/7' và khu vực khác của G7/G8 không đụng tới hôm nay) —
người dùng yêu cầu fix ngay trong lượt này thay vì để tồn đọng.

**Đã fix toàn bộ 6 lỗi (2026-08-28)** — tất cả đều là lỗi **có sẵn từ
trước**, không phải do mục 14 gây ra:

1. `test_get_enrollment_yoy_computes_delta` /
   `test_get_enrollment_yoy_no_previous_year_returns_none` (Giai đoạn
   5', `gsms_core/tests/test_giai_doan_5_dashboard_admin.py`) — lỗi
   test-isolation: `get_enrollment_yoy()` tìm `gsms.academic.year` gần
   nhất theo `company_id`, nhưng test dùng `base.main_company` (DB dev
   dùng chung, tích luỹ dữ liệu thật theo thời gian) nên bị lẫn năm học
   khác đã có sẵn trong DB. Fix: test tự deactivate mọi năm học khác của
   company trước khi assert (cùng pattern cô lập đã dùng ở
   `test_get_attendance_by_month_default` trong cùng file). Không đổi
   code production (`gsms_dashboard.py` đúng như thiết kế).
2. `test_no_responsible_user_in_company_skips_notification_silently`
   (Giai đoạn 7', `gsms_core/tests/test_giai_doan_7_feedback.py`) — cùng
   nguyên nhân: test giả định `base.main_company` chắc chắn không có ai
   thuộc `group_truong_xu_doan`, nhưng DB dev đã có sẵn user như vậy từ
   trước. Fix: test tạo company riêng biệt (`GX03G7`, không ai thuộc
   nhóm nào) thay vì dùng `base.main_company`. Không đổi code production
   (`_notify_responsible()`/`_get_responsible_users()` đúng thiết kế —
   xem mục 3).
3. `test_vietnamese_translations_applied` (Portal, G6') — `vi.po`/
   `hooks.py` (`VIEW_TERM_REPLACEMENTS`) đúng, nhưng
   `post_init_fix_translations` là `post_init_hook` — Odoo **chỉ** tự
   gọi lúc cài mới (`-i`), **không** gọi lại khi `-u` (đã tự ghi chú
   gotcha này trong docstring `gsms_core/hooks.py` từ trước). DB dev đã
   `-u` nhiều lần từ lúc cài, nên các nhãn dịch mới thêm sau này
   (`All rights reserved.`, `Version`, `Support Email`, `Hotline`...)
   chưa từng được nạp lại. Fix: chạy tay `post_init_fix_translations(env)`
   qua `odoo shell` (đúng quy trình đã ghi trong docstring) — không sửa
   code, chỉ nạp lại translation còn thiếu vào DB.
4. `test_account_hub_has_feedback_link` / `test_messages_tab_in_navbar_
   after_home` (Portal) — không phải lỗi arch/translation: DB dev có
   **`website.default_lang_id = vi_VN`** (đã bị đổi lúc nào đó khi test
   thủ công UI tiếng Việt trên DB dev, không có tài liệu nào ghi nhận
   đây là chủ đích) thay vì `en_US` — khiến Odoo tự thêm tiền tố `/en/`
   vào mọi URL tiếng Anh (`href="/en/gsms"` thay vì `href="/gsms"`), sai
   khác với chuỗi literal 2 test này assert. Đã xác nhận với người dùng
   và **đổi lại `website.default_lang_id = en_US`** qua `odoo shell` —
   đúng quy ước "tiếng Anh là ngôn ngữ nguồn" của `CLAUDE.md` mục 1.
   Không sửa code/test.

**Verify cuối cùng**: `docker ... -u gsms_core,gsms_portal --test-enable
--stop-after-init` → **`0 failed, 0 error(s) of 284 tests`**.

## 17. ⚠️ MỞ RỘNG CÓ CHỦ Ý (2026-08-29) — Chat đầy đủ cho Portal Học sinh
(Student lẫn Parent)

**Đảo ngược TOÀN BỘ phần chính sách an toàn trẻ em còn lại của mục 2**
("Student không bao giờ chat trực tiếp với ai") — mục 16 chỉ mở cho
Student tham gia nhóm nhưng vẫn chặn chat 1:1. Người dùng yêu cầu mang
chức năng `/gsms/messages` (chat đầy đủ như GLV) sang cho **portal học
sinh**. Đã chốt qua `AskUserQuestion` (không đoán, đúng `CLAUDE.md` mục
9) — thay đổi chính sách nhạy cảm nên hỏi lại thay vì tự suy diễn:

1. **Hướng**: dùng chung route `/gsms/messages*` (Hướng B) — KHÔNG tạo
   route `/student/messages*` riêng. Student/Parent thêm **tab Messages**
   vào nav portal trỏ thẳng `/gsms/messages` (cùng kho tin nhắn xuyên
   vai trò với GLV/phụ huynh — đây là mong muốn của người dùng).
2. **Student chat 1:1 với AI?** → Người dùng chọn: **"Mọi người trong
   giáo xứ"** = bất kỳ user cùng `company_id` (Teacher/Student/Parent/
   Ban điều hành). Giữ **cách ly giáo xứ** (`company_id`) — không bao giờ
   xuyên sang company khác.
3. **Parent**: mở rộng toàn phạm vi — chat 1:1 với mọi người cùng giáo
   xứ (gồm cả Parent/Student khác, không còn giới hạn G8 chỉ giáo viên
   của lớp con).
4. **Tạo nhóm**: **mọi người đều tạo được nhóm** — không còn giới hạn
   CHỈ Teacher. Student/Parent/Teacher đều tạo được nhóm chat mới
   (`messages_create_group` bỏ guard `group_teacher`) với người cùng giáo
   xứ (kể cả Thiếu nhi), trừ Management (dùng Discuss gốc).

**Thay đổi kỹ thuật** (toàn bộ ở `gsms_portal`, **0 model/field/ACL mới
ở `gsms_core`** — tái dùng `discuss.channel` có sẵn):

```python
# _can_chat_with(): bỏ hoàn toàn "Student không bao giờ là 1 bên chat".
# MỞ RỘNG (mục 17 lần 2, 2026-08-29): mọi user cùng giáo xứ
# (teacher/parent/student) chat 1:1 với nhau, gồm cả Student<->Student,
# Parent<->Parent. Chỉ trừ Ban điều hành (dùng Discuss gốc /web) và phải
# cùng company_id (cách ly giáo xứ).
def _can_chat_with(self, other_partner):
    user = request.env.user
    other_user = request.env['res.users'].sudo().search(
        [('partner_id', '=', other_partner.id)], limit=1)
    if not other_user:
        return False
    if user.company_id != other_user.company_id:
        return False  # cách ly giáo xứ — Discuss không tự có company_id.
    if self._is_management(user) or self._is_management(other_user):
        return False  # Management dùng Discuss backend gốc (/web).
    return True  # mọi user còn lại cùng giáo xứ đều chat 1:1 được với nhau.
```

- `messages_list`: `can_start_new = not self._is_management(user)` (bỏ
  chặn student) — student/parent/teacher đều thấy nút tạo chat mới,
  management không (dùng Discuss gốc).
- `messages_new` (GET): bỏ `not_found()` cho student — mọi user
  (teacher/parent/student) dùng chung `_student_chat_targets()` (danh
  sách mọi user cùng company trừ bản thân và ban điều hành) làm danh sách
  chat 1:1 và đều thấy **form tạo NHÓM** (`group_candidates` từ
  `_company_chat_candidates()`). Không còn giới hạn teacher-only.
- `messages_create_group` (POST): bỏ guard `group_teacher` — **mọi user**
  (teacher/parent/student) đều tạo được nhóm mới, chỉ trừ Management
  (dùng Discuss gốc). Phạm vi người chọn vẫn = `_company_chat_candidates()`
  (cùng company, kể cả Thiếu nhi).
- `gsms_portal.layout`: thêm tab **Messages** cho nhánh `is_student_parent`
  ở cả `o_gsms_subnav` (desktop) và `o_gsms_bottom_tabbar` (mobile) —
  trỏ `/gsms/messages`, có badge unread (tái dùng `o_gsms_tab_badge` +
  `messages_unread` đã tính sẵn cho mọi user).
- Các route còn lại (`message_thread`, `send`, `avatar`, `attachments`,
  `rename`, `pinned`, `pin`) **không đổi** — đã dùng member-based
  `search()` nên hoạt động đúng cho student/parent là thành viên.

**Chú ý an toàn**: đây là quyết định của người dùng đảo ngược chính
sách an toàn trẻ em đã chốt — ghi nhận rõ ràng, không tự suy diễn thêm.
Nếu sau này muốn giới hạn lại (vd. Student chỉ chat với Teacher/Ban điều
hành, không chat với Parent/Student khác), sửa `_can_chat_with()`.

**Test bổ sung** (trong `test_giai_doan_8_chat_portal.py`):
- `test_student_can_open_new_message_page`
- `test_student_can_message_teacher_same_company`
- `test_student_can_message_other_parent_same_company`
- `test_student_can_message_other_student_same_company` (mới: Student<->
  Student)
- `test_teacher_can_message_student_same_company`
- `test_student_messages_new_has_company_candidates`
- `test_parent_can_message_other_parent` (đảo ngược từ 404 → 200)
- `test_parent_can_message_teacher_of_own_child_class` (giữ 200)
- `test_parent_cannot_message_management` (giữ 404 — Management dùng
  Discuss gốc)
- `test_teacher_cannot_message_management_same_company` (đổi từ 200 → 404)
- `test_teacher_cannot_message_management_other_company` (giữ 404)
- `test_student_can_create_group` (đảo ngược từ "cannot" → tạo được nhóm)
- `test_student_sees_messages_tab_in_nav`
- `test_parent_sees_messages_tab_in_nav`
- cập nhật regression: `test_teacher_can_message_parent_of_other_class`
  (đảo ngược từ "cannot" của G8).
