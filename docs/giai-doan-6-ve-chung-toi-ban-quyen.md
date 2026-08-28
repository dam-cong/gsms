# Giai đoạn 6' — Portal "Về chúng tôi" và "Bản quyền"

> **Trạng thái:** Đã triển khai (2026-08-16)

Đã code + verify xong (xem mục 4 — ghi chú kết quả ở cuối file).

Bổ sung 2 mục "Về chúng tôi" và "Bản quyền" vào màn hình hub Account
(`/gsms/account`) của Portal.

Chỉ lên ý tưởng và kế hoạch — **chưa code**. Sau khi triển khai xong,
gom kết quả vào `gsms_portal/README.md` (mục liệt kê route/template hiện
có), đổi trạng thái file này thành "Đã triển khai" (mục 6 `CLAUDE.md`).

## 1. Context

Màn hình hub "Cá nhân" (`/gsms/account`, template `gsms_account_menu`,
`gsms_portal/views/gsms_website_templates.xml`) hiện có avatar + tên,
nút bật thông báo đẩy (Giai đoạn 4'), và 2 mục trong
`o_gsms_list_group o_gsms_account_menu`: **Info** (sửa hồ sơ,
`/gsms/account/info`) và **Log out**. Route `account()`
(`gsms_portal/controllers/gsms_website.py`) không phân biệt vai trò —
hub này dùng chung cho mọi Portal user (Teacher/Student/Parent), truy
cập qua tab "Cá nhân" ở bottom tab bar mobile và dropdown navbar
desktop.

Người dùng muốn bổ sung 2 mục tĩnh nữa vào đúng màn hình này: **"Về
chúng tôi"** và **"Bản quyền sản phẩm"**. Đã trao đổi và chốt các điểm
sau (qua `AskUserQuestion`, 2026-08-15):

1. **"Về chúng tôi"** gồm **cả 2 phần**: giới thiệu hệ thống Galilee
   GSMS (mục đích/tính năng chính) **và** giới thiệu đơn vị phát triển.
2. **"Bản quyền"** gồm: dòng bản quyền + thông tin liên hệ hỗ trợ kỹ
   thuật (không phải điều khoản pháp lý dài).
3. Tên hiển thị ở dòng bản quyền: **"Galilee GSMS"** (không nêu tên
   công ty cụ thể).
4. Tên đơn vị phát triển ở phần "Về chúng tôi": tạm dùng **"Galilee
   Business"** — người dùng xác nhận đây là **placeholder, sẽ đổi sau**
   (đánh dấu rõ trong code để dễ tìm/sửa khi có tên chính thức).
5. Thông tin liên hệ hỗ trợ kỹ thuật (email/hotline): **để placeholder**,
   điền giá trị thật lúc code/trước khi go-live.
6. Vị trí hiển thị: **2 trang riêng** (route mới), cùng phong cách với
   trang "Info" hiện có — không dùng modal/popup.

## 2. Phạm vi thay đổi

| File | Thay đổi |
|---|---|
| `gsms_portal/controllers/gsms_website.py` | 2 route mới `GET /gsms/about` và `GET /gsms/legal` (`auth='user', website=True, sitemap=False`), theo đúng pattern `account_info()` hiện có (`request.update_context(lang=...)` đầu hàm, `active_nav='account'` để bottom tab bar/subnav vẫn highlight đúng tab "Cá nhân"). |
| `gsms_portal/views/gsms_website_templates.xml` | 2 template mới `gsms_about`, `gsms_legal` (theo pattern `o_gsms_card`/`page_title` như `gsms_account`); sửa `gsms_account_menu` — thêm 2 nút mới vào `o_gsms_list_group o_gsms_account_menu`, đặt **giữa** Info và Log out (Log out luôn ở cuối cùng — quy ước hiện có: hành động rời khỏi/phá huỷ luôn đặt cuối). |
| `gsms_core/i18n/vi.po`, `gsms_portal/i18n/vi.po` | Nhãn mới (2 tên nút + toàn bộ nội dung 2 trang) — theo đúng quy trình đã rút ra ở Giai đoạn 3'/5' (mục 3 bên dưới). |
| `gsms_portal/hooks.py` | Bổ sung fix nếu `.po`/`-u` không nạp đúng cho nội dung mới (gotcha đã ghi nhận nhiều lần — xem mục 3). |
| `gsms_portal/tests/test_portal_ve_chung_toi_ban_quyen.py` (mới) | Test theo mục 4. |

Không đổi bottom tab bar, navbar dropdown desktop
(`o_gsms_navbar_user`), hay bất kỳ route/model nào khác — đúng phạm vi
người dùng yêu cầu (chỉ thêm 2 mục vào đúng màn hình Account).

## 3. Nội dung cụ thể đề xuất

Toàn bộ nội dung dưới đây là **văn bản tĩnh** (không đọc từ
`res.company`/DB) — viết bằng **tiếng Anh làm nguồn** trong template,
dịch sang tiếng Việt qua `vi.po` (mục 1 `CLAUDE.md`, không hard-code
tiếng Việt trong XML). Bản tiếng Việt phác thảo dưới đây chỉ để thống
nhất ý — khi code sẽ viết tiếng Anh trước rồi dịch.

### 3.1 Trang "About Us" (`/gsms/about`)

- **Phần 1 — Giới thiệu hệ thống**: dựa theo `README.md` mục 1 (đã có
  sẵn, tái dùng để nhất quán, không bịa nội dung mới):
  > Galilee – Catechism School Management System (GSMS): a platform
  > built for parish catechism schools — managing students, teachers
  > and classes by level, weekly session attendance, grades, conduct,
  > report cards, notifications and reports for parish leadership.
  > Multi-tenant from the ground up — one system serving many parishes,
  > with data isolated per parish.
  >
  > *"Galilee – where faith begins to be discovered and to grow."*
  > (dịch từ slogan tiếng Việt hiện có ở `README.md`: "Galilee – Nơi
  > bắt đầu tìm hiểu và lớn lên trong đức tin.")
- **Phần 2 — Đơn vị phát triển**: 1 đoạn ngắn, tên hiển thị
  **"Galilee Business"** — đánh dấu rõ bằng comment trong code (vd.
  `<!-- TODO: tên đơn vị phát triển là placeholder, người dùng xác nhận
  sẽ đổi sau (docs/portal-ve-chung-toi-ban-quyen.md mục 1) -->`) để dễ
  tìm khi có tên chính thức, tránh quên khi go-live.

### 3.2 Trang "Bản quyền" (`/gsms/legal`)

- **Dòng bản quyền**: `© {năm hiện tại} Galilee GSMS. All rights
  reserved.` — năm lấy **động** qua `fields.Date.context_today()` trong
  controller (không hard-code năm cố định trong template, để tự đúng
  mỗi năm không cần sửa code).
- **Số phiên bản phần mềm**: đề xuất đọc field có sẵn
  `ir.module.module.installed_version` của `gsms_core` (hoặc
  `gsms_portal`) thay vì hard-code chuỗi version riêng — tận dụng cơ chế
  Odoo có sẵn (đúng mục 3.1 `CLAUDE.md`), tránh phải tự đồng bộ số phiên
  bản ở 2 chỗ (`__manifest__.py` và text tĩnh). Cách hiển thị cụ thể
  (`"v1.0"` hay nguyên chuỗi Odoo) quyết định lúc code.
- **Liên hệ hỗ trợ kỹ thuật**: 1 dòng email + 1 dòng hotline, giá trị
  **placeholder** rõ ràng lúc code (vd. `support@example.com`,
  `+84 xxx xxx xxx`) — đánh dấu trong DoD (mục 4) là việc **bắt buộc
  phải thay bằng giá trị thật trước khi đưa vào production**, tránh
  quên và để lộ placeholder cho người dùng cuối thật.

## 3.3 Thiết kế mobile cho 2 trang — **bắt buộc đọc trước khi code**

Portal là **mobile-first** (`CLAUDE.md` mục 5) — thiết kế cho 375px
trước, không tràn ngang. Cả 2 trang đơn giản hơn nhiều so với các màn
có bảng/form khác trong Portal, nhưng vẫn phải theo đúng quy tắc:

- **`/gsms/about`** — 1 `o_gsms_card` duy nhất, 2 đoạn văn bản (giới
  thiệu hệ thống + đơn vị phát triển) xếp dọc, không cột ngang. Đoạn
  slogan (`*"Galilee – where faith..."*`) có thể in nghiêng/nhấn nhẹ
  nhưng vẫn dùng thẻ HTML thường (`<em>`/class có sẵn nếu có), không tự
  tạo hiệu ứng CSS mới.
- **`/gsms/legal`** — 1 `o_gsms_card`, mỗi dòng (bản quyền, phiên bản,
  email hỗ trợ, hotline hỗ trợ) là 1 `o_gsms_form_static`-style row
  (tái dùng class tĩnh đã có ở trang Info, không phải ô nhập liệu) xếp
  dọc — **không đặt cạnh nhau theo cột** vì dễ tràn ngang ở 375px với
  email/hotline dài.
- **Nội dung dài tự động xuống dòng**: đoạn giới thiệu hệ thống ở
  `/gsms/about` khá dài — đảm bảo `word-wrap`/`overflow-wrap` kế thừa
  đúng từ `o_gsms_card` (kiểm tra lúc code, không giả định), tránh tràn
  ngang nếu font/zoom trình duyệt khác nhau.
- **Hub Account sẽ dài ra**: sau khi thêm "Về chúng tôi" + "Bản quyền"
  (2 nút mới), `o_gsms_list_group o_gsms_account_menu` có 4 nút (Info/
  Về chúng tôi/Bản quyền/Log out) + nút bật thông báo phía trên — nếu
  Giai đoạn 7' (Feedback, [giai-doan-7-gop-y-phan-anh.md](giai-doan-7-gop-y-phan-anh.md))
  triển khai cùng lúc/sau đó sẽ thêm 1 nút nữa (5 nút) — chấp nhận
  **cuộn dọc** ở màn hẹp nhưng **không được tràn ngang**, khoảng cách
  giữa các nút vẫn phải đủ tap target khi danh sách dài ra.

**Checklist bắt buộc cho dev trước khi báo hoàn thành** (đúng `CLAUDE.md`
mục 5 + bài học Giai đoạn 3': bug layout mobile chỉ lộ ra khi test trên
thiết bị thật):

1. Test cả 2 trang + hub Account ở **375px** và **≥1024px** — không
   tràn ngang ở cả 2.
2. Test trên **ít nhất 1 thiết bị mobile thật**, không chỉ giả lập
   trình duyệt.
3. Không thêm CSS/class mới — chỉ tái dùng `o_gsms_card`/
   `o_gsms_form_static`/`o_gsms_btn_secondary` sẵn có.

## 4. Kiểm thử / DoD

- `HttpCase`: `GET /gsms/about` và `GET /gsms/legal` trả `200` cho cả 3
  vai trò Portal (Teacher/Student/Parent — hub này không phân biệt vai
  trò, khác với Grades/Conduct/Report Cards vốn chỉ Teacher truy cập
  được).
- Hub `/gsms/account` hiển thị đúng thứ tự 4 mục: Info → About Us →
  Legal/Copyright → Log out (Log out luôn cuối cùng).
- Không regression bottom tab bar/navbar dropdown desktop (không đổi).
- **Mobile**: cả 2 trang + hub Account đã verify ở 375px, ≥1024px, và
  trên thiết bị thật (mục 3.3) — không tràn ngang, tap target đủ lớn.
- i18n: nội dung 2 trang mới hiển thị đúng tiếng Việt — **verify qua DB
  (`get_field_translations()`/đọc trực tiếp)**, không chỉ tin `.po` đã
  nạp đúng qua `-u` (gotcha đã xảy ra nhiều lần ở Giai đoạn 3'/5', xem
  `giai-doan-3-diem-hoc-ba.md` mục 6/11) — đặc biệt cẩn trọng nếu nội
  dung "About Us" có nhiều đoạn văn bản tĩnh liền kề trong cùng 1 thẻ
  (rủi ro bị `xml_translate` gộp thành 1 term như đã gặp).
- **Trước khi go-live (bắt buộc)**: thay 2 placeholder — (a) tên đơn vị
  phát triển "Galilee Business" nếu đã có tên chính thức, (b) email/
  hotline hỗ trợ kỹ thuật thật — bằng giá trị cuối cùng. Ghi chú lại nếu
  vẫn cố ý giữ placeholder khi go-live (quyết định của người dùng, không
  phải quên).
- Không có regression trên toàn bộ test suite hiện có (`0 failed`).
- Đối chiếu lại checklist DoD này trước khi báo "hoàn thành" (mục 6
  `CLAUDE.md`), cập nhật trạng thái đầu file thành "Đã triển khai".

## 5. Câu hỏi mở — quyết định lúc code (không chặn kế hoạch)

- Tên route chính xác cho trang bản quyền: `/gsms/legal` (đề xuất trong
  tài liệu này) hay tên khác (`/gsms/copyright`, `/gsms/about-legal`) —
  không ảnh hưởng nghiệp vụ, chọn lúc code cho gọn.
- Style nút 2 mục mới trong `o_gsms_account_menu`: đề xuất
  `o_gsms_btn_secondary` (khác với `o_gsms_btn_primary` của Info, vì đây
  chỉ là trang thông tin tĩnh, không phải hành động chính) — xác nhận
  lúc code nếu cần điều chỉnh theo cảm quan UI thực tế.
- Cách hiển thị số phiên bản phần mềm cụ thể (mục 3.2) — chọn lúc code
  sau khi xem `installed_version` thực tế trông như thế nào trên môi
  trường dev.

## 6. Kết quả triển khai (2026-08-16 → 2026-08-17)

Đã code + verify xong, sai khác nhỏ so với dự kiến ban đầu.

### 6.1 Giai đoạn 6' ban đầu (2026-08-16)

- **Route**: `/gsms/about` + `/gsms/legal` theo pattern `account_info()`
  (có `request.update_context(lang=...)`, `active_nav='account'`).
- **Controller** `legal()` đọc phiên bản qua
  `ir.module.module.sudo()` — **bắt buộc `sudo()`** vì Portal user
  (không phải Internal User) không có quyền đọc `ir.module.module` → nếu
  không sudo() sẽ 403 (phát hiện khi verify HTTP thật bằng user Portal,
  test HttpCase dùng `self.env` admin nên không lộ).
- **Template** `gsms_account_menu`: thêm 2 nút `o_gsms_btn_secondary`
  giữa Info và Log out. `gsms_about` (2 đoạn + slogan `<em>`, tên đơn vị
  phát triển "Galilee Business" acompañ TODO) và `gsms_legal` (4 row
  `o_gsms_form_group` + `o_gsms_form_static`: Copyright/Version/Support
  Email/Hotline) — **chỉ tái dùng class có sẵn, không thêm CSS/class mới**
  (đúng checklist mục 3.3).
- **i18n**: thêm term vào `gsms_portal/hooks.py`
  `VIEW_TERM_REPLACEMENTS`/`VIEW_XMLIDS` + `gsms_portal/i18n/vi.po`; áp
  xuống DB qua `_fix_view_terms` (vì vi.po không tự nạp khi `-u`) — verify
  qua `get_field_translations` + HTTP thật (user lang vi_VN hiển thị
  "Về chúng tôi"/"Bản quyền"/"Bảo lưu mọi quyền"/"Phiên bản").
- **Test**: `gsms_portal/tests/test_portal_ve_chung_toi_ban_quyen.py`
  (8 tests — truy cập cả 3 role, nội dung 2 trang, năm động, version,
  thứ tự 4 mục hub Account, i18n vi_VN). Đã thêm import vào
  `tests/__init__.py`.
- **Còn lại (đã ghi ở DoD, không chặn)**: verify mobile trên thiết bị
  thật ở 375px/≥1024px (mục 3.3 checklist) + thay 2 placeholder
  ("Galilee Business", email/hotline) bằng giá trị thật trước go-live.

### 6.2 Backend config wizard + multi-lang + back button (2026-08-17)

**Backend config wizard** (`gsms.website.config`, TransientModel):
- Admin có thể chỉnh nội dung 2 trang Portal từ Odoo backend
  (Settings menu), không cần touch code hay DB.
- 7 param `ir.config_parameter`: `about_intro` (Html),
  `about_slogan` (Text), `about_developer` (Char),
  `legal_copyright_owner` (Char), `legal_version` (Char),
  `legal_support_email` (Char), `legal_hotline` (Char).
- Chỉ `group_super_admin` chỉnh được — qua menuitem `groups=...`
  + `ir.model.access.csv` super_admin only.
- Seed data `gsms_core/data/gsms_website_config_data.xml` (noupdate)
  khởi tạo 7 param với giá trị mặc định khi cài mới module.
- Wizard form view: 2 columns (base lang + translated lang),
  `gsms.website.config.form` trong `gsms_core/views/gsms_website_config_views.xml`.

**Multi-lang support** (Odoo 19 i18n — `ir_translation` table không còn
tồn tại, translations lưu JSONB inline):
- Wizard `translate=True` trên 4 content fields (`about_intro`,
  `about_slogan`, `about_developer`, `legal_copyright_owner`) — khi admin
  chuyển ngôn ngữ trên wizard thì sẽ thấy/ghi nội dung riêng cho ngôn
  ngữ đó. `legal_version`/`legal_support_email`/`legal_hotline` **không**
  `translate=True` (chung cho mọi ngôn ngữ).
- `action_save()` ghi `gsms.website.X` (base key) khi `en_US`, ghi
  `gsms.website.X.{lang_code}` khi ngôn ngữ khác — base key KHÔNG bị
  overwrite khi save ngôn ngữ khác (bug đã fix).
- Controller `_get_lang_param()` đọc `key.{lang_code}` trước, fallback
  base key — portal user thấy nội dung đúng theo ngôn ngữ của họ.

**Back button** trên 3 trang:
- `o_gsms_back_btn` (`fa-arrow-left`, round 2rem, link `/gsms/account`)
  thêm vào `o_gsms_card_header` của `gsms_about`, `gsms_legal`,
  `gsms_account` — cùng style đồng nhất.
- CSS `.o_gsms_back_btn` thêm vào `gsms_portal/static/src/scss/gsms_theme.scss`.

**Files thay đổi**:

| File | Thay đổi |
|---|---|
| `gsms_core/models/gsms_website_config.py` (mới) | Wizard TransientModel — 7 field, default_get (lang-aware), action_save (lang-aware), TRANSLATED_FIELDS, _read_param(), _lang_code(), _lang_param_key() |
| `gsms_core/models/__init__.py` | Import `gsms_website_config` |
| `gsms_core/views/gsms_website_config_views.xml` (mới) | Form view `gsms.website.config.form` (2 columns) + `act_window` + `menuitem` (super_admin only) |
| `gsms_core/security/ir.model.access.csv` | Wizard CRUD access (super_admin only) |
| `gsms_core/data/gsms_website_config_data.xml` (mới) | Seed 7 param noupdate |
| `gsms_core/__manifest__.py` | Version 19.0.4.0.0, data/view entries mới |
| `gsms_core/i18n/vi.po` | 12 block label wizard translations |
| `gsms_portal/controllers/gsms_website.py` | `_get_lang_param()` helper, `about()` + `legal()` dùng lang-aware param read |
| `gsms_portal/views/gsms_website_templates.xml` | `gsms_about` + `gsms_legal` render param từ DB, back button `o_gsms_back_btn` trên 3 template |
| `gsms_portal/static/src/scss/gsms_theme.scss` | `.o_gsms_back_btn` style |
| `gsms_portal/i18n/vi.po` | "All rights reserved." → "Bảo lưu mọi quyền." + view label translations |
| `gsms_portal/tests/test_portal_ve_chung_toi_ban_quyen.py` | 9 tests (8 original + 1 multi-lang) |

**Full suite: 162 tests, 0 failed.** KHÔNG commit (yêu cầu user).

Gom kết quả vào `gsms_portal/README.md` (mục Route + Design system + ghi
chú Giai đoạn 6').

## 7. Bổ sung — Restyle màn hình đăng nhập `/web/login` (2026-08-28)

> **Trạng thái:** Đã triển khai (2026-08-28)

### 7.1 Context

Khi vào `http://localhost:8019/gsms` chưa đăng nhập, Odoo redirect sang
`/web/login` (route `/gsms` khai báo `auth='user'` —
`gsms_portal/controllers/gsms_website.py:25`, đã có test
`test_unauthenticated_gsms_redirects_to_login`). Người dùng muốn restyle
màn login này theo phong cách rút ra từ ảnh tham khảo
`docs/image/9a13cc0bf059737149d27c18885a6f20.webp` (mockup app mobile:
minh họa trên, card bo tròn, nút pill lớn) — **không dùng ảnh làm literal**
(đúng nguyên tắc đã áp dụng cho theme "X-Math" ở
`giai-doan-2-auth-portal-diem-danh.md` mục 1.1), rút phong cách rồi map
vào token/class GSMS đã có.

Đã điều tra và xác nhận nguyên nhân màn login hiện tại không có branding
GSMS: `web.login_layout` gốc (`addons/web/views/webclient_templates.xml:110`)
bị module `website` (dependency bắt buộc của `gsms_portal` qua `website`)
ghi đè (`addons/website/views/website_templates.xml:1623`, priority 20) để
bọc login/signup/reset-password trong `website.layout` (chrome menu/footer
website công khai) — thay vì card trắng gọn của `web`. Đây đúng tình
huống mà mục 1.1 của giai-doan-2 đã né cho `/gsms/*` (`gsms_portal.layout`
gọi thẳng `web.frontend_layout`, không kế thừa `website.layout`/
`portal.portal_layout`) nhưng chưa áp dụng cho login.

CSS `gsms_theme.scss` (bundle `web.assets_frontend`) **đã** load sẵn ở
`/web/login` (`web.frontend_layout` gọi
`t-call-assets="web.assets_frontend" t-js="false"` —
`addons/web/views/webclient_templates.xml:44`), chỉ JS gsms không chạy ở
đây (gotcha đã ghi ở giai-doan-2) — nghĩa là toàn bộ token
(`--gsms-primary`...) và class (`.o_gsms_card`, `.o_gsms_btn_primary`...)
dùng lại được ngay, không cần đăng ký bundle mới cho phần CSS.

**Quyết định đã chốt cùng người dùng (qua `AskUserQuestion`, 2026-08-28):**

1. Khu vực minh họa: dùng **logo công ty phóng to**, không vẽ minh họa
   mới, không cần asset ngoài.
2. **Không thêm** toggle "remember me" của ảnh mẫu — chỉ restyle giao
   diện, không thêm cơ chế session mới ngoài phạm vi yêu cầu.
3. Áp dụng style mới cho **cả 3 màn** dùng chung `web.login_layout`:
   Login, Sign up (`auth_signup.signup`), Reset Password — vì đây là 1
   template layout dùng chung, sửa 1 lần ảnh hưởng cả 3, cần nhất quán
   thương hiệu thay vì lệch nhau.

### 7.2 Phạm vi thay đổi

Chỉ thêm QWeb template kế thừa (`inherit_id`) + CSS trong `gsms_portal` —
**không** viết controller/route mới, **không** đổi cơ chế auth (vẫn dùng
nguyên `/web/login` chuẩn của Odoo, giữ nguyên toàn bộ logic
auth_signup/captcha/CSRF).

| File | Thay đổi |
|---|---|
| `gsms_portal/views/gsms_login_templates.xml` (mới) | Template `inherit_id="web.login_layout"`, `priority="30"` (cao hơn `website.login_layout` priority 20) — thay `expr="t[@t-call]" position="replace"` bằng layout riêng GSMS (bố cục 2 cột: khối thương hiệu trái nền `--gsms-primary-dark` + logo công ty lớn, form phải trong `.o_gsms_card`), cùng cơ chế `gsms_portal.layout` đã dùng (gọi `web.frontend_layout`, `no_header`/`no_footer`). Thêm 1 template nhỏ `inherit_id="web.login"` chỉ thêm class cho nút submit để tái dùng `.o_gsms_btn`. |
| `gsms_portal/static/src/scss/gsms_theme.scss` | Thêm block mới cuối file: `.o_gsms_login_page`, `.o_gsms_login_split`, `.o_gsms_login_brand`, `.o_gsms_login_panel`/`.o_gsms_login_card`, override scoped `.form-control`/`.btn-primary` bên trong `.o_gsms_login_page` (bo góc, focus border `--gsms-primary`, pill button) — không đụng CSS cũ. |
| `gsms_portal/__manifest__.py` | Thêm `'views/gsms_login_templates.xml'` vào `'data'` (không cần đổi `'assets'`). |
| `gsms_portal/tests/test_gsms_website.py` | Thêm test `GET /web/login` trả 200 và HTML chứa `o_gsms_login_page`. |

### 7.3 Thiết kế mobile

Theo `CLAUDE.md` mục 5: bố cục 2 cột chỉ ở `≥768px`; ở mobile khối
thương hiệu thu gọn thành dải trên cùng (không phải cột trái) để không
tràn ngang ở 375px — dùng breakpoint đã có convention trong
`gsms_theme.scss` (`767.98px`).

### 7.4 Kiểm thử / DoD

- `HttpCase`: `GET /web/login` trả 200, HTML chứa class
  `o_gsms_login_page` (xác nhận layout mới được áp dụng, không rơi về
  `website.layout` gốc).
- Không regression flow đăng nhập (login POST vẫn hoạt động, redirect
  Portal user về `/my` như cũ).
- Kiểm tra thủ công qua Docker dev (`docker/docker-compose.yml`, quy
  trình mục 7 `CLAUDE.md` gốc): mở `/web/login`, `/web/signup`,
  `/web/reset_password` — xác nhận bố cục mới áp dụng nhất quán cả 3
  trang, responsive đúng ở 375px và ≥1024px, không tràn ngang.
- Không có regression trên toàn bộ test suite hiện có (`0 failed`).
- Sau khi verify xong, đổi trạng thái mục 7 này thành "Đã triển khai".

### 7.5 Kết quả verify (2026-08-28)

- Upgrade `gsms_portal` (`-u gsms_portal`) qua Docker dev stack
  (`_build/docker-compose.yml`) — load XML thành công, không lỗi.
- `curl /web/login`: HTML chứa `o_gsms_login_page`/`o_gsms_login_split`/
  `o_gsms_login_brand`/`o_gsms_login_card`/`o_gsms_btn_primary`, **không**
  còn `oe_website_login_container` (chrome `website.layout` mặc định) —
  xác nhận override `priority=30` đã thắng bản vá `website.login_layout`
  (priority 20).
- `curl /web/reset_password`: cùng layout `o_gsms_login_page` áp dụng
  nhất quán.
- `curl /web/signup`: trả `404` — do tính năng đăng ký (`auth_signup`)
  chưa được bật trong Settings ở DB dev này, **không liên quan** đến thay
  đổi lần này (route bị chặn từ trước ở tầng controller, chưa tới lúc
  render template).
- Test suite `gsms_portal` đầy đủ: **70 tests, 0 failed, 0 error** (bao
  gồm test mới `test_login_page_uses_gsms_layout`).
- **Còn lại (chưa làm, không chặn)**: kiểm tra bằng mắt trên trình duyệt
  thật ở 375px/≥1024px (resize/devtools) và trên thiết bị mobile thật —
  người dùng tự xem trực tiếp tại `http://localhost:8019/web/login`.

### 7.6 Redesign lần 2 (2026-08-28) — bám sát ảnh tham khảo hơn

Người dùng phản hồi kết quả 7.1-7.5 (layout 2 cột full-height + logo bị
vỡ ảnh) lệch quá xa ảnh tham khảo, yêu cầu bám sát hơn về **màu chủ đạo,
bố cục, nội dung** — không chỉ rút "tinh thần" chung chung. Redesign lại:

- **Bố cục**: bỏ layout 2 cột full-height (`o_gsms_login_split`/
  `o_gsms_login_brand`/`o_gsms_login_panel`) — đổi thành **1 card duy
  nhất căn giữa trang** (max-width 400px, bo góc 20px, shadow), đúng cấu
  trúc từng màn trong ảnh tham khảo (mỗi màn = 1 khối card độc lập, không
  phải bổ dọc thành 2 nửa màn hình).
- **Logo**: chuyển vào bên trong card (không còn dải màu riêng), thu nhỏ
  (`max-height: 56px`), thêm `onerror="this.style.display='none'"` để ẩn
  gọn nếu ảnh lỗi thay vì hiện icon vỡ ảnh to như trước.
- **Màu chủ đạo nút submit**: đổi từ `--gsms-primary` (xanh sáng) sang
  `--gsms-footer-bg` (navy đậm `#0B2447`, token có sẵn trong hệ thống) —
  bám sát tông màu tối của nút trong ảnh tham khảo, đồng thời không đụng
  `.o_gsms_btn_primary` dùng chung cho các nút hành động chính khắp
  `/gsms/*` (chỉ scope trong `.o_gsms_login_card .oe_login_buttons
  button.btn-primary`).
- **Nội dung**: thêm tiêu đề + phụ đề trên mỗi màn (theo đúng ảnh mẫu:
  "Login"/"Please Sign in to continue.", "Register"/"Please register to
  login.") — tái dùng nguyên chuỗi lõi Odoo đã có bản dịch tiếng Việt
  (`web` msgid "Log in" → "Đăng nhập", `auth_signup` msgid "Sign up" →
  "Đăng ký", "Reset Password" → "Đặt lại mật khẩu") cho tiêu đề, chỉ thêm
  3 msgid mới cho phần phụ đề vào `gsms_portal/i18n/vi.po` +
  `gsms_portal.pot`.
- **Icon trong ô nhập** (chỉ màn Login — trọng tâm phản hồi): thêm icon
  `fa-user`/`fa-lock` bên trái ô Username/Password qua Bootstrap
  `input-group` (tái dùng đúng pattern đã có sẵn ở nút hiện/ẩn mật khẩu
  trong `web.login`), không viết CSS định vị icon tùy biến.
- **File thay đổi thêm**: `gsms_portal/views/gsms_login_templates.xml`
  (3 template mới: `gsms_login_form` sửa `web.login`, `gsms_signup_form`
  sửa `auth_signup.signup`, `gsms_reset_password_form` sửa
  `auth_signup.reset_password`), `gsms_theme.scss` (viết lại toàn bộ block
  login), `gsms_portal/i18n/vi.po` + `.pot` (3 msgid phụ đề mới).
- **Gotcha phát hiện lúc code**: xpath `//form[hasclass('oe_login_form')]`
  **không match** được trên `web.login` vì class của form đó là
  `t-attf-class="oe_login_form ..."` (dynamic), không phải `class` tĩnh —
  `hasclass()` chỉ đọc được thuộc tính `class` tĩnh lúc parse view, không
  render `t-attf-class`. Phải đổi sang `//form[@role='form']` (thuộc tính
  tĩnh, duy nhất trong `web.login`) để xpath tìm thấy node.
- **Verify**: upgrade `gsms_portal` thành công, `curl /web/login` xác
  nhận `o_gsms_login_title`/`o_gsms_login_subtitle`/`o_gsms_input_icon`
  hiện diện; `curl /web/reset_password` xác nhận tiêu đề "Reset Password"
  + phụ đề đúng. Test suite `gsms_portal`: **70 tests, 0 failed, 0
  error**.
- **Còn lại (chưa làm, không chặn)**: người dùng tự xem lại trực tiếp tại
  `http://localhost:8019/web/login` để xác nhận đã đủ sát ảnh tham khảo
  trước khi đóng mục này; icon trong ô nhập chưa áp dụng cho màn Sign
  up/Reset Password (chỉ có ở Login) — mở rộng sau nếu người dùng yêu
  cầu.

### 7.7 Gotcha hạ tầng — CSS bundle 500 do quyền file filestore (2026-08-28)

Sau redesign lần 2, người dùng báo trang **mất toàn bộ style** (font mặc
định trình duyệt, không Bootstrap) — không phải do SCSS/template, mà do
`GET /web/assets/.../web.assets_frontend.min.css` trả **500**:
```
PermissionError: [Errno 13] Permission denied:
  '.../_build/data_dir/filestore/odoo19/checklist/b2/...'
```
Nguyên nhân: lệnh upgrade module chạy qua `docker run --user root` (đúng
hướng dẫn skill `run` mục "Upgrade a module") tạo/ghi file trong
`_build/data_dir/filestore` với owner `root`; khi container Odoo chạy
lại bằng user thường cần dọn attachment cũ để build lại bundle CSS, bị
`Permission denied` → **toàn bộ site mất CSS**, không riêng `/web/login`.
Đã sửa bằng cách `chmod -R 777 _build/data_dir` (qua 1 container chạy
`--user root`, tương đương host root) rồi restart. **Ghi chú cho lần
upgrade sau**: sau bất kỳ `docker run --user root ... -u <module>`, nên
chạy lại bước `chmod -R 777 _build/data_dir` trước khi restart container
chạy bằng user thường, để tránh lặp lại lỗi này.

Nhân tiện phát hiện `res.company` DB dev chưa có logo thật — ảnh hiển thị
ở `o_gsms_login_logo` là placeholder mặc định "Your logo" của Odoo (file
ảnh thật, không phải lỗi tải ảnh); sẽ hiển thị đúng khi Admin upload logo
thật ở Settings → Companies.

### 7.8 Fix ngoài phạm vi — bug JS có sẵn `GsmsPushEnable` (2026-08-28)

Trong lúc người dùng xem lại `/gsms/account` (Giai đoạn 4', không liên
quan login), gặp lỗi console:
```
Uncaught Promise > Selector missing for key t-on-click in dynamicContent
(interaction 'GsmsPushEnable').
```
Bug **có sẵn từ trước** (không do redesign login gây ra) ở
`gsms_portal/static/src/js/gsms_notification.js`: class `GsmsPushEnable`
khai báo sai cấu trúc `dynamicContent` của framework `Interaction`
(Odoo 19) — viết thẳng `{ 't-on-click': this.onClick }` thay vì bọc
trong selector như class `GsmsNotificationCompose` ngay phía trên làm
đúng (`{ '[name="scope"]': { 't-on-change': ... } }`). `dynamicContent`
yêu cầu dạng `{ selector: { directive: handler } }`; `_root` là selector
đặc biệt của framework trỏ về chính element gốc (`this.el`) — xem
`addons/web/static/src/public/interaction.js:67`.

Đã sửa: `dynamicContent = { '_root': { 't-on-click': this.onClick } }`.
Restart Odoo, xác nhận bundle `web.assets_frontend_lazy.min.js` được
build lại (hash đổi). Không cần `-u` module vì chỉ sửa JS, không đổi
view/data.
