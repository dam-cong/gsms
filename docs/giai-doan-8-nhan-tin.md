# Giai đoạn 8' — Nhắn tin (Chat) Portal 1:1 + Nhóm

> **Trạng thái:** Đã xác nhận (2026-08-16) — sẵn sàng triển khai, kế
> hoạch chi tiết ở mục 8. **Chưa code.**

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
  Giai đoạn 4'.
- **ACL bất đối xứng quan trọng** (đã verify trực tiếp
  `odoo/addons/mail/security/`): Portal chỉ có quyền **đọc** (`1,0,0,0`)
  trên `discuss.channel`; `ir.rule` chặn gần hết quyền `create` trên
  `discuss.channel.member` cho loại `chat`/`group` (chỉ cho phép ở loại
  `channel` công khai). → **Mọi thao tác tạo channel/thêm thành viên
  bắt buộc `sudo()` sau khi controller tự kiểm tra quyền bằng Python
  trước** — đúng pattern "check trước, sudo() sau" dự án đã dùng
  (`gsms_report_card.get_or_create()`), và đây cũng chính là cách
  **controller gốc của Odoo** (`mail/controllers/thread.py`
  `/mail/message/post`) làm — không phải quy ước riêng của GSMS.
- Gửi tin nhắn vào channel đã là thành viên **không cần `sudo()`**
  (`discuss.channel._mail_post_access = 'read'`, đã verify trực tiếp
  dòng 54 file `discuss_channel.py` — Portal có quyền đọc nên
  `message_post` chạy được).
- Bus event gốc `discuss.channel/new_message` dùng payload `Store()`
  phức tạp dành cho Discuss JS client — **lặp lại đúng cách đã né ở
  Giai đoạn 4'** (`gsms.notification` có comment "Portal không parse
  được" trong code): bắn thêm 1 event tối giản riêng
  `gsms.chat/new_message` cho Portal JS, không cố parse payload gốc.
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
  `'notification'` và sẽ **im lặng không gửi bus/push gì cả**, không
  raise lỗi, rất dễ bug ẩn nếu quên) — thử **không sudo trước** (lý
  thuyết đủ theo `_mail_post_access='read'`), verify thực nghiệm lúc
  code.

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
   set (mặc định override là `'notification'`), toàn bộ notify (bus/
   inbox/web push) im lặng không gửi, **không raise lỗi gì** — bug khó
   phát hiện nếu không test đầu-cuối với 2 tài khoản thật.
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
