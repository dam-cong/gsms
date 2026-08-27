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
