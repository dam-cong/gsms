# Giai đoạn 10 — Portal Học sinh & Phụ huynh + Chọn vai trò trước đăng nhập

> **Trạng thái:** Đã triển khai (2026-08-29). Tài liệu này là **kế hoạch
> triển khai chi tiết** để bàn giao cho dev khác thực hiện.
>
> **Cập nhật 2026-08-31:** bước chọn vai trò gom 4 nút → 3 option xếp 2
> dòng: **Website** (Admin + Teacher → backend `/odoo`), **Mobile** (Admin
> + Teacher → Portal `/gsms`), **Parent / Student** (Student + Parent →
> `/student`). Các mục 1/2.4/4.1/4.2/7.1 bên dưới đã được chỉnh theo.

Tài liệu tham khảo bắt buộc đọc trước khi code:
[PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) mục 3/7,
[giai-doan-2-auth-portal-diem-danh.md](giai-doan-2-auth-portal-diem-danh.md),
[giai-doan-3-diem-hoc-ba.md](giai-doan-3-diem-hoc-ba.md),
[giai-doan-4-thong-bao.md](giai-doan-4-thong-bao.md),
[giai-doan-6-ve-chung-toi-ban-quyen.md](giai-doan-6-ve-chung-toi-ban-quyen.md)
mục 7 (restyle `/web/login`), [mobile-app.md](mobile-app.md) mục 6/9,
`CLAUDE.md` mục 1–9 (bắt buộc tuân theo toàn bộ, đặc biệt mục 3.1/3.2/6/9).

## 1. Bối cảnh

G0→G9 đã hoàn thiện Admin (Web Client gốc) và Portal cho **Giáo lý viên**
(`gsms_portal`, route `/gsms/*`). Portal cho **Học sinh** và **Phụ
huynh** được `PROJECT_OVERVIEW.md` mục 3 xác định là phạm vi chính thức
(không phải mở rộng tương lai), model/bảo mật đã xây từ Giai đoạn 1' và
có test, nhưng **chưa có route/QWeb template nào phục vụ 2 vai trò
này** — `mobile-app.md` mục 6 ghi rõ giới hạn, mục 9 đã chốt kỹ thuật
dùng route riêng `/student/*` (không tái dùng `/gsms/*`).

Bổ sung theo yêu cầu người dùng (đợt lên kế hoạch này): `/web/login`
thêm bước chọn vai trò trước khi hiện form đăng nhập, để giảm nhầm lẫn
lối vào — vẫn xác thực bằng tài khoản Odoo chuẩn, `role` chỉ là UX,
**không** dùng để cấp quyền. Từ 2026-08-31 gom thành 3 option xếp 2
dòng (Website / Mobile / Parent-Student) thay cho 4 nút như kế hoạch
gốc — xem mục 4.1.

## 2. Phạm vi đã chốt với người dùng

1. **Trang** cho Học sinh/Phụ huynh (dùng chung 1 cổng, đọc-only):
   Hồ sơ cá nhân/con em, Lịch học & điểm danh, Điểm/hạnh kiểm/học bạ,
   Thông báo (4/4 nhóm — không cắt bớt đợt này).
2. **Route riêng `/student/*`** (theo đúng quyết định đã ghi trong
   `mobile-app.md` mục 9), không tái sử dụng `/gsms/*`.
3. **Child switcher**: làm ngay từ đầu — Phụ huynh có thể có nhiều hơn
   1 con (`guardian_ids` là many2many), phải chọn được đang xem con nào.
4. **Chọn vai trò trước khi đăng nhập** ở `/web/login`: **3 option xếp 2
   dòng** (Website / Mobile / Parent-Student — gom từ 4 nút gốc, xem mục
   4.1). Nếu tài khoản đăng nhập thành công nhưng không thuộc đúng vai
   trò đã chọn → đăng xuất, quay lại bước chọn vai trò kèm thông báo lỗi
   (không tự động chuyển hướng sang vai trò thật của tài khoản).

## 3. Model & Security — 0 thay đổi ở `gsms_core`

Đã khảo sát trực tiếp code, xác nhận **đầy đủ và có test sẵn**, không
cần sửa gì ở `gsms_core/`:

- `gsms.student`: hồ sơ học sinh (`mshs`, `date_of_birth`, `gender`,
  `address`, `health_note`, `sacrament_ids`, `guardian_ids` — m2m →
  `res.partner`).
- `res.partner`: mở rộng `type='parent'`, `relationship`,
  `gsms_student_ids` (m2m ngược của `guardian_ids`).
- `res.users.student_id` (m2o `gsms.student`) — nhận diện tài khoản
  Học sinh. **Phụ huynh không có field riêng** trên `res.users` — dùng
  thẳng `user.partner_id` (chính là 1 trong các `guardian_ids`).
- `gsms.session`/`gsms.session.instance`/`gsms.attendance`,
  `gsms.grade`/`gsms.conduct`/`gsms.report.card`: đã có `ir.rule` scope
  riêng cho `group_student`/`group_parent`, ví dụ:
  - Student: `[('student_id', '=', user.student_id.id)]` (hoặc qua
    `enrollment_ids`/`session_id` tuỳ model).
  - Parent: `[('student_id.guardian_ids', '=', user.partner_id.id)]`.
- `ir.model.access.csv`: Student/Parent có quyền **read-only** (`1,0,0,0`)
  trên toàn bộ model liên quan.
- `res.groups`: `group_student`, `group_parent` (cùng `group_teacher`)
  đã có `implied_ids → base.group_portal` trong
  `gsms_core/security/gsms_groups.xml`.

**Nguyên tắc bắt buộc khi viết route mới**: luôn `search([])` (không
domain thủ công) và để `ir.rule` tự lọc — đúng `CLAUDE.md` mục 3.2, đã
là convention xuyên suốt `gsms_website.py`.

**Tài khoản demo có sẵn để test** (`docs/account-demo.md`, mật khẩu
chung `demo12345`): `hocsinh_an`, `hocsinh_mai` (Student — mỗi người 1
tài khoản riêng), `phuhuynh_an`, `phuhuynh_mai` (Parent).
⚠️ Cần kiểm tra lại lúc code xem trong dữ liệu demo đã có phụ huynh nào
có **từ 2 con trở lên** chưa (để test được child switcher thật) — nếu
chưa, bổ sung thêm 1 bản ghi demo trong `_seed_demo*.py` liên quan
(hỏi người dùng trước khi sửa file seed, theo `CLAUDE.md` mục 8).

## 4. Kiến trúc — Bước chọn vai trò trước đăng nhập (`/web/login`)

### 4.1 Template (sửa `gsms_portal/views/gsms_login_templates.xml`)

File này đã restyle `/web/login` ở Giai đoạn 6' (template
`gsms_login_layout` bọc `web.login_layout`, `gsms_login_form` kế thừa
`web.login`). Bổ sung:

- Đọc query param ngay đầu template: `t-set="role"
  t-value="request.params.get('role')"`.
- Khối **chọn vai trò** (3 thẻ, tái dùng class `o_gsms_card`/
  `o_gsms_btn` có sẵn trong `gsms_theme.scss` — chỉ thêm rule
  `o_gsms_login_role_btn_wide` cho thẻ thứ 3 full-width):
  hiện khi `t-if="not role"`, mỗi thẻ là `<a>` trỏ
  `/web/login?role=website|mobile|parent_student`, xếp 2 dòng
  (`[Website][Mobile]` / `[Parent / Student]` full-width):
  - `role=website` — Admin (super_admin/school_admin/cha_xu/truong_xu_doan)
    **+ Teacher** → vào backend `/odoo` (không override redirect).
  - `role=mobile` — Admin + Teacher → Portal `/gsms`.
  - `role=parent_student` — Student + Parent → `/student`.
- Khối **form đăng nhập hiện tại** (`o_gsms_login_head` + input
  group username/password đã có sẵn trong `gsms_login_form`): bọc
  `t-if="role"`, thêm:
  - `<input type="hidden" name="role" t-att-value="role"/>` bên trong
    `<form role="form">` để POST giữ lại lựa chọn.
  - Link "Quay lại" trỏ `/web/login` (bỏ toàn bộ query) để về bước 1.
  - Khối thông báo lỗi khi `request.params.get('error') ==
    'role_mismatch'`: "Tài khoản này không thuộc vai trò bạn đã chọn,
    vui lòng chọn lại." (viết source string tiếng Anh qua `_()`/`t-esc`
    dịch chuẩn theo `CLAUDE.md` mục 1, không hardcode tiếng Việt).

### 4.2 Controller mới (`gsms_portal/controllers/gsms_login.py`)

Kế thừa `odoo.addons.web.controllers.home.Home`, override route có sẵn
`web_login` bằng `@http.route()` rỗng (pattern chuẩn Odoo khi 1 module
khác muốn chèn logic vào route đã khai báo ở module khác, không khai
route mới):

```python
# -*- coding: utf-8 -*-
from odoo import http
from odoo.addons.web.controllers.home import Home
from odoo.http import request

_ROLE_GROUPS = {
    'website': (
        'gsms_core.group_super_admin', 'gsms_core.group_school_admin',
        'gsms_core.group_cha_xu', 'gsms_core.group_truong_xu_doan',
        'gsms_core.group_teacher',
    ),
    'mobile': (
        'gsms_core.group_super_admin', 'gsms_core.group_school_admin',
        'gsms_core.group_cha_xu', 'gsms_core.group_truong_xu_doan',
        'gsms_core.group_teacher',
    ),
    'parent_student': ('gsms_core.group_student', 'gsms_core.group_parent'),
}
_ROLE_REDIRECT = {'mobile': '/gsms', 'parent_student': '/student'}


class GsmsLogin(Home):

    @http.route()
    def web_login(self, redirect=None, **kw):
        role = kw.get('role')
        response = super().web_login(redirect=redirect, **kw)
        if request.httprequest.method == 'POST' and role and request.session.uid:
            groups = _ROLE_GROUPS.get(role, ())
            if groups and not any(request.env.user.has_group(g) for g in groups):
                request.session.logout(keep_db=True)
                return request.redirect('/web/login?role=%s&error=role_mismatch' % role)
            target = _ROLE_REDIRECT.get(role)
            if target:
                return request.redirect(target)
        return response
```

Lưu ý khi code thật: kiểm tra lại chữ ký chính xác của
`Home.web_login` trong Odoo 19 (`odoo/addons/web/controllers/home.py`)
trước khi override — code trên là thiết kế tham khảo, không phải final
(vd. có thể cần xử lý thêm case GET có `error` từ base để không đè mất
thông báo lỗi sai mật khẩu gốc của Odoo).

- **Website** (`role=website`): không override redirect — giữ hành vi mặc
  định Odoo (Internal User vào thẳng backend), áp dụng cho cả Admin và
  Teacher.
- **`request.session.logout(keep_db=True)`**: xem lại API chính xác
  của `logout()` trong Odoo 19 lúc code (tham số có thể khác).

### 4.3 Đăng ký file

Thêm `gsms_portal/controllers/gsms_login.py` vào
`gsms_portal/controllers/__init__.py`.

## 5. Kiến trúc — Portal Học sinh & Phụ huynh (`/student/*`)

### 5.1 File mới

- `gsms_portal/controllers/gsms_student_portal.py` (class
  `GsmsStudentPortal`) — tách khỏi `gsms_website.py` (chỉ dành Teacher),
  tránh đụng code đang chạy tốt.
- `gsms_portal/views/gsms_student_portal_templates.xml`.

Mọi route: `type='http', auth='user', website=True, sitemap=False`, mở
đầu bằng `request.update_context(lang=request.env.user.lang)` — đúng
pattern `gsms_website.py`. Resolve theo id luôn dùng
`env['model'].search([('id', '=', x)])`, không `browse().exists()` —
tránh lộ `AccessError` 500 (đúng convention đã áp dụng toàn bộ
`gsms_website.py`).

### 5.2 Chọn học sinh hiện tại (child switcher)

Helper dùng chung, đặt trong `GsmsStudentPortal`:

```python
def _get_current_student(self, student_id=None):
    allowed = request.env['gsms.student'].search([])  # ir.rule tự lọc
    if student_id:
        try:
            student_id = int(student_id)
        except (TypeError, ValueError):
            student_id = None
    if student_id and student_id in allowed.ids:
        request.session['gsms_student_portal_student_id'] = student_id
        return allowed.filtered(lambda s: s.id == student_id)
    saved_id = request.session.get('gsms_student_portal_student_id')
    if saved_id and saved_id in allowed.ids:
        return allowed.filtered(lambda s: s.id == saved_id)
    if len(allowed) == 1:
        return allowed
    return request.env['gsms.student']  # rỗng -> route tự render khối chọn con
```

- Không cần domain thủ công nào khác — bảo mật do `ir.rule` đảm nhiệm;
  helper chỉ lo UX chọn/nhớ lựa chọn qua `request.session`.
- Mọi route dưới đây gọi `student = self._get_current_student(kwargs.get('student_id'))`
  đầu hàm; nếu `not student` (nhiều con, chưa chọn) → render 1 template
  dùng chung "chọn con" (danh sách `allowed` + link
  `?student_id=<id>`) thay vì nội dung trang.

### 5.3 Danh sách trang & route

| Nhóm | Route | Nội dung | Nguồn dữ liệu |
|---|---|---|---|
| Trang chủ | `GET /student` | Card tổng quan học sinh đang chọn + lối vào 4 nhóm | `gsms.student` đang chọn |
| Hồ sơ | `GET /student/profile` | mshs, ngày sinh, giới tính, nơi sinh, địa chỉ, `sacrament_ids`, danh sách `guardian_ids` (đọc-only) | `gsms.student` |
| Tài khoản | `GET /student/account` | Hub (giống `gsms_account_menu` của Teacher): avatar + tên + menu Info/About Us/Copyright/Feedback/Đăng xuất — **không** còn form sửa ngôn ngữ/avatar ở đây | `res.users` |
| Tài khoản | `GET/POST /student/account/info` | Trang Info (cập nhật 2026-08-31, y hệt trang Info Teacher `gsms_account`): avatar, Language, Full Name, Phone, Email, Login (đọc-only), Save — sửa **hồ sơ của chính user đang đăng nhập** qua `res.partner` (với Parent chính là guardian, `sudo()`) + lang/avatar trên `res.users` theo pattern `account_update` của Teacher; **không ghi** `gsms.student`; POST đổi ngôn ngữ → redirect `/vi/student/account/info` | `res.partner`, `res.users` |
| Lịch & điểm danh | `GET /student/schedule` | Lịch tuần các lớp học sinh đang enroll | `gsms.session` qua `enrollment_ids` |
| Lịch & điểm danh | `GET /student/attendance` | Lịch sử điểm danh theo kỳ (chọn `term_id`, tái dùng logic `_get_class_term`/`_get_current_term` từ `gsms_website.py` — copy hoặc factor ra helper dùng chung nếu tiện) | `gsms.attendance` |
| Điểm/hạnh kiểm/học bạ | `GET /student/grades` | Điểm theo môn/kỳ, đọc-only (giao diện tương tự bảng điểm Teacher nhưng bỏ input) | `gsms.grade` |
| Điểm/hạnh kiểm/học bạ | `GET /student/report-card` | Chỉ hiện học bạ `state == 'approved'` (ẩn draft/submitted — Student/Parent không cần thấy trạng thái nội bộ duyệt): hạnh kiểm, `average_score`, `academic_rank`, `conclusion` | `gsms.report.card`, `gsms.conduct` |
| Thông báo | *(tái dùng, không tạo mới)* `/gsms/notifications`, `/gsms/notifications/<id>` | Đã role-agnostic, đã test (đọc qua `mail.notification` theo `partner_id`) | — |

### 5.4 Nav & layout dùng chung

- **Không tách layout riêng** — `gsms_portal.layout` hiện có (trong
  `gsms_website_templates.xml`) là shell dùng chung (header/asset/
  footer). Sửa nav item (subnav trên + bottom tab bar) rẽ nhánh theo
  vai trò ngay trong template đó:
  - `t-if="request.env.user.has_group('gsms_core.group_teacher') and not <admin groups>"`
    (tái dùng đúng điều kiện đang có trong `_is_teacher()`): giữ nguyên
    nav Teacher (Home/Classes/Notifications/Account + FAB điểm danh
    nhanh).
  - `t-elif="request.env.user.has_group('gsms_core.group_student') or
    request.env.user.has_group('gsms_core.group_parent')"`: nav trỏ
    `/student`, `/student/schedule`, `/gsms/notifications`,
    `/student/account` — **không có FAB**.
- **Entry point tại `/my`**: mở rộng template `portal_my_home_gsms`
  (`gsms_website_templates.xml`, khoảng dòng 1088) — thêm 1 khối
  `t-elif="request.env.user.student_id or
  request.env.user.has_group('gsms_core.group_parent')"` dùng lại
  `portal.portal_docs_entry` với `url = '/student'`. Đây là lối vào dự
  phòng (người vào `/my` trực tiếp không qua bước chọn vai trò ở mục 4);
  lối vào chính sau khi làm mục 4 là redirect thẳng sau đăng nhập.

### 5.5 File cần tạo/sửa (tổng hợp)

| File | Thay đổi |
|---|---|
| `gsms_portal/controllers/gsms_student_portal.py` | **Mới** — toàn bộ route mục 5.3 |
| `gsms_portal/views/gsms_student_portal_templates.xml` | **Mới** — template cho các route trên |
| `gsms_portal/controllers/gsms_login.py` | **Mới** — mục 4.2 |
| `gsms_portal/controllers/__init__.py` | Thêm import file mới |
| `gsms_portal/views/gsms_login_templates.xml` | Sửa — thêm bước chọn vai trò (mục 4.1) |
| `gsms_portal/views/gsms_website_templates.xml` | Sửa — rẽ nhánh nav trong `gsms_portal.layout` (mục 5.4) + mở rộng `portal_my_home_gsms` |
| `gsms_portal/__manifest__.py` | Thêm file template mới vào `data` |
| `gsms_portal/i18n/vi.po` | Bổ sung bản dịch label mới (export lại `.pot`, verify qua DB — xem gotcha i18n ở `giai-doan-3`/`giai-doan-9`) |
| `gsms_portal/tests/test_giai_doan_10_student_portal.py` | **Mới** — test theo mục 6 |
| `gsms_core/` | **Không sửa** — model/security đã đủ (mục 3) |

## 6. Kế hoạch triển khai chi tiết (thứ tự đề xuất)

1. **Bước chọn vai trò ở `/web/login`** (mục 4) — làm trước vì độc lập,
   không phụ thuộc route `/student/*`, dễ verify riêng.
2. **Controller + helper `_get_current_student`** (mục 5.1/5.2) — chưa
   cần template, viết trước để test bằng `jsonrpc`/unit test resolver
   nếu muốn.
3. **Route `/student` (trang chủ) + template chọn con** — verify child
   switcher hoạt động đúng với tài khoản demo Parent nhiều con trước
   khi làm tiếp các trang khác (mục 3 lưu ý bổ sung data demo nếu
   thiếu).
4. **Route Hồ sơ + Tài khoản** (`/student/profile`, `/student/account`).
5. **Route Lịch & điểm danh** (`/student/schedule`, `/student/attendance`).
6. **Route Điểm/hạnh kiểm/học bạ** (`/student/grades`, `/student/report-card`).
7. **Nav rẽ nhánh + entry point `/my`** (mục 5.4) — làm sau cùng khi
   route đã có đủ để trỏ tới.
8. **i18n**: export `.pot`, dịch `vi.po`, verify qua DB thật (không chỉ
   tin file `.po` — gotcha đã lặp lại nhiều lần, xem `giai-doan-3`).
9. **Test + verify bằng mắt** (mục 7).

## 7. Kiểm thử

### 7.1 Bước chọn vai trò

- `GET /web/login` (không param) → thấy 3 thẻ (2 dòng), không thấy form.
- `GET /web/login?role=parent_student` → thấy form + link "Quay lại".
- Đăng nhập đúng tài khoản Student với `role=parent_student` → redirect
  `/student`.
- Đăng nhập tài khoản Giáo lý viên nhưng chọn `role=parent_student` → bị
  đăng xuất, redirect `/web/login?role=parent_student&error=role_mismatch`,
  thấy thông báo lỗi.
- Tài khoản Admin/Teacher chọn `role=website` → vào backend `/odoo` bình
  thường, không bị ảnh hưởng bởi override; chọn `role=mobile` → Portal
  `/gsms` (test không regression cho login Admin/Teacher hiện có).

### 7.2 Portal Học sinh/Phụ huynh

Dùng tài khoản demo (`docs/account-demo.md`):

- Student (`hocsinh_an`) chỉ thấy đúng hồ sơ/điểm/điểm danh của chính
  mình — thử truyền `?student_id=<id của học sinh khác>` phải **không**
  có tác dụng (vẫn giữ đúng học sinh của mình, vì `id` đó không nằm
  trong `allowed.ids` do `ir.rule`).
- Parent có ≥ 2 con: switcher hiện đủ danh sách con, đổi `student_id`
  đổi đúng nội dung; không đọc được dữ liệu học sinh ngoài
  `guardian_ids` của mình (test tương tự truyền `student_id` không hợp
  lệ).
- `/student/report-card` chỉ hiện bản `approved`, ẩn `draft`/`submitted`.
- Cả 2 vai trò **không** vào được các route ghi dữ liệu của Teacher
  (`/gsms/classes/.../grades/save`, `/conduct/save`,
  `/report-cards/<id>/submit`) — đã bị chặn sẵn bởi `_can_manage_grades()`
  hiện có trong `gsms_website.py`, chỉ cần viết test xác nhận lại (không
  sửa hàm đó).
- `/gsms/notifications` vẫn hoạt động bình thường cho cả 2 vai trò
  (không có thay đổi, chỉ test không regression).

### 7.3 Lệnh chạy test (theo `CLAUDE.md` mục 7)

```bash
docker compose -f docker/docker-compose.yml stop gsms-odoo
docker compose -f docker/docker-compose.yml run --rm gsms-odoo odoo \
  -d gsms-dev -u gsms_core,gsms_portal --test-enable --stop-after-init
docker rm -f gsms-odoo; docker compose -f docker/docker-compose.yml up -d gsms-odoo
```

### 7.4 Kiểm tra bằng mắt (bắt buộc trước khi coi "Đã triển khai")

- Mobile trước (375px), sau đó desktop (≥ 1024px) — không tràn ngang.
- Đăng nhập bằng cả 4 loại tài khoản demo qua bước chọn vai trò mới,
  xác nhận redirect đúng và giao diện `/student/*` hiển thị đúng dữ
  liệu.

## 8. Tiêu chí hoàn thành (DoD)

- 4 vai trò đăng nhập đúng luồng chọn vai trò, redirect đúng đích, sai
  vai trò bị chặn và báo lỗi rõ ràng.
- Student/Parent xem được đủ 4 nhóm trang (mục 5.3), đọc-only, đúng
  phạm vi dữ liệu của mình/con em (verify bằng `ir.rule` sẵn có, không
  thêm domain thủ công).
- Parent nhiều con dùng được child switcher, nhớ lựa chọn giữa các
  trang trong cùng phiên đăng nhập.
- Không regression Portal Teacher hiện có (`/gsms/*`) và luồng đăng
  nhập Admin.
- Test suite `gsms_core`/`gsms_portal` chạy `0 failed`.
- i18n verify qua DB (không chỉ tin `.po`).
- Đã kiểm tra bằng mắt trong browser thật (mục 7.4).
- Cập nhật dòng trạng thái đầu file này thành `Đã triển khai` kèm ngày,
  ghi chú sai khác so với kế hoạch nếu có (đúng `CLAUDE.md` mục 6).

---

## Kết quả triển khai (2026-08-29)

Đã code đầy đủ theo kế hoạch và verify (không còn là "Dự thảo"):

- **Tệp mới:** `controllers/gsms_common.py` (`GsmsPortalTermMixin`),
  `controllers/gsms_login.py` (override `web_login` + `_ROLE_GROUPS`/
  `_ROLE_REDIRECT`), `controllers/gsms_student_portal.py`
  (`GsmsStudentPortal`), `views/gsms_student_portal_templates.xml`,
  `tests/test_giai_doan_10_student_portal.py`.
- **Sửa đổi:** `views/gsms_login_templates.xml` (role selector + hidden
  role), `views/gsms_website_templates.xml` (`gsms_portal.layout` rẽ
  nhánh nav Teacher vs Student/Parent, ẩn FAB/Quick Actions modal,
  `portal_my_home_gsms` thêm nhánh student/parent),
  `static/src/scss/gsms_theme.scss` (SCSS login role + student portal),
  `hooks.py` (`VIEW_TERM_REPLACEMENTS`), `i18n/vi.po` + `.pot`,
  `controllers/gsms_website.py` (kế thừa mixin dùng chung term).
- **Verify:**
  - `-u gsms_portal` load thành công (các template `gsms_portal.student_*`
    tồn tại trong DB).
  - Test suite `gsms_portal`: **0 failed, 0 error(s) của 126 tests** —
    gồm 16 test mới của Giai đoạn 10.
  - HTTP smoke `/web/login`: hiện đúng role selector; SCSS bundle
    `web.assets_frontend` compile 200, có đủ class G10 mới.
  - **Kiểm tra bằng mắt qua HTTP thật** (4 loại account trên DB dev): đã
    xác nhận redirect đúng đích (student/parent→`/student`,
    teacher→`/gsms`, admin→`/web`); sai vai trò → `role_mismatch` và bị
    chặn; student/parent chỉ thấy dữ liệu của mình/con (hồ sơ, lịch, điểm,
    học bạ), không lọt dữ liệu học sinh khác; student `404` khi vào
    `/gsms/notifications/new`; teacher `404` khi vào `/student`; trang
    student render đủ bottom-tabbar + nút "Chuyển" (switch child) và
    KHÔNG hiển thị bất kỳ route/UI nào của Teacher; học bạ chỉ hiện
    `approved` (rỗng khi chưa duyệt); không có lỗi server trong log.
- **Sai khác / ghi chú so với kế hoạch:**
  - Test G4 cũ `test_student_cannot_submit_new_notification` vốn lấy csrf
    token từ modal Quick Attendance trên `/gsms` — từ G10 modal này đã ẩn
    với student/parent nên test lấy token từ `/student/account/info` thay
    thế (từ 2026-08-31 trang `/student/account` là hub không còn form POST
    — nguồn token dời sang trang Info) (giữ nguyên mục đích: student vẫn bị
    chặn POST tới
    `/gsms/notifications/new`). Không sửa model/route.
  - Template id dùng prefix `gsms_portal.` (không phải
    `gsms_student_portal.`) cho khớp tên module.
  - **Chỉ mật khẩu demo là tạm thời:** để đăng nhập thật bằng mắt, đã set
    lại mật khẩu các tài khoản demo (`hocsinh_an`, `hocsinh_mai`,
    `phuhuynh_an`, `phuhuynh_mai`, `giaovien`, `admin`) = **login** trên DB
    dev `gsms-dev` (được người dùng cho phép). Nếu cần khôi phục mật khẩu
    gốc thì đặt lại trên DB dev.
  - **Follow-up sửa lỗi (2026-08-29):** nút quay lại trên 2 trang "Về chúng
    tôi" (`/gsms/about`) và "Bản quyền" (`/gsms/legal`) vốn hardcode
    `href="/gsms/account"` (trang tài khoản của Teacher) nên student/parent
    từ `/student/account` bấm vào About Us/Copyright rồi quay lại bị đưa
    nhầm sang `/gsms/account`. Đã sửa `gsms_about`/`gsms_legal` rẽ nhánh
    theo vai trò: student/parent → `/student/account`, teacher →
    `/gsms/account` (cùng biểu thức `has_group` như layout). Thêm test
    `test_about_legal_back_button_scoped_by_role` vào
    `test_portal_ve_chung_toi_ban_quyen.py`.
  - **Follow-up đóng gap demo phụ huynh ≥2 con (2026-08-29):** cảnh báo ⚠️
    ở mục 3 đã xử lý — dữ liệu demo trước đó mỗi phụ huynh chỉ có 1 con
    nên child switcher chưa verify được bằng mắt qua tài khoản demo thật
    (chỉ verify qua unit test tự dựng dữ liệu). Đã sửa `_seed_demo_accounts.py`
    (`parent_accounts` nhận list học sinh thay vì 1 học sinh) và thêm demo
    `phuhuynh_2con` (Trần Văn Bình — 2 con khác lớp: Trần Minh Quân/Khai
    Tâm 1, Trần Ngọc Ánh/Rước Lễ 1, xem `docs/account-demo.md` mục 5). Đã
    verify bằng mắt qua HTTP thật trên DB dev: màn chọn con hiện đúng 2
    con, chọn từng con thì Hồ sơ/Lịch/Điểm danh/Điểm đổi đúng theo lớp
    tương ứng, nút "Switch" (`?reset=1`) quay lại đúng màn chọn con. Test
    suite chạy lại: `0 failed, 0 error(s) of 321 tests`.
  - **Follow-up ngôn ngữ — vá thiếu bản dịch + đổi cơ chế theo URL
    (2026-08-29):** người dùng báo `/vi/student/account` hiện toàn tiếng
    Anh. Nguyên nhân: view `gsms_portal.student_account` (và ~29 template
    khác trong `gsms_portal`, gồm cả tính năng Feedback/Nhắn tin) chưa
    từng được đưa vào `vi.po` — đã export lại `.pot` bằng
    `odoo i18n export`, merge giữ bản dịch cũ theo msgid, dịch bổ sung
    phần thiếu. Đồng thời đổi hẳn cơ chế xác định ngôn ngữ Portal sang
    theo URL chuẩn Odoo (`/` = `en_US`, `/vi/...` = `vi_VN`) thay vì ép
    theo `res.users.lang` như trước — chi tiết đầy đủ (lý do, thiết kế,
    verify) ghi ở `docs/giai-doan-2-auth-portal-diem-danh.md` mục 10 (nơi
    quyết định cũ được chốt ban đầu). Cũng tiện sửa 1 bug nhỏ phát hiện
    qua đợt audit này: avatar chữ cái đầu ở `/student` hiện tooltip literal
    "student.name" thay vì tên thật (`t-attf-title` thiếu `#{}` → đổi
    `t-att-title`).
  - **Follow-up bỏ tab "Schedule" trùng lặp trên nav (2026-08-29):**
    người dùng báo tab "Lịch học" trên subnav desktop và bottom tab bar
    mobile (`gsms_portal.layout`) bị trùng vì trang chủ Student/Parent
    đã có sẵn ô lưới "Lịch học" (cùng 3 ô Điểm danh/Điểm số/Học bạ —
    3 ô này không có tab riêng trên nav, chỉ Schedule có, không nhất
    quán). Đã bỏ khối `<a href="/student/schedule">` khỏi cả
    `o_gsms_subnav` và `o_gsms_bottom_tabbar` — Student/Parent giờ có 4
    tab (Home/Messages/Notifications/Account), vào Lịch học qua ô lưới
    trang chủ hoặc nút "Back" từ trang con. Route `/student/schedule`
    không đổi. Verify: `0 failed, 0 error(s) of 321 tests`.
  - **Follow-up nhãn Selection chưa dịch — "Wednesday" ở Lịch học
    (2026-08-29):** người dùng báo thứ trong tuần vẫn tiếng Anh dù
    `ir.model.fields.selection` của `gsms.session.weekday` đã có sẵn bản
    dịch (`Thứ Hai`...`Chủ Nhật`, set từ trước qua ORM theo gotcha đã
    biết ở `CLAUDE.md` mục 7). Nguyên nhân: `gsms_student_portal.py`
    route `schedule()` đọc nhãn qua `_fields['weekday'].selection` —
    thuộc tính TĨNH trả về đúng list gốc viết trong code Python
    (`gsms_core/models/gsms_session.py: WEEKDAYS`), bỏ qua hoàn toàn bản
    dịch đã lưu. Cách đúng là gọi `_fields['weekday']._description_selection(env)`
    (API chính thức của Odoo để lấy nhãn Selection đã dịch theo
    `env.context['lang']`). Rà soát phát hiện thêm 3 chỗ cùng lỗi trong
    `report_card()` (`academic_rank`, `gsms.conduct.state`,
    `conclusion`) — đã sửa cả 4. Verify: `/vi/student/schedule` hiện
    đúng "Thứ Tư"; test suite `0 failed, 0 error(s) of 321 tests`.
  - **Follow-up gom bước chọn vai trò 4 nút → 3 option xếp 2 dòng
    (2026-08-31):** theo yêu cầu người dùng, `/web/login` gom 4 nút
    (Admin/Teacher/Student/Parent) thành 3 option: **Website** (Admin +
    Teacher → backend `/odoo`), **Mobile** (Admin + Teacher → Portal
    `/gsms`), **Parent / Student** (Student + Parent → `/student`) — thẻ
    thứ 3 full-width chiếm trọn dòng 2. Sửa: `gsms_login.py`
    (`_ROLE_GROUPS`/`_ROLE_REDIRECT`), `gsms_login_templates.xml`,
    `gsms_theme.scss` (`.o_gsms_login_role_btn_wide`), `hooks.py`,
    `i18n/vi.po`/`.pot`, 2 bộ test (redirect `parent_student` → `/student`,
    `mobile` → `/gsms`, `website` → backend; mismatch khi Student chọn
    `website`/`mobile`).
    Verify (2026-08-31): test suite `gsms_portal`/`gsms_core` chạy
    `0 failed, 0 error(s) of 333 tests`; HTTP thật `http://localhost:8021`
    → `/web/login` hiện đủ 3 nút (thẻ `Parent / Student` full-width);
    `arch_db` view `gsms_portal.gsms_login_form` xác nhận 3 link
    `role=website|mobile|parent_student` + class `o_gsms_login_role_btn_wide`.
    **Ghi chú môi trường (DB mới `gsms-dev` cần khi chạy test):** nếu tạo
    DB mới thì `vi_VN` phải được bật đầy đủ 3 bước thì suite mới xanh —
    (1) activate lang, (2) nạp bản dịch module qua
    `models._update_translations(['vi_VN'])`, (3) thêm `vi_VN` vào
    `website.language_ids` (m2m `website_lang_rel`) — nếu không, các test
    i18n tiếng Việt (`test_vietnamese_translations_applied`,
    `test_account_update_writes_teacher_profile_and_lang`) fail vì
    `/vi/...` bị 404/luôn render `en_US`.
  - **Follow-up trang Info Portal Student/Parent (2026-08-31):** theo yêu
    cầu người dùng, thêm trang `GET/POST /student/account/info` (giống
    trang Info Teacher `/gsms/account/info`) để Student/Parent sửa hồ sơ
    của CHÍNH mình: avatar, Language, Full Name, Phone, Email, Login
    (đọc-only), Save — ghi vào `res.partner` (`sudo()`, với Parent chính là
    guardian) + lang/avatar trên `res.users` (pattern `account_update`
    Teacher), **không** ghi `gsms.student`; đổi ngôn ngữ → redirect
    `/vi/student/account/info`. Hub `/student/account` đổi thành menu thuần
    giống `gsms_account_menu` (Info là nút chính + About Us/Copyright/
    Feedback/Log out) — bỏ hẳn form ngôn ngữ/avatar khỏi hub. Label dùng
    đúng msgid có sẵn (Info/Full Name/Phone/Email/Language/Login/Save) nên
    không cần bản dịch mới. Controller:
    `gsms_portal/controllers/gsms_student_portal.py`
    (`account`, `account_info`, `account_info_update`); template mới:
    `gsms_portal.student_account_info` (`gsms_student_portal_templates.xml`).
    Test: `test_account_hub_shows_menu_without_lang_form`,
    `test_account_info_shows_form_for_student_and_parent`,
    `test_account_info_updates_partner_and_lang`,
    `test_teacher_cannot_access_student_account_info` (file
    `test_giai_doan_10_student_portal.py`); nguồn csrf trong
    `test_giai_doan_4_notification_portal.py::test_student_cannot_submit_new_notification`
    dời sang `/student/account/info`. Không cần migration (chỉ thêm route/
    template).

