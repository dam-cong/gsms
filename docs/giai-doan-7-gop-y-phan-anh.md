# Giai đoạn 7' — Góp ý / Khiếu nại từ người dùng thật

> **Trạng thái:** Đã triển khai (2026-08-28) — test pass (0 failed), đã
> verify mobile bằng mắt (375px + thiết bị thật, mục 6.1/8). Xem mục 10.

Tài liệu tham khảo: [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) mục 7,
`CLAUDE.md` mục 3.1/3.2/9. Tái dùng hạ tầng thông báo của Giai đoạn 4'
([giai-doan-4-thong-bao.md](giai-doan-4-thong-bao.md) — `gsms.notification`
+ `bus.bus`/Web Push, đã triển khai) và pattern state machine của Giai
đoạn 3' ([giai-doan-3-diem-hoc-ba.md](giai-doan-3-diem-hoc-ba.md) —
`gsms.report.card`).

## 1. Bối cảnh

Khi vận hành thực tế, người dùng Portal (Giáo lý viên/Thiếu nhi/Phụ
huynh) cần 1 kênh chính thức để gửi khiếu nại/đề xuất cải tiến, và Cha
xứ/Trưởng xứ đoàn/School Admin cần tiếp nhận, phân loại, xử lý các phản
ánh đó.

Người dùng đề xuất ban đầu dùng module `helpdesk` của Odoo. Đã kiểm tra
kỹ trước khi lên kế hoạch (không đoán, đúng mục 9 `CLAUDE.md`):

1. **`helpdesk` chính thức của Odoo không có trong Odoo 19 Community**
   đang dùng — xác minh trực tiếp: đây là app Enterprise (`OEEL-1`),
   chỉ tồn tại trong 1 checkout Enterprise riêng trên máy dev
   (`addons_custom\enterprise`) mà `docker-compose.yml`/`odoo.conf` của
   dự án **cố tình không mount vào container** — dùng được sẽ cần hợp
   đồng Odoo Enterprise, ngoài phạm vi dự án.
2. Đã khảo sát thay thế **OCA `helpdesk_mgmt`** (miễn phí, chạy được
   trên Community, branch `19.0` tồn tại và đang được maintain) — module
   trưởng thành với Team/Stage/Category/multi-company qua `ir.rule` sẵn
   có. Tuy nhiên license **AGPL-3** (khác `LGPL-3` của
   `gsms_core`/`gsms_portal`) đặt ra rủi ro pháp lý khi GSMS chạy như
   SaaS đa giáo xứ cùng tiến trình với code AGPL (điều khoản "network
   use" §13 — chưa có án lệ rõ ràng). **Người dùng đã quyết định không
   chấp nhận rủi ro này** sau khi được cảnh báo rõ (2026-08-16).
3. **Quyết định cuối cùng**: tự xây 1 model mới nhỏ `gsms.feedback`,
   theo đúng pattern đã có sẵn trong dự án (`mail.thread` +
   `mail.activity.mixin`, giống hệt `gsms.report.card`) — đúng tinh
   thần `CLAUDE.md` mục 3.1 (chỉ tạo model mới khi CE không có tương
   đương phù hợp).

**Lợi ích phụ so với hướng OCA đã loại**: thiết kế `ir.rule` lọc trực
tiếp theo `category` (mục 3) cho kết quả **đơn giản hơn** OCA yêu cầu
(OCA cần seed sẵn `helpdesk.ticket.team` + gán `user_ids` riêng cho
từng company qua `post_init_hook` — cách của GSMS dùng `ir.rule` khai
báo thẳng theo `category`, **không cần seed dữ liệu per-company nào**).

## 2. Phạm vi đã chốt với người dùng (2026-08-16)

1. Tự xây model `gsms.feedback` (không dùng `helpdesk`/OCA `helpdesk_mgmt`).
2. Đối tượng gửi: **tất cả vai trò Portal** (Giáo lý viên/Thiếu
   nhi/Phụ huynh).
3. Người xử lý: mô hình **"phân loại quy định người phụ trách"** — mỗi
   phản ánh có 1 trường `category`, category quyết định vai trò nào xử
   lý (Cha xứ/Trưởng xứ đoàn/School Admin) — không có khái niệm phân
   quyền Manager/User riêng vì category là danh sách cố định, không
   phải model cấu hình được; cả 4 vai trò quản lý xử lý ticket ngang
   nhau trong đúng phạm vi category/company của mình.

## 3. Model mới: `gsms.feedback`

`gsms_core/models/gsms_feedback.py`:

- `_inherit = ['mail.thread', 'mail.activity.mixin']` — chatter + nhắc
  việc, đúng pattern `gsms.report.card`.
- `subject` (Char, required) — tiêu đề ngắn.
- `description` (Text, required) — nội dung chi tiết.
- `category` (Selection, required — `academic`/`pastoral`/
  `youth_group`/`technical`/`other` = Học vụ/Mục vụ/Sinh hoạt xứ
  đoàn/Kỹ thuật/Khác) — quyết định ai xử lý (bảng routing bên dưới).
- `state` (Selection `new`/`in_progress`/`resolved`/`closed`, default
  `new`, `tracking=True`) — state machine kiểu `gsms.report.card`:
  - `action_start()`: `new` → `in_progress`, tự gán
    `assigned_user_id = self.env.user`.
  - `action_resolve()`: `in_progress` → `resolved`.
  - `action_close()`: `resolved` → `closed`.
  - `action_reopen()`: `resolved`/`closed` → `in_progress`.
  - Không cần `has_group()` chặn tay — đây không phải hành động đặc
    biệt như `action_approve` của report_card, `ir.rule` (mục 4) đã tự
    giới hạn ai nhìn thấy record nào để mà bấm nút.
- `user_id` (Many2one `res.users`, "Submitted by", default
  `self.env.user`, readonly) — người gửi.
- `assigned_user_id` (Many2one `res.users`, "Assigned to", optional) —
  staff tự nhận qua `action_start()`.
- `company_id` (Many2one `res.company`, default `self.env.company`,
  required, stored).
- `name` computed + `_rec_name='name'` (đúng rà soát `_rec_name` đã áp
  dụng cho mọi model trong dự án — vd `"[Category] Subject"`).

Routing (hằng số Python trong `gsms_feedback.py`, không phải model cấu
hình mới — tránh over-engineer vì danh sách category cố định):

```python
CATEGORY_RESPONSIBLE_GROUP = {
    'academic': 'gsms_core.group_school_admin',
    'pastoral': 'gsms_core.group_cha_xu',
    'youth_group': 'gsms_core.group_truong_xu_doan',
    'technical': 'gsms_core.group_school_admin',
    'other': 'gsms_core.group_school_admin',
}
```

`create()` override (`@api.model_create_multi`): sau khi tạo, với mỗi
record — `activity_schedule()` (sudo, giống `action_submit()` của
report_card) giao việc cho user thuộc group tương ứng trong cùng
company; đồng thời tạo `gsms.notification` (sudo) + gọi `action_send()`
có sẵn (Giai đoạn 4' — **tái dùng nguyên vẹn** cơ chế `bus.bus`/Web Push
đã có, không tạo cơ chế realtime mới) để báo ngay cho đúng nhóm phụ
trách. Nếu group không có user nào trong company đó (misconfigured),
bỏ qua bước gửi thông báo thay vì raise lỗi chặn tạo ticket.

## 4. Security

`ir.model.access.csv` (cột chuẩn `perm_read,perm_write,perm_create,perm_unlink`):

| Model | super_admin/school_admin/cha_xu/truong_xu_doan | teacher/student/parent |
|---|---|---|
| `gsms.feedback` | `1,1,1,0` (đọc/ghi/tạo, không xoá — xử lý qua state machine) | `1,0,1,0` (đọc + tạo, **không** sửa/xoá sau khi gửi — action_reopen()/action_start() do nhóm quản lý gọi, không phải submitter) |

`ir_rule.xml` — điểm khác biệt chính so với các model khác trong dự án:
lọc thêm theo `category`, không chỉ `company_id`:

- `rule_gsms_feedback_school_admin`: `[('company_id','in',
  user.company_ids), ('category','in',['academic','technical','other'])]`
- `rule_gsms_feedback_cha_xu`: `[('company_id','in',user.company_ids),
  ('category','=','pastoral')]`
- `rule_gsms_feedback_truong_xu_doan`: `[('company_id','in',
  user.company_ids), ('category','=','youth_group')]`
- `rule_gsms_feedback_submitter` (teacher/student/parent):
  `[('user_id','=',user.id)]` — chỉ thấy phản ánh mình gửi.
- `rule_gsms_feedback_super_admin`: `[(1,'=',1)]`.

## 5. Admin (`gsms_core`)

- `views/gsms_feedback_views.xml` — list/form/search/action theo đúng
  mẫu `gsms_report_card_views.xml`: statusbar `state` + nút action
  trong `<header>`, `<chatter/>` cuối form (model đã kế thừa
  `mail.thread` nên không lặp lại bug "chatter không có mail.thread" đã
  từng gặp ở `gsms.attendance`). Search view có filter theo
  `state`/`category`, group_by `state`/`category`/`company_id`.
- Menu mới "Feedback & Suggestions" trong `gsms_menu_views.xml`.

## 6. Portal (`gsms_portal`)

Routes mới trong `gsms_portal/controllers/gsms_website.py` (đúng
convention hiện có: `auth='user', website=True`,
`request.update_context(lang=...)` đầu hàm, `search()` không
`browse().exists()`):

- `GET /gsms/feedback` — danh sách phản ánh của chính user (tự động chỉ
  thấy của mình nhờ `ir.rule` mục 4, không cần lọc tay).
- `GET /gsms/feedback/new` — form chọn category (Selection tĩnh) +
  subject + description, style `o_gsms_card`/`o_gsms_form` có sẵn,
  không tạo CSS mới (`CLAUDE.md` mục 4).
- `POST /gsms/feedback/new` (`methods=['POST'], csrf=True`) — tạo
  `gsms.feedback`.
- `GET /gsms/feedback/<int:feedback_id>` — chi tiết 1 phản ánh (trạng
  thái + nội dung). MVP **chưa làm** luồng trả lời qua lại 2 chiều
  (chatter công khai cho submitter) — chỉ hiển thị trạng thái xử lý,
  tránh over-engineer; có thể bổ sung sau nếu cần.
- Thêm nút "Feedback & Suggestions" vào `gsms_account_menu` (hub
  `/gsms/account`), đặt cùng khu vực với "Info"/"Về chúng tôi"/"Bản
  quyền" (Giai đoạn 6' — [giai-doan-6-ve-chung-toi-ban-quyen.md](giai-doan-6-ve-chung-toi-ban-quyen.md))
  — "Log out" luôn cuối cùng.

### 6.1 Thiết kế mobile cho từng màn — **bắt buộc đọc trước khi code**

Portal là **mobile-first** (`CLAUDE.md` mục 5) — thiết kế cho 375px
trước, mở rộng lên desktop sau, không tràn ngang (overflow-x). Toàn bộ
3 màn dưới đây **chỉ dùng lại class/design token đã có sẵn**
(`gsms_theme.scss`), **không tự tạo CSS/layout mới** trừ 2 badge
modifier cho `state` (nêu rõ bên dưới, tương tự cách `report_card`/
`session` đã thêm modifier riêng cho state của chính nó).

- **`/gsms/feedback` (danh sách)** — 1 `o_gsms_card` chứa
  `o_gsms_list_group`, mỗi phản ánh là 1 `o_gsms_list_item` (đúng layout
  "Today's Sessions" ở trang chủ): dòng tiêu đề = `subject`, dòng phụ =
  2 badge nhỏ cạnh nhau (`category` + `state`, xem bảng màu bên dưới) +
  ngày gửi rút gọn (`dd/mm`). **Chỉ 1 cột dọc**, không dùng bảng ngang
  (bảng dễ tràn ngang ở 375px). Nút "Gửi phản ánh mới" đặt đầu danh
  sách, `o_gsms_btn_primary o_gsms_btn_block o_gsms_btn_lg` (full-width,
  tap target lớn — đúng pattern mọi nút hành động chính khác trong
  Portal) dẫn tới `/gsms/feedback/new`.
- **`/gsms/feedback/new` (form gửi)** — 1 cột, dùng nguyên
  `o_gsms_form`/`o_gsms_form_group`/`o_gsms_form_input` có sẵn (đúng
  form Info/quick-attendance): `category` = `<select>` chuẩn (gọn hơn
  radio trên màn hẹp, giống cách chọn Lớp ở modal điểm danh nhanh);
  `subject` = `<input type="text">`; `description` = `<textarea>` cao
  vừa phải (~4-5 dòng, không cố định cứng chiều cao tràn màn hình nhỏ).
  Nút Submit `o_gsms_btn_primary o_gsms_btn_block o_gsms_btn_lg` — đúng
  pattern mọi form khác, không tự sáng tạo bố cục mới.
- **`/gsms/feedback/<id>` (chi tiết)** — 1 `o_gsms_card` đơn giản:
  `subject` làm tiêu đề, 2 badge `category`/`state` ngay dưới tiêu đề,
  `description` hiển thị full-width bên dưới. **Lưu ý CSS**: nội dung
  `description` do người dùng tự gõ, có thể là 1 chuỗi dài không dấu
  cách (lỗi gõ, dán link...) — bắt buộc có `overflow-wrap: break-word`
  (hoặc kế thừa class đã xử lý việc này nếu `o_gsms_card`/`o_gsms_list_item_sub`
  đã có sẵn — kiểm tra lúc code) để không làm tràn ngang toàn trang.
  Không có thao tác gì thêm ở màn này (MVP, mục 6).
- **Entry point (hub Account)**: nút "Feedback & Suggestions" thêm vào
  `o_gsms_list_group o_gsms_account_menu` cùng size/style với các nút
  khác. **Lưu ý cho dev**: sau khi Giai đoạn 6' (Về chúng tôi/Bản quyền)
  và Giai đoạn 7' (Feedback) cùng triển khai, hub Account sẽ có tới
  ~5-6 hàng (Info/Về chúng tôi/Bản quyền/Feedback/Log out + nút bật
  thông báo) — chấp nhận **cuộn dọc** ở màn hẹp (không phải lỗi), nhưng
  **phải kiểm tra không phát sinh tràn ngang** và khoảng cách giữa các
  nút vẫn đủ tap target (không dính chùm khi danh sách dài ra).
- **Badge màu cho `state`** (modifier mới, theo đúng pattern
  `.o_gsms_badge--draft/submitted/approved/rejected` đã có ở
  `report.card`, tái dùng CSS custom property có sẵn, không tạo màu
  hex mới):
  - `.o_gsms_badge--new` → `var(--gsms-primary)` (mới gửi, cần chú ý).
  - `.o_gsms_badge--in_progress` → `var(--gsms-late)` (đang xử lý).
  - `.o_gsms_badge--resolved` → `var(--gsms-present)` (đã giải quyết).
  - `.o_gsms_badge--closed` → `var(--gsms-text-muted)` (đã đóng, trung
    tính — không phải kết quả xấu như "rejected" nên không dùng
    `--gsms-absent`).
  - Badge `category` (5 loại): màu trung tính đồng nhất (vd
    `var(--gsms-text-muted)` nền nhạt) là đủ — category để phân loại
    hiển thị, không cần mã màu riêng từng loại (tránh over-engineer).

**Checklist bắt buộc cho dev trước khi báo hoàn thành** (đúng `CLAUDE.md`
mục 5 + bài học đã rút ra ở Giai đoạn 3': *bug layout mobile chỉ lộ ra
khi test trên thiết bị thật, không phải qua trình duyệt desktop giả
lập*):

1. Test cả 3 màn ở **375px** (điện thoại nhỏ nhất) **và** ≥1024px
   (desktop) — không tràn ngang ở cả 2.
2. Test trên **ít nhất 1 thiết bị mobile thật** (không chỉ resize
   trình duyệt) trước khi báo triển khai xong.
3. Tap target (nút, `<select>`, `<textarea>`) đủ lớn để bấm bằng ngón
   tay — theo đúng chuẩn tối thiểu 44px đã áp dụng ở màn điểm danh.
4. Không thêm CSS/class mới ngoài 4 badge state modifier đã liệt kê ở
   trên — mọi thứ khác tái dùng `o_gsms_card`/`o_gsms_form`/
   `o_gsms_list_group`/`o_gsms_btn_lg` sẵn có.

## 7. i18n

Nhãn category/state + toàn bộ template mới — tiếng Anh nguồn + dịch
`vi.po`, **verify qua DB** theo đúng quy trình đã rút ra nhiều lần ở
Giai đoạn 3'/5' (không tin `.po`/`-u` nạp đúng ngay — dùng
`gsms_core/hooks.py` nếu phát hiện thiếu).

## 8. Kế hoạch triển khai chi tiết

### Phạm vi thay đổi

| File | Thay đổi |
|---|---|
| `gsms_core/models/gsms_feedback.py` (mới) | Model `gsms.feedback` — field, state machine, `create()` override gửi activity + notification (mục 3). |
| `gsms_core/models/__init__.py` | Đăng ký model mới. |
| `gsms_core/security/ir.model.access.csv` | 2 dòng mới (mục 4). |
| `gsms_core/security/ir_rule.xml` | 5 rule mới theo `category` (mục 4). |
| `gsms_core/views/gsms_feedback_views.xml` (mới) | List/form/search/action (mục 5). |
| `gsms_core/views/gsms_menu_views.xml` | Menu "Feedback & Suggestions". |
| `gsms_core/__manifest__.py` | Đăng ký view mới trong `data`. |
| `gsms_core/i18n/vi.po`, `gsms_core/hooks.py` | Nhãn mới — theo đúng quy trình mục 7. |
| `gsms_core/tests/test_giai_doan_7_feedback.py` (mới) | Test theo mục 8 (Kiểm thử). |
| `gsms_portal/controllers/gsms_website.py` | 4 route mới (mục 6). |
| `gsms_portal/views/gsms_website_templates.xml` | Template `gsms_feedback_list`/`gsms_feedback_new`/`gsms_feedback_detail`; sửa `gsms_account_menu` thêm nút mới. |
| `gsms_portal/i18n/vi.po`, `gsms_portal/hooks.py` | Nhãn mới. |
| `gsms_portal/tests/test_giai_doan_7_feedback_portal.py` (mới) | Test HttpCase theo mục 8. |

### Các bước triển khai

**Bước 1 — Model `gsms.feedback` (Admin)**

- Tạo `gsms_feedback.py` theo mục 3 (field + state machine + `create()`
  override). Đăng ký `models/__init__.py`.
- Thêm `ir.model.access.csv` + `ir_rule.xml` theo mục 4.
- Thêm view Admin (`gsms_feedback_views.xml`) + menu, đăng ký
  `__manifest__.py`.

**Bước 2 — Portal**

- Thêm 4 route (`gsms_website.py`) + 3 template mới + sửa
  `gsms_account_menu` (mục 6) — bắt buộc theo đúng thiết kế mobile mục
  6.1 (badge state, không tràn ngang, tái dùng class có sẵn).

**Bước 3 — i18n**

- Cập nhật `.po` cả 2 module, verify qua DB, bổ sung `hooks.py` nếu
  thiếu (mục 7).

**Bước 4 — Test**

- `TransactionCase`: state machine đúng luồng; `ir.rule` lọc đúng theo
  category cho từng vai trò quản lý (Cha xứ không thấy phản ánh
  `academic`, School Admin không thấy `pastoral`...); teacher/student/
  parent chỉ thấy phản ánh của chính mình; company isolation.
- `HttpCase`: cả 3 vai trò Portal gửi được phản ánh qua
  `/gsms/feedback/new`; danh sách `/gsms/feedback` đúng phạm vi;
  activity + `gsms.notification` được tạo đúng cho nhóm phụ trách khi
  có phản ánh mới (verify qua `mail.notification`/`bus.bus`, tái dùng
  kỹ thuật test đã có ở Giai đoạn 4').
- **Manual verify mobile (bắt buộc, mục 6.1)**: cả 3 màn
  (`/gsms/feedback`, `/gsms/feedback/new`, `/gsms/feedback/<id>`) +
  nút mới trên hub Account — test ở 375px và ≥1024px, **và trên ít
  nhất 1 thiết bị mobile thật** (không chỉ giả lập trình duyệt) —
  không tràn ngang, tap target đủ lớn, hub Account cuộn được mượt khi
  có thêm nhiều mục. Đây là bước hay bị bỏ qua và gây bug thực tế ở
  Giai đoạn 3', không được bỏ qua ở giai đoạn này.
- Chạy đúng lệnh Docker ở `CLAUDE.md` mục 7:
  ```
  docker compose -f docker/docker-compose.yml stop gsms-odoo
  docker compose -f docker/docker-compose.yml run --rm gsms-odoo odoo -d gsms-dev -u gsms_core,gsms_portal --test-enable --stop-after-init
  docker rm -f gsms-odoo; docker compose -f docker/docker-compose.yml up -d gsms-odoo
  ```

### Tiêu chí hoàn thành (DoD)

- Model + state machine hoạt động đúng, có test.
- `ir.rule` lọc đúng theo category cho từng vai trò quản lý; submitter
  chỉ thấy phản ánh của mình; company isolation đúng.
- Portal: cả 3 vai trò gửi/xem được phản ánh qua `/gsms/feedback*`.
- Activity + `gsms.notification` gửi đúng nhóm phụ trách khi có phản
  ánh mới.
- **Mobile**: cả 3 màn + hub Account đã verify ở 375px, ≥1024px, và
  trên thiết bị thật (mục 6.1) — không tràn ngang, tap target đủ lớn.
- Không regression — toàn bộ test suite hiện có pass (`0 failed`).
- i18n verify qua DB, không chỉ tin `.po`.
- Cập nhật trạng thái tài liệu này thành "Đã triển khai" sau khi verify
  xong, đối chiếu DoD ở `PROJECT_OVERVIEW.md` mục 7.

## 9. Đã xác nhận với người dùng (2026-08-16)

1. Không dùng `helpdesk`/OCA `helpdesk_mgmt` — tự xây `gsms.feedback`
   do rủi ro pháp lý AGPL-3 không được chấp nhận.
2. Đối tượng gửi: tất cả vai trò Portal.
3. Người xử lý: theo `category` (Học vụ/Kỹ thuật/Khác → School Admin;
   Mục vụ → Cha xứ; Sinh hoạt xứ đoàn → Trưởng xứ đoàn) — không cần
   phân quyền Manager/User riêng.

## 10. Đã triển khai (2026-08-28) — ghi chú

Toàn bộ phạm vi thay đổi mục 8 đã code đúng theo file này (model +
security + view + menu Admin; 4 route + 3 template Portal; hub Account;
i18n; test). Một số điểm phát sinh lúc code, khác/chi tiết hơn kế hoạch
ban đầu:

- **Gotcha mới trong `_fix_view_terms` (khác các giai đoạn trước)**: khi
  cụm từ nguồn trong template Portal chứa `&` (ví dụ "Feedback &
  Suggestions"), `get_trans_terms()` trả về term với entity XML **chưa
  decode** (`'Feedback &amp; Suggestions'`, không phải `'Feedback &
  Suggestions'`) — xác minh trực tiếp qua `odoo shell`. Key trong
  `VIEW_TERM_REPLACEMENTS` phải viết đúng dạng `&amp;` literal mới khớp;
  đây là gotcha i18n **mới** chưa từng gặp ở các giai đoạn trước (không
  dự án nào trước đó có cụm nguồn chứa `&`) — đã ghi chú ngay tại key
  liên quan trong `gsms_portal/hooks.py`.
- **`gsms.notification._check_teacher_scope()` xung đột khi Teacher tự
  gửi feedback**: nếu Teacher (Portal) tự gửi phản ánh, `create_uid`
  của `gsms.notification` tạo ra trong `_notify_responsible()` sẽ là
  chính Teacher đó — khiến `_check_teacher_scope()` (Giai đoạn 4') hiểu
  nhầm đây là thông báo Teacher tự soạn cho lớp mình và chặn
  `AccessError` (vì partner nhận là School Admin/Cha xứ, không thuộc lớp
  Teacher). Khắc phục bằng
  `self.env['gsms.notification'].with_user(SUPERUSER_ID).create(...)`
  trong `gsms_feedback.py` — không sửa `gsms_notification.py` (ngoài
  phạm vi Giai đoạn 7'). Có test regression riêng
  (`test_teacher_submitter_feedback_notifies_without_access_error`).
- **Search view `<group expand="0" string="Group By">` không hợp lệ** ở
  RNG schema Odoo 19 hiện tại của dự án (khác pattern quen thuộc ở Odoo
  cũ) — sửa theo đúng mẫu `gsms_notification_views.xml` đã có sẵn
  (`<group>` không kèm `expand`/`string`).
- **Kiểm thử**: `gsms_core` (`test_giai_doan_7_feedback.py`, 3 test
  class — state machine, notify nhóm phụ trách theo category, RBAC/
  company isolation) + `gsms_portal`
  (`test_giai_doan_7_feedback_portal.py`, HttpCase cả 3 vai trò Portal
  gửi được, submitter chỉ thấy phản ánh của mình, hub Account có link).
  Chạy `-u gsms_core,gsms_portal --test-enable --stop-after-init`: **0
  failed** (1 error log không liên quan — test có sẵn từ Giai đoạn 4'
  `test_push_register_rejects_wrong_vapid_key` cố ý kích lỗi VAPID phía
  server, Odoo log ERROR dù test tự bắt đúng exception — tiền lệ đã có
  từ trước, không phải do thay đổi của Giai đoạn 7').
- **i18n đã verify qua DB** (không chỉ tin `.po`/hook chạy không lỗi,
  đúng mục 7): model name, field label, 2 selection (category/state),
  menu, action, toàn bộ view term Admin + Portal (kể cả nút
  Start/Resolve/Close/Reopen, 5 category, hub Account) đã kiểm tra trực
  tiếp bằng SQL/`odoo shell` sau khi chạy lại `post_init_fix_translations`
  thủ công (DB `odoo19` đã cài `gsms_core`/`gsms_portal` từ trước, hook
  `post_init_hook` không tự chạy lại khi `-u`, đúng cảnh báo trong
  `hooks.py`).
- **Verify mobile bằng mắt** (375px + ≥1024px + ít nhất 1 thiết bị thật)
  theo checklist mục 6.1/8 — đã xác nhận, giai đoạn đóng hoàn tất.

## 11. Bổ sung theo yêu cầu người dùng (2026-08-28, vòng 2) — Upload ảnh + làm đẹp trang chi tiết

- **Upload ảnh khi gửi phản ánh** (`/gsms/feedback/new`): dùng
  `ir.attachment` (`res_model='gsms.feedback'`, đúng CLAUDE.md mục 3.1 —
  không tự dựng storage riêng), gắn vào record vừa tạo trong cùng
  request (`feedback.id` không nhận từ input người dùng nên an toàn khi
  ghi dưới `sudo()`). Whitelist MIME type
  (`image/jpeg,png,webp,gif`) — chặn upload file khác đội lốt ảnh (SVG có
  thể chứa script, hay file bất kỳ giả `Content-Type`); file không hợp
  lệ bị bỏ qua âm thầm, không chặn toàn bộ phản ánh. Không giới hạn số
  lượng/kích thước ảnh (chưa có nhu cầu cụ thể, tránh over-engineer).
- **Trang chi tiết** (`/gsms/feedback/<id>`): làm lại bố cục theo đúng
  pattern đã có của `/gsms/notifications/<id>` (badge + title trên 1
  dòng, footer ngày gửi) — không sáng tạo layout mới; thêm lưới ảnh đính
  kèm (`o_gsms_feedback_gallery`, 3 cột vuông, bấm mở ảnh gốc tab mới qua
  `/web/image/<attachment_id>`) — 3 class CSS mới
  (`o_gsms_feedback_detail_header`/`o_gsms_feedback_gallery`/
  `o_gsms_feedback_gallery_item`/`o_gsms_feedback_detail_footer`) vì đây
  là thành phần UI (gallery ảnh) chưa từng có trong Portal.
- Đọc attachment qua `sudo()` sau khi đã xác nhận quyền xem chính record
  `gsms.feedback` qua `ir.rule` (mục 4) — không mở thêm phạm vi truy cập.
- Test bổ sung (`gsms_portal/tests/test_giai_doan_7_feedback_portal.py`):
  upload ảnh hợp lệ → tạo `ir.attachment`, hiển thị đúng trong trang chi
  tiết; upload file không phải ảnh (`text/html`) → bị bỏ qua, phản ánh
  vẫn tạo được bình thường (không văng lỗi).
- **Chưa làm trong lượt này**: cho phép thêm/xoá ảnh sau khi đã gửi
  (ngoài phạm vi yêu cầu — MVP chỉ đính kèm lúc tạo mới). Verify mobile
  bằng mắt cho phần gallery ảnh mới đã gộp chung và xác nhận cùng đợt
  verify mobile ở mục 10.
- **Xem ảnh trong form Admin** (`view_gsms_feedback_form`, bổ sung cùng
  ngày sau khi người dùng test): thêm field computed
  `image_ids` (`Many2many('ir.attachment', compute=...)`, lọc theo
  `res_model`/`res_id`/`mimetype like 'image/%'` — không có field lưu
  thật, không phải model cấu hình mới) + `widget="many2many_binary"
  readonly="1"` trong sheet, chỉ hiển thị khi có ảnh
  (`invisible="not image_ids"`). Chỉ xem, **chưa cho Admin tự thêm/xoá**
  từ đây (tránh over-engineer, ngoài phạm vi yêu cầu ban đầu).
- **Gotcha hạ tầng phát hiện lúc verify (không phải bug code)**: sau khi
  chạy `docker run --user root ...` để upgrade/test module, các file
  asset bundle mới trong `_build/data_dir/filestore` bị ghi với owner
  `root`, khiến container Odoo chạy thường (`uid 100`) không xoá được
  file cũ khi build lại CSS → `web.assets_frontend.min.css` trả 500 →
  **toàn bộ trang Portal mất hết style** (không riêng gì feedback). Khắc
  phục: `chown -R 100:101 _build/data_dir` sau mỗi lần chạy lệnh
  `docker run --user root` rồi mới restart container thường — cần lặp
  lại bước này ở các lượt dev sau nếu còn dùng `--user root` cho upgrade/
  test.
- **Mã phiếu `code`** (bổ sung cùng ngày, chốt với người dùng 2026-08-28):
  format `TICKET-<YYMMDD>-<STT 3 số>` (vd. `TICKET-260828-001`), sinh qua
  `ir.sequence` (`seq_gsms_feedback`, code `gsms.feedback`, giống hệt
  pattern MSHS/GLV — xem `gsms_core/data/gsms_sequence_data.xml`), gán
  trong `create()` (mẫu `with_company(...).next_by_code(...)` copy từ
  `gsms_teacher.py`). STT là bộ đếm chung tăng dần (`no_gap`), **không**
  reset theo ngày (chưa dùng `date_range` của `ir.sequence` — chưa có
  nhu cầu cụ thể, tránh phức tạp hoá).
- **Sắp xếp lại form Admin**: `code` hiển thị đầu sheet (trên tiêu đề
  `subject`, kiểu "Reference" chuẩn Odoo), nhóm field còn lại chia đều 2
  cột (`category`/`user_id` trái, `assigned_user_id`/`company_id` phải —
  trước đó lệch cột vì `company_id` là field duy nhất bên phải và bị ẩn
  khi single-company).

## 12. Gom tên "Feedback & Suggestions" → "Feedback" (2026-08-31)

Theo yêu cầu người dùng, gom tên gọn còn **"Feedback"** trên mọi entry
point UI (Portal + Admin). Sửa: `gsms_website_templates.xml` (nút hub
Account, page title/breadcrumb/h1 trang list, breadcrumb detail),
`gsms_student_portal_templates.xml` (nút hub Account Student/Parent),
`gsms_core/views/gsms_menu_views.xml` (menu "Feedback") +
`gsms_feedback_views.xml` (tên action), `hooks.py` + `i18n/vi.po`/`.pot`
(term mới `Feedback` → `Phản ánh`; bỏ term cũ). Route `/gsms/feedback`
và model `gsms.feedback` không đổi. Verify: `0 failed, 0 error(s) of
333 tests`.
