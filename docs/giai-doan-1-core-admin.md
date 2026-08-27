# Giai đoạn 1' — Core addon + Admin

> **Trạng thái:** Đã triển khai (2026-08-11) — xem mục 6 (Kết quả)

Tài liệu tham khảo: [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) (nghiệp
vụ, mục 4/6), `CLAUDE.md` mục 3.1 (bảng tận dụng Odoo base),
`gsms_core/README.md` (module đã scaffold sẵn từ Giai đoạn 0).

## 1. Context

`gsms_core` đã tồn tại từ Giai đoạn 0 với model demo `gsms.student` tối
giản (chỉ `name`, `company_id`) và 2 group demo. Giai đoạn này xây đầy
đủ model nghiệp vụ + RBAC 7 vai trò + import Excel thật, thay cho bản
demo.

**Khoảng trống cần lưu ý**: danh mục permission/group cũ (~50 slug,
`role-system-plan.md`) đã thất lạc — permission catalog **thiết kế lại
từ đầu** ở giai đoạn này dựa trên phạm vi chức năng ở
`PROJECT_OVERVIEW.md` mục 4 và 6.

## 2. Model nghiệp vụ

Các quyết định thiết kế dưới đây đã trao đổi và chốt với người dùng
(2026-08-11), khác/bổ sung so với bản phác thảo ban đầu:

| Model | Loại | Ghi chú |
|---|---|---|
| School | `res.company` (native) | Không tạo model riêng |
| Level (Khối) | `gsms.level` | Mới — nhóm phân loại, không có "trưởng khối". **Có `company_id`** (mỗi trường tự quản lý danh sách khối riêng), nhưng ship kèm **dữ liệu mẫu chung** để trường mới có sẵn danh sách khởi điểm, admin tự chỉnh sau — xem mục 2.1 |
| Class (Lớp) | `gsms.class` | Mới, có `company_id`, `level_id`, **`academic_year_id` bắt buộc** — **tạo lớp mới mỗi năm học** (không dùng lại lớp cũ qua các năm), giáo viên phụ trách qua `gsms.class.teacher` (xem dưới), không có field teacher đơn |
| Class ↔ Teacher | `gsms.class.teacher` | Mới — bảng quan hệ `class_id`/`teacher_id`/`role` (selection: `homeroom` Chủ nhiệm / `assistant` Phụ trách), cho phép 1 lớp có **nhiều giáo lý viên** với vai trò khác nhau |
| Subject (Môn) | `gsms.subject` | Mới, theo khối, áp dụng cho lớp |
| AcademicYear / Term | `gsms.academic.year`, `gsms.term` | Mới — năm học 9→6, 2 học kỳ, cờ "năm đang áp dụng". **Có `company_id`** (cùng pattern với Level: mỗi trường tự chỉnh ngày bắt đầu/kết thúc, ship kèm mẫu chung) |
| Teacher (Giáo lý viên) | `gsms.teacher` | Mới, độc lập — **không** kế thừa `res.partner`/`hr.employee` (theo `CLAUDE.md` mục 3.1) |
| Student (Học sinh, thay bản demo) | `gsms.student` | Mới, độc lập, mã MSHS sinh qua `ir.sequence` theo `company_id` (định dạng thiết kế mới ở giai đoạn này — chưa có hệ thống cũ cần giữ format). Thêm các field hồ sơ mở rộng — xem mục 2.3 |
| Bí tích | `gsms.student.sacrament` | Mới — One2many từ `gsms.student`, xem mục 2.2 |
| Phụ huynh/Giám hộ | `gsms.student.guardian` | Mới — One2many từ `gsms.student`, xem mục 2.3 (thay cho `parent_user_ids` đã đề xuất trước đó) |
| Enrollment | `gsms.enrollment` | Mới — học sinh–lớp theo năm học (năm học đã ngụ ý qua `class_id.academic_year_id`) |
| User | `res.users` (kế thừa) | Thêm field `student_id`/`teacher_id` (một trong hai, hoặc none với Admin/Cha xứ) |

### 2.1 Bootstrap dữ liệu mẫu cho trường mới

`gsms.level` và `gsms.academic.year`/`gsms.term` đều theo `company_id`
nhưng cần có "mẫu chung" để trường mới không phải nhập từ đầu. Cần
quyết định lúc code:

- Cơ chế nhân bản: data XML gán sẵn cho company đầu tiên + hướng dẫn
  duplicate thủ công, **hoặc** override `res.company.create()`/action
  "Thiết lập trường mới" để tự copy bộ mẫu sang company mới tạo — chọn
  hướng nào cần đơn giản nhất mà vẫn đúng theo `CLAUDE.md` mục 3.1
  (không over-engineer).
- **Nội dung mẫu cụ thể** (tên các Khối chuẩn, số học kỳ mặc định...)
  **chưa chốt** — cần xác nhận với người dùng trước khi viết data XML,
  không tự đặt tên khối theo suy đoán.

### 2.2 Bí tích (`gsms.student.sacrament`)

Quản lý hồ sơ 3 bí tích khai tâm — chốt 2026-08-11:

| Field | Kiểu | Ghi chú |
|---|---|---|
| `student_id` | Many2one → `gsms.student` | required |
| `sacrament_type` | Selection | `baptism` (Rửa tội) / `communion` (Rước lễ lần đầu) / `confirmation` (Thêm sức), required |
| `state` | Selection | `done` (Đã) / `not_done` (Chưa) / `unknown` (Không rõ), required — **tách riêng khỏi ngày tháng** vì thực tế có trường hợp biết đã làm bí tích nhưng không rõ ngày cụ thể (mất giấy chứng nhận...) |
| `date` | Date | chỉ có ý nghĩa khi `state = done`, không bắt buộc |
| `parish` | Char | Giáo xứ nơi làm bí tích — **text tự do** (có thể là giáo xứ bất kỳ, không chắc dùng hệ thống này) |
| `diocese` | Char | Giáo phận nơi làm bí tích — **text tự do** |

- SQL constraint: unique theo (`student_id`, `sacrament_type`) — mỗi học
  sinh chỉ có 1 dòng cho mỗi loại bí tích.
- **Đề xuất**: override `gsms.student.create()` để tự sinh sẵn 3 dòng
  bí tích (state mặc định `unknown`) khi tạo học sinh mới, tránh admin
  phải tự thêm dòng và tránh nhầm lẫn "chưa nhập liệu" với "chưa làm bí
  tích" — cần xác nhận cách này có phù hợp UX Admin form không khi bắt
  tay code (vd dùng tab/notebook trong form `gsms.student`).

### 2.3 Hồ sơ mở rộng của thiếu nhi — chốt 2026-08-11

**Field thêm trực tiếp trên `gsms.student`** (không giới hạn quyền xem
riêng — mọi role đang xem được hồ sơ học sinh đều thấy các field này,
theo quyết định của người dùng):

| Field | Kiểu | Ghi chú |
|---|---|---|
| `date_of_birth` | Date | Ngày sinh |
| `gender` | Selection | Giới tính |
| `place_of_birth` | Char | Nơi sinh |
| `identity_number` | Char | Số giấy khai sinh / CCCD |
| `address` | Text | Địa chỉ thường trú/nơi ở — text tự do, không tách field theo tỉnh/huyện/xã (đơn giản, tránh over-engineer cho phạm vi 1 giáo xứ) |
| `health_note` | Text | Thông tin sức khỏe: dị ứng, nhóm máu, bệnh mãn tính — gộp 1 field tự do thay vì tách field riêng, trừ khi phát sinh nhu cầu thống kê |
| `special_circumstance_note` | Text | Hoàn cảnh đặc biệt (mồ côi, khó khăn...) |
| `origin_parish` | Char | Giáo xứ gốc — cho trường hợp chuyển đến/được giới thiệu từ giáo xứ khác (chốt 2026-08-11) |
| `origin_sub_parish` | Char | Giáo họ gốc |
| `origin_diocese` | Char | Giáo phận gốc |
| `origin_address` | Char | Địa chỉ giáo xứ gốc |
| `referring_priest_name` | Char | Cha giới thiệu |
| `referring_priest_phone` | Char | SĐT Cha giới thiệu |

6 field trên gộp vào tab riêng **"Origin Parish"** trên form `gsms.student`
(để trống nếu học sinh không thuộc trường hợp chuyển đến/giới thiệu —
không cần field boolean riêng, dùng filter search
`[('origin_parish', '!=', False)]` để lọc danh sách "Transferred /
Referred").

**`gsms.student.guardian`** (model quan hệ mới — Phụ huynh/Người giám hộ,
dùng `res.partner` cho thông tin liên hệ thay vì tự viết field text hay
tạo model riêng, theo đề xuất của người dùng — tận dụng Odoo base đúng
tinh thần `CLAUDE.md` mục 3.1):

| Field | Kiểu | Ghi chú |
|---|---|---|
| `student_id` | Many2one → `gsms.student` | required |
| `partner_id` | Many2one → `res.partner` | required — tên/SĐT/email/địa chỉ của phụ huynh nằm ở `res.partner` (không tự viết lại các field này) |
| `relationship` | Selection | Cha / Mẹ / Người giám hộ khác |
| `is_emergency_contact` | Boolean | Đánh dấu là đầu mối liên hệ khẩn cấp — dùng chung danh sách guardian thay vì tách người thứ 3 riêng (đã chốt) |

- **Vì sao dùng `res.partner` thay vì `parent_user_ids` (M2M →
  `res.users`) đã đề xuất trước đó**: đa số phụ huynh lúc nhập học chưa
  có tài khoản Portal — cần lưu tên/SĐT ngay mà không phụ thuộc việc họ
  đã đăng ký hay chưa. `res.users` trong Odoo **kế thừa `res.partner`**
  (`_inherits`) — nghĩa là khi phụ huynh đăng ký Portal ở Giai đoạn 2',
  chỉ cần **gán `res.users.partner_id` trùng với `res.partner` đã có
  trong `gsms.student.guardian`** (match theo SĐT), không tạo partner
  mới, không cần field liên kết account riêng.
- **Việc cần làm ở Giai đoạn 2' (ghi chú trước, chưa code ở G1')**: khi
  thiết kế luồng đăng ký/join Portal cho phụ huynh, phải xử lý đúng việc
  gán `partner_id` này — nếu không sẽ tạo ra 2 bản ghi tách rời (partner
  cũ do Admin nhập tay + partner mới do đăng ký sinh ra).
- `ir.rule` cho `parent` scope trên `gsms.student` đổi thành:
  `[('guardian_ids.partner_id', '=', user.partner_id.id)]` (cập nhật ở
  mục 3, không còn dùng `parent_user_ids`).

## 3. RBAC

- Thiết kế lại danh mục permission/group. Đề xuất bắt đầu tối thiểu: 7
  `res.groups` theo `PROJECT_OVERVIEW.md` mục 3 (`super_admin`,
  `school_admin`, `cha_xu`, `truong_xu_doan`, `teacher`, `student`,
  `parent` — parent để trống quyền, chưa dùng tới G6+), khai báo trong
  `gsms_core/security/gsms_groups.xml` (category riêng "Galilee").
- `ir.model.access.csv` cho từng model × group (CRUD).
- `ir.rule` cho scope theo vai trò, tối thiểu:
  - `teacher`: chỉ thấy `gsms.class` mà mình có mặt trong
    `gsms.class.teacher` (bất kể vai trò `homeroom`/`assistant`), và
    `gsms.student` có `enrollment` trỏ tới các lớp đó — domain dạng
    `[('class_teacher_ids.teacher_id.user_id', '=', user.id)]`.
  - `student`: chỉ thấy hồ sơ + lớp của chính mình.
  - `parent`: chỉ thấy hồ sơ/kết quả học tập của con em mình — domain
    trên `gsms.student`: `[('guardian_ids.partner_id', '=',
    user.partner_id.id)]` (qua `gsms.student.guardian`, xem mục 2.3).
  - `super_admin`: rule `global`, bỏ qua lọc `company_id`.
- Permission dạng hành động đặc biệt (duyệt học bạ, gán vai trò) **chưa
  cần code ở giai đoạn này** (thuộc Giai đoạn 3') nhưng cần thiết kế tên
  method chuẩn ngay để tránh đổi tên sau.

## 4. Import Excel học sinh

- Dùng wizard `base_import` chuẩn trước (đã verify hoạt động ở Giai
  đoạn 0); chỉ custom nếu bắt buộc phải tự sinh MSHS lúc import (theo
  `CLAUDE.md` mục 3.1 — chỉ customize khi nghiệp vụ đặc thù bắt buộc).

## 5. Kiểm thử / DoD

- `TransactionCase` cho: tạo/sửa/xóa từng model chính, `ir.rule` chặn
  đúng theo company và theo group teacher/student/parent (bao gồm scope
  qua `gsms.class.teacher` và `gsms.student.guardian.partner_id`).
- Tạo học sinh mới → tự sinh đủ 3 dòng `gsms.student.sacrament` (nếu áp
  dụng override `create()`); không tạo trùng 2 dòng cùng `sacrament_type`
  cho 1 học sinh (constraint).
- Gán guardian cho học sinh → user có `partner_id` trùng
  `gsms.student.guardian.partner_id` (group `parent`) đọc được đúng hồ
  sơ con em mình, không đọc được học sinh khác.
- Import Excel demo báo lỗi đúng dòng/cột (kế thừa cách làm từ Giai
  đoạn 0).
- Admin dùng được: tạo trường → (mẫu Khối/Năm học có sẵn hoặc tự tạo) →
  tạo lớp theo năm học → nhập học sinh (kèm cập nhật hồ sơ bí tích) →
  gán giáo lý viên (chủ nhiệm/phụ trách) → gán phụ huynh cho học sinh,
  toàn bộ qua UI Odoo gốc không lỗi.
- Đối chiếu DoD G1 ở `PROJECT_OVERVIEW.md` mục 7.

## 6. Kết quả (2026-08-11)

**Đã code đầy đủ** theo thiết kế mục 2–5: 11 model mới
(`gsms.level/academic.year/term/subject/teacher/class/class.teacher/
student.sacrament/student.guardian/enrollment` + mở rộng `gsms.student`
+ kế thừa `res.users`), 7 `res.groups`, `ir.model.access.csv` đầy đủ
theo ma trận model × group, `ir_rule.xml` đầy đủ (company scope cho
role quản lý + scope hẹp cho teacher/student/parent qua quan hệ
class/enrollment/guardian), view/menu Admin cho toàn bộ model, data mẫu
Khối (Khai Tâm → Rước Lễ → Bao Đồng → Thêm Sức → Vào Đời, `company_id`
để trống = dùng chung), `ir.sequence` sinh MSHS.

**Quyết định thực hiện khi code** (đã treo ở mục 2.1, nay chốt):
- Bootstrap Khối/Năm học: dùng đúng cơ chế native của Odoo — record có
  `company_id = False` thì **hiển thị cho mọi company** (không cần
  action/override `res.company.create()` để copy dữ liệu). Data mẫu 5
  Khối ship qua `data/gsms_level_data.xml` (noupdate).
- Học kỳ 1/2: **không** ship data tĩnh (vì Năm học đổi mỗi năm) — override
  `gsms.academic.year.create()` tự sinh 2 `gsms.term` con mỗi khi tạo
  năm học mới.
- MSHS: 1 `ir.sequence` dùng chung (`company_id=False`, 6 số, không
  prefix); trường nào cần dãy số riêng thì tự tạo thêm sequence cùng
  `code='gsms.student'` gán `company_id` của mình (Settings > Technical
  > Sequences) — Odoo tự ưu tiên sequence khớp company. **(Quyết định này
  đang được thay đổi theo yêu cầu bổ sung 2026-08-13 — xem mục 12.)**

**Gotcha Odoo 19 phát hiện khi code** (bổ sung vào `CLAUDE.md` mục 7):
`_sql_constraints` (list) **không còn hoạt động** trong Odoo 19 — cảnh
báo "Model attribute '_sql_constraints' is no longer supported" khi
load module, và constraint **âm thầm không được tạo** (không lỗi rõ,
chỉ phát hiện qua test faℓl). Phải dùng API mới
`models.Constraint(sql, message)` gán trực tiếp làm class attribute
(vd `_name_uniq = models.Constraint('unique(name)', "...")`), xác nhận
từ chính source `odoo/addons/base/models/res_company.py`,
`res_partner.py`, `res_users.py`.

**Verify**: chạy
```
docker compose -f docker/docker-compose.yml stop gsms-odoo
docker compose -f docker/docker-compose.yml run --rm gsms-odoo odoo -d gsms-dev -u gsms_core,gsms_portal --test-enable --stop-after-init
docker rm -f gsms-odoo; docker compose -f docker/docker-compose.yml up -d gsms-odoo
```
Kết quả: **`0 failed, 0 error(s) of 29 tests`** (24 test `gsms_core`
mới/cập nhật cho Giai đoạn 1' + 5 test `gsms_portal` không đổi). Test
bao gồm: tạo/constraint từng model, auto-sinh MSHS + 3 dòng bí tích +
2 học kỳ, và toàn bộ scope RBAC (super_admin/school_admin/teacher/
student/parent) theo đúng domain đã thiết kế ở mục 3.

**Điều chỉnh so với test Giai đoạn 0**: `test_ir_rule_company.py` đổi
từ `group_teacher` sang `group_school_admin` để test rule "cùng
company" đơn giản (vì từ giờ `teacher` có scope hẹp hơn — chỉ lớp được
giao, xem `test_giai_doan_1_core.py`); `test_ui_export_import.py` đổi
user test từ `group_teacher` sang `group_school_admin` (import/export
học sinh là việc quản trị, teacher giờ chỉ có quyền đọc).

**Chưa làm ở giai đoạn này** (đúng phạm vi đã chốt, để dành giai đoạn
sau): đăng ký Portal cho phụ huynh và việc gán `res.users.partner_id`
khớp `gsms.student.guardian.partner_id` (Giai đoạn 2'), permission hành
động đặc biệt như `report_card.approve` (Giai đoạn 3').

## 7. Bổ sung sau khi rà soát lại (2026-08-11)

Theo yêu cầu chuẩn hóa i18n và audit trail:

- **i18n**: toàn bộ `string=`/`help=`/label Selection/message lỗi trong
  code đã đổi sang tiếng Anh làm ngôn ngữ nguồn (đúng `CLAUDE.md` mục 1,
  trước đó có sót một số chỗ hardcode tiếng Việt). Tên 2 group `Cha xứ`/
  `Trưởng xứ đoàn` đổi kỹ thuật thành `Parish Priest`/`Youth Group
  Leader` (source), dịch lại đúng nghĩa qua `i18n/vi.po`. Tên dữ liệu
  thực tế (5 Khối mẫu, "Học kỳ 1/2") **giữ nguyên tiếng Việt** — đây là
  nội dung nghiệp vụ do người dùng chọn, không phải label giao diện.
  File `gsms_core/i18n/vi.po` (+ `gsms_core.pot` tham khảo) tạo bằng
  `odoo i18n export`, đã load thử và xác nhận DB lưu đúng
  `{"en_US": ..., "vi_VN": ...}` cho field/group.
- **mail.thread + tracking**: 5 model chính có form riêng
  (`gsms.student`, `gsms.teacher`, `gsms.class`, `gsms.academic.year`,
  `gsms.enrollment`) kế thừa `mail.thread`, thêm `<chatter/>` vào form
  (đặt sau `<sheet>`, theo đúng pattern `odoo/addons/mail/views/
  res_partner_views.xml`), `tracking=True` trên field quan trọng (tên,
  trường, ngày sinh, số giấy tờ, ghi chú sức khỏe/hoàn cảnh đặc biệt,
  trạng thái giáo lý viên, năm đang áp dụng...). Đã thêm `mail` vào
  `depends` của manifest. Các model quan hệ thuần túy chỉnh sửa inline
  (`gsms.class.teacher`, `gsms.student.sacrament`,
  `gsms.student.guardian`) **không** thêm chatter vì không có form
  riêng để hiển thị.
- Verify lại: `0 failed, 0 error(s) of 29 tests` (không đổi so với
  trước, cộng thêm lần đầu cài `mail` kéo theo chạy pass toàn bộ test
  suite gốc của `mail` — 383 test tổng cộng lần cài đầu).
- **Search view + filter + group by**: thêm `ir.ui.view` type="search"
  cho 7 model có action/menu riêng (`gsms.level/academic.year/subject/
  teacher/class/student/enrollment`) — search theo tên/MSHS/SĐT/email,
  filter theo trạng thái (Active/Inactive, Current Year, Archived...),
  filter dữ liệu thiếu (Without Guardian, Not Enrolled, Without User
  Account), group by (School, Level, Academic Year, Gender, Status...).
  **Gotcha Odoo 19**: cú pháp cũ `<group expand="0" string="Group By">`
  bọc các `<filter>` group-by trong search view **không còn hợp lệ**
  (RNG schema báo lỗi `Element search has extra content: field`) — phải
  dùng `<group>` trần không kèm `expand`/`string` (đối chiếu
  `odoo/addons/account/views/account_account_views.xml` để xác nhận cú
  pháp đúng).
- **List view decoration**: `decoration-muted`/`decoration-bf`/
  `decoration-warning`/`decoration-info`/`decoration-success`/
  `decoration-danger` cho các list chính và list lồng trong form (giáo
  lý viên ngừng hoạt động → mờ; năm học đang áp dụng → đậm; Khối/Môn
  dùng chung mọi trường (`company_id` trống) → info; thiếu nhi chưa có
  phụ huynh/chưa ghi danh → cảnh báo/mờ; dòng bí tích theo `state`;
  guardian là liên hệ khẩn cấp → info; giáo lý viên chủ nhiệm → đậm).
  Field dùng để tính decoration nhưng không cần hiển thị cột dùng
  `column_invisible="1"` (không phải `invisible="1"` — khác nghĩa trong
  list view Odoo 19).
- Đã cập nhật `i18n/vi.po` với các chuỗi mới phát sinh từ search view
  (13 msgid, vd "Search Students" → "Tìm kiếm Thiếu nhi", "Without
  Guardian" → "Chưa có phụ huynh/giám hộ") bằng cách export lại `.pot`
  và đối chiếu diff với bản dịch cũ — không đoán, chỉ dịch phần thực sự
  mới phát sinh.

## 8. Bổ sung — Giáo xứ gốc (2026-08-11)

Yêu cầu: lưu thông tin giáo xứ gốc cho trường hợp thiếu nhi **chuyển đến
từ nơi khác** hoặc **được cha xứ nơi khác giới thiệu**. Đã thêm 6 field
trực tiếp trên `gsms.student` (xem bảng mục 2.3) trong tab mới **"Origin
Parish"**: `origin_parish`, `origin_sub_parish`, `origin_diocese`,
`origin_address`, `referring_priest_name`, `referring_priest_phone` —
tất cả optional, không tạo model riêng vì đây là 1 khối thông tin đơn
(không có tính lặp lại nhiều dòng như bí tích/phụ huynh).

Thêm filter "Transferred / Referred" vào search view `gsms.student`
(`domain=[('origin_parish', '!=', False)]`) thay vì thêm field boolean
riêng — tránh dữ liệu 2 nguồn (cờ boolean có thể lệch với field thực tế
nếu người dùng xóa `origin_parish` mà quên bỏ cờ).

**Phát hiện khi verify**: 2 test cũ (`test_export_xlsx_via_web_endpoint`,
`test_import_reports_correct_row_and_field`) fail do **dữ liệu thật**
trong DB dev `gsms-dev` (1 học sinh "Nguyễn Khánh Huyền", `create_uid`
khác `__system__` — tạo qua Admin UI thật, không phải test) khiến giả
định "bảng đang trống"/"domain=[] chỉ trả đúng 2 record vừa tạo" sai.
**Không xóa dữ liệu đó** (đúng CLAUDE.md mục 8) — sửa lại test để scope
đúng theo record/số lượng vừa tạo, không phụ thuộc trạng thái sẵn có
của DB dev.

Verify: `0 failed, 0 error(s) of 29 tests`. Đã cập nhật `i18n/vi.po`
thêm 8 msgid mới liên quan tab/field Origin Parish.

## 9. Bổ sung — Trạng thái, Smart button, UI form (2026-08-11)

**1. Trạng thái `gsms.student`**: field `state` (Selection, `widget=
"statusbar"`) với 5 giá trị đã chốt với người dùng: `new` (Mới),
`active` (Đang hoạt động), `graduated` (Đã tốt nghiệp), `dropped` (Bỏ -
Nghỉ giữa chừng), `transferred_out` (Chuyển đi nơi khác) — mặc định
`new`. Dùng `statusbar_visible="new,active,graduated"` để statusbar chỉ
hiện luồng chính (Mới→Đang hoạt động→Tốt nghiệp), 2 trạng thái "ngoài
luồng" (`dropped`/`transferred_out`) chỉ hiện khi record thực sự đang ở
trạng thái đó — tránh rối giao diện cho trường hợp phổ biến. **Không
gộp** với field `active` (cờ archive có sẵn) — 2 khái niệm tách biệt
theo đúng pattern chuẩn Odoo (`state` = trạng thái nghiệp vụ, `active` =
ẩn/hiện trên UI), tránh 1 field gánh 2 vai trò.

**2. Smart button** (đi tới liên kết quan trọng, dùng
`action_view_*()` trả `ir.actions.act_window` + `oe_stat_button`):

| Model | Smart button | Đích |
|---|---|---|
| `gsms.student` | Enrollments, Guardians | `gsms.enrollment`/`gsms.student.guardian` lọc theo `student_id` |
| `gsms.teacher` | Classes | `gsms.class` lọc theo lớp có mặt trong `class_teacher_ids` |
| `gsms.class` | Students, Teachers | `gsms.student`/`gsms.teacher` lọc theo `enrollment_ids`/`class_teacher_ids` |
| `gsms.academic.year` | Classes | `gsms.class` lọc theo `academic_year_id` (thêm `class_ids` O2M mới trên model này) |

**3. UI form view**: viết lại theo đúng chuẩn cấu trúc Odoo —
`<sheet><div class="oe_button_box">` (smart button) `<div
class="oe_title">` (tên record dạng `<h1>`) `<group>` (field chính)
`<notebook>` — áp dụng cho `gsms.student`/`gsms.teacher`/`gsms.class`/
`gsms.academic.year`. List view `gsms.student` thêm cột `state` dùng
`widget="badge"` với decoration theo từng giá trị; search view thêm
filter + group by theo `state`.

Verify: `0 failed, 0 error(s) of 34 tests` (thêm 5 test mới cho smart
button + 1 test cho default state). Đã cập nhật `i18n/vi.po` thêm 11
msgid mới (bỏ qua 3 msgid nhiễu `academic_year_id`/`id`/`student_id` —
do công cụ export tự động quét cả tên field trong domain Python
`[('student_id', '=', ...)]` dù không phải chuỗi hiển thị, không cần
dịch vì không bao giờ hiển thị cho người dùng).

**Bổ sung nhỏ cùng ngày**: `gsms.teacher.state` (Active/Inactive) cũng
chuyển sang `widget="statusbar"` trong `<header>` (thay vì dropdown
trong `<group>`) cho đồng nhất với `gsms.student`. Không phát sinh
chuỗi dịch mới (label "Active"/"Inactive" đã có sẵn trong `vi.po` từ
trước). Verify: `0 failed, 0 error(s) of 34 tests`.

**Field `active` (xóa mềm)** — chốt 2026-08-11: `gsms.level/academic.
year/term/subject/class/student/enrollment` đã có `active` từ đầu; bổ
sung thêm cho 4 model còn thiếu để đồng bộ toàn bộ model nghiệp vụ:
`gsms.teacher`, `gsms.class.teacher`, `gsms.student.sacrament`,
`gsms.student.guardian`. **Chỉ thêm field** (cho phép Archive qua UI
chuẩn Odoo) — **không** override `unlink()`, nút Delete (xóa cứng) vẫn
hoạt động song song khi Admin thật sự cần, đúng theo lựa chọn của
người dùng (giữ nguyên hành vi chuẩn, nhất quán với các model đã có
`active` từ trước). Thêm filter "Archived" vào search view
`gsms.teacher` (3 model quan hệ còn lại không có action/menu riêng nên
không cần search view). Không phát sinh chuỗi dịch mới. Verify:
`0 failed, 0 error(s) of 34 tests`.

## 10. Rà soát lần cuối — đối chiếu module mẫu Odoo (2026-08-11)

Theo yêu cầu rà soát lại và đối chiếu widget/format chuẩn của Odoo, đã
**verify trực tiếp trong source** (`odoo/addons/base|hr|crm|uom/...`,
không suy đoán) trước khi sửa:

### 10.1 Phát hiện quan trọng — group cơ bản Teacher/Student/Parent

`base.group_portal` được định nghĩa ngay trong module `base`
(`base/security/base_groups.xml`), comment gốc: *"Portal members have
specific access rights ... They usually do not belong to the usual Odoo
groups [group_user]"* — đúng bản chất Teacher/Student/Parent (chỉ dùng
Portal/API, không vào Odoo Web Client). Trước đó test fixture đang gán
`base.group_user` cho các role này — **sai theo kiến trúc đã chốt**
(Admin mới dùng Web Client).

**Đã sửa**: thêm `implied_ids` trên 7 group (theo đúng pattern
`project.group_project_user implied_ids -> base.group_user` xác nhận từ
`odoo/addons/project/security/project_security.xml`):
- `super_admin/school_admin/cha_xu/truong_xu_doan` → `implied_ids` =
  `base.group_user`.
- `teacher/student/parent` → `implied_ids` = `base.group_portal`.

**Đã verify không phá vỡ auth**: `gsms_portal/controllers/auth.py` (đã
xóa ở Giai đoạn 2' khi đổi sang Website Odoo — xem
[giai-doan-2-auth-portal-diem-danh.md](giai-doan-2-auth-portal-diem-danh.md)
mục 1) sinh API key bằng `.sudo()`, mà
`res.users.apikeys._check_expiration_date()`
(`base/models/res_users.py`) bỏ qua hoàn toàn giới hạn
`group.api_key_duration` khi `self.env.is_system()` (sudo) — nên đổi
group cơ bản không ảnh hưởng thời hạn key 30 ngày đang dùng (ghi chú
lịch sử — không còn liên quan sau khi bỏ API key/Bearer).

Cập nhật test fixture (`test_giai_doan_1_core.py`): bỏ gán tay
`base.group_user` cho teacher/student/parent (để `implied_ids` tự động
gán `base.group_portal`), thêm test
`test_teacher_student_parent_get_portal_not_internal_user` xác nhận cả
3 role có `base.group_portal`, **không** có `base.group_user` trong
`all_group_ids`. Ghi nguyên tắc này vào `CLAUDE.md` mục 2 cho các giai
đoạn sau.

### 10.2 Widget chuẩn Odoo (xác nhận cách dùng thật từ core trước khi áp dụng)

| Field | Widget mới | Nguồn đối chiếu |
|---|---|---|
| `gsms.teacher.phone`, `referring_priest_phone` | `widget="phone"` | `hr/views/hr_employee_views.xml` |
| `gsms.teacher.email` | `widget="email"` | `hr/views/hr_employee_views.xml` |
| `gsms.teacher.user_id` | `widget="many2one_avatar_user"` | `base/views/res_partner_views.xml` |
| `gsms.student.guardian.partner_id` | `widget="many2one_avatar"` | `crm/views/crm_lead_views.xml` (field `partner_id`) |
| `gsms.academic.year.is_current`, `guardian.is_emergency_contact` | `widget="boolean_toggle"` | `account/views/account_account_views.xml` |

### 10.3 Cấu trúc form view

Phát hiện `gsms.level`/`gsms.subject` (form đơn giản 3-4 field) **thiếu
`<sheet>`** — đối chiếu `uom/views/uom_uom_views.xml` (`uom.uom`, model
config đơn giản tương tự) xác nhận kể cả form đơn giản nhất trong Odoo
core cũng luôn bọc `<sheet>` để có padding/max-width chuẩn. Đã bọc lại
`<sheet>` cho cả 2 form, thêm `widget="boolean_toggle"` cho field
`active`.

### 10.4 List view — cột optional

Thêm `optional="hide"` cho cột `company_id` ở list `gsms.class`/
`gsms.student`/`gsms.enrollment` (đối chiếu pattern
`email optional="show"`, `street optional="hide"` ở
`base/views/res_partner_views.xml`) — đỡ rối mắt vì Admin thường đã lọc
theo 1 trường, cột này bật lại được qua icon chọn cột nếu cần (Super
Admin xem nhiều trường). Giữ nguyên hiển thị mặc định cho `gsms.level`
(cột `company_id` là tín hiệu chính phân biệt mẫu chung/riêng, không ẩn).

**Verify cuối**: `0 failed, 0 error(s) of 35 tests` (thêm 1 test group
cơ bản). Không phát sinh chuỗi dịch mới (toàn bộ thay đổi ở mục 10 là
đổi widget/cấu trúc view, không thêm label mới).

## 11. Statusbar edit trực tiếp + verify tracking (2026-08-11)

**Bug phát hiện qua phản hồi người dùng**: statusbar `gsms.student.state`
đặt `statusbar_visible="new,active,graduated"` khiến 2 trạng thái
`dropped`/`transferred_out` **không có nút bấm hiện sẵn** để chuyển tới
(widget chỉ hiện nút cho trạng thái đã có trong `statusbar_visible` HOẶC
trạng thái hiện tại của record) — Admin không click để chuyển sang 2
trạng thái này được. **Đã sửa**: bỏ `statusbar_visible`, dùng
`options="{'clickable': '1'}"` — statusbar giờ luôn hiện đủ 5 nút, click
được ngay (áp dụng cả `gsms.teacher.state` cho nhất quán, dù teacher chỉ
2 giá trị nên không bị ảnh hưởng bởi bug này).

**Verify tracking "ai thay đổi trạng thái"**: `tracking=True` đã có sẵn
trên cả `gsms.student.state` và `gsms.teacher.state` từ trước — xác nhận
hoạt động đúng bằng cách debug trực tiếp qua `odoo shell` (đối chiếu
`odoo/addons/mail/models/mail_thread.py`):
- Message tracking chỉ được tạo lúc **precommit** (`_track_finalize`
  đăng ký qua `self.env.cr.precommit.add(...)`), không phải ngay trong
  `write()` — cần `env.cr.precommit.run()` để thấy trong test/shell
  (giống pattern `self.env.cr.precommit.run()  # trigger the creation of
  bus.bus records` dùng trong chính test suite của `mail`).
- Lần `write()` **đầu tiên ngay sau `create()`** bị `_track_discard()`
  đánh dấu bỏ qua (tránh log "None → giá trị khởi tạo" lúc tạo mới) —
  phải flush precommit 1 lần sau `create()` trước khi test 1 thay đổi
  thật, nếu không sẽ nhầm tưởng tracking không hoạt động (đã tốn công
  debug điểm này — ghi lại để không lặp lại ở giai đoạn sau).
- Thêm test `test_student_state_can_be_set_to_any_value` (statusbar cho
  cả 5 trạng thái) và `test_student_state_change_is_tracked` (tracking
  tạo đúng `mail.tracking.value` cho field `state`, `author_id` đúng
  người thực hiện thay đổi).

**Verify**: `0 failed, 0 error(s) of 37 tests`.

## 12. Đổi định dạng MSHS theo yêu cầu bổ sung (2026-08-13)

> **Trạng thái:** Đã triển khai (2026-08-14) — verify toàn suite theo
> `CLAUDE.md` mục 7: `0 failed, 0 error` (gsms_core 118 tests + gsms_portal
> 26 tests); `.pot` đã regenerate bằng `odoo i18n export`.
>
> Sai khác nhỏ so với kế hoạch:
> - Bỏ `tracking=True` trên `res.company.code` — `res.company` không kế thừa
>   `mail.thread` nên tham số này không hợp lệ (warning `unknown parameter`),
>   không có tác dụng.
> - `ir.sequence` sinh MSHS dùng `implementation='no_gap'` (Odoo 19 đổi từ
>   boolean `no_gap=True` sang selection field — xem gotcha `CLAUDE.md` mục 7).
> - Test unique `res.company.code` kiểm tra ở mức DB (`IntegrityError` khi
>   flush) thay vì `ValidationError`; test tên `2026-2027` trong 9 test cũ
>   phải đổi tên (đụng dữ liệu thật trong DB dev — không xóa dữ liệu).

Yêu cầu người dùng: đổi mã số thiếu nhi (MSHS) sang định dạng
**Mã công ty + Năm nhập học + STT (0001)**, đồng thời bổ sung thông tin
**Mã công ty** vào `res.company` (Odoo base hiện **chưa có** field này —
đã verify trong `odoo/addons/base/models/res_company.py`). Chỉ áp dụng
cho học sinh **tạo mới** từ sau khi thay đổi; học sinh cũ **giữ nguyên**
MSHS.

### 12.1 Format mới

`<Mã công ty><Năm bắt đầu năm học><STT 4 số>` — vd. `GX01` + `2026` +
`0001` → `GX0120260001`.

Đã chốt với người dùng (2026-08-13):
- **Năm nhập học**: năm bắt đầu của năm học `is_current=True` của công ty
  tại thời điểm tạo học sinh (vd. năm học `2026-2027` → `2026`).
- **STT**: 4 số, **reset theo (công ty, năm học)** — mỗi năm học đếm lại
  từ `0001`.
- **Học sinh cũ**: giữ nguyên MSHS 6 số, không đụng dữ liệu cũ.

### 12.2 Phạm vi thay đổi

- **`res.company`** (kế thừa, file mới `gsms_core/models/res_company.py`):
  - Field `code` (Char, `required=True`, string "Company Code"), chuẩn hóa
    strip + uppercase.
  - Constraint unique theo `code` (dùng `models.Constraint` — Odoo 19,
    không dùng `_sql_constraints`, xem gotcha ở mục 6).
  - View: file mới `gsms_core/views/res_company_views.xml`, inherit
    `base.view_company_form`, chèn `code` vào khối tên công ty (`oe_title`).
- **`gsms.student`** — sửa `create()` (`gsms_core/models/gsms_student.py`):
  - `company.code` rỗng → `UserError` (nhắc nhập Mã công ty trước).
  - Không có năm học `is_current` của công ty → `UserError` (nhắc set năm
    hiện tại).
  - STT sinh qua `ir.sequence` (giữ đúng `CLAUDE.md` mục 3.1, không tự
    đếm thủ công): mỗi (công ty, năm bắt đầu) 1 sequence với
    `code='gsms.student.<year>'`, `company_id` = công ty, `padding=4`,
    `no_gap`, tự tạo lần đầu dùng (qua `sudo()` — vì `ir.sequence` là
    model kỹ thuật, school_admin không có quyền tạo) → STT tự reset khi
    sang năm học mới.
  - `mshs = f"{company.code}{year.date_start.year}{number}"`.
- **Sequence cũ** `data/gsms_sequence_data.xml` (dùng chung, 6 số): giữ
  nguyên record, **không dùng nữa** cho học sinh mới (không xóa — theo
  `CLAUDE.md` mục 8).
- **Manifest** (`__manifest__.py`): thêm `views/res_company_views.xml`,
  bump version `19.0.2.0.0` → `19.0.2.1.0`.
- **i18n**: thêm bản dịch `vi.po` cho "Company Code" và message lỗi mới
  (năm hiện tại / mã công ty chưa nhập).

### 12.3 Kiểm thử

- Test mới: format đúng `code + year + 0001`; học sinh thứ 2 → `0002`;
  chuyển `is_current` sang năm học mới → học sinh mới nhận `0001` của năm
  đó; unique `res.company.code`; `UserError` khi thiếu Mã công ty / thiếu
  năm hiện tại.
- Cập nhật `setUpClass` các test đang tạo học sinh (đặt `company.code` +
  tạo năm học `is_current` cho công ty dùng trong test — chọn tên năm
  không trùng với các năm đang tạo trong cùng file để tránh vi phạm
  `unique(name, company_id)`): `test_giai_doan_1_core.py`,
  `test_gsms_core.py`, `test_ir_rule_company.py`,
  `test_giai_doan_2_attendance.py`, `test_giai_doan_2_quick_attendance.py`,
  `test_giai_doan_3_report_card.py`, `test_ui_export_import.py`.
- Verify: chạy test suite theo `CLAUDE.md` mục 7, kỳ vọng `0 failed`.

### 12.4 Lưu ý khi triển khai

- Sau upgrade, admin phải nhập Mã công ty cho từng trường trước khi tạo
  học sinh mới (field `required=True` trên form `res.company`).
- Không cần script migration (chỉ thêm field schema; MSHS cũ giữ nguyên,
  không gán lại).

## 13. Mã giáo viên (GLV) và mã lớp học (2026-08-14, sửa đổi 2026-08-14)

> **Trạng thái:** Đã triển khai (2026-08-14) — đợt 1 (mã GLV + LOP) chung
> với mục 12; đợt 2 (2026-08-14) **đổi format mã lớp** sang
> `<Mã công ty>.<Mã khối>.<2 số cuối năm bắt đầu>.<STT 2 số>` (bản
> `19.0.2.2.0`). Verify: `0 failed, 0 error`/109 tests.

Yêu cầu người dùng (2026-08-14): thêm mã cho **giáo viên** và **lớp học**
tương tự mã thiếu nhi (MSHS). Đã chốt:
- Giáo viên: prefix `GLV` + STT tăng dần (sequence) — **giữ nguyên**.
- Lớp học: ban đầu dùng prefix `LOP`; **sửa đổi cùng ngày** thành format
  **`<Mã công ty>.<Mã khối>.<2 số cuối năm bắt đầu>.<STT 2 số>`**, ví dụ
  `GX01` + khối `KT` + năm học 2026-2027 → **`GX01.KT.26.01`**.
- Chỉ áp dụng cho record **tạo mới**; record cũ giữ mã cũ (nhất quán với
  cách MSHS không đụng học sinh cũ).

### 13.1 Phạm vi thay đổi

- **`gsms.teacher`** (`gsms_core/models/gsms_teacher.py`):
  - Field `ms_gv` (Char, `readonly=True`, `copy=False`, `tracking=True`),
    string "Teacher ID No.".
  - Sửa `create()`: nếu chưa có `ms_gv` thì sinh qua
    `ir.sequence.with_company(company_id).next_by_code('gsms.teacher')` —
    giữ nguyên logic đồng bộ `_sync_user_teacher_id()` hiện có.
- **`gsms.level`** (`gsms_core/models/gsms_level.py`) — Mã khối:
  - Field `code` (Char, string "Level Code", `required=True` — tương tự
    `res.company.code`). Lưu ý cơ chế Odoo: lúc thêm cột mà có dòng cũ
    chưa có giá trị thì cột được tạo **nullable** kèm cảnh báo "Missing
    not-null constraint"; sau khi migration backfill đủ mã, Odoo tự áp
    `NOT NULL` cho cột (đã xảy ra với cả `res_company.code`).
  - Constraint `unique(code, company_id)` ("This level code already exists
    for this school."). Khối mẫu dùng chung (`company_id` NULL) không xung
    đột với khối riêng của trường (NULL ≠ id trong SQL).
  - 5 khối mẫu nhận mã mặc định: Khai Tâm `KT`, Rước Lễ `RL`, Bao Đồng
    `BD`, Thêm Sức `TS`, Vào Đời `VD` (đặt trong `data/gsms_level_data.xml`
    — áp dụng cho cài mới; DB đã có được backfill bởi migration
    `migrations/19.0.2.2.0/post-migrate.py` chỉ nơi `code IS NULL`, không
    ghi đè mã admin đã tự đặt).
  - Views (`gsms_level_views.xml`): thêm `code` vào list + form + search.
- **`gsms.class`** (`gsms_core/models/gsms_class.py`):
  - Field `ms_lop` (Char, `readonly=True`, `copy=False`, `tracking=True`),
    string "Class Code", kèm help mô tả format.
  - `create()`: sau `super().create()`, nếu `ms_lop` rỗng thì gọi
    `_generate_class_code()`:
    - `company.code` rỗng → `UserError` "Company Code is not set ...".
    - `level.code` rỗng → `UserError` "Level Code is not set ...".
    - `yy = academic_year_id.date_start.year % 100` (2 số cuối).
    - Số tăng dần qua sequence động code `gsms.class.<level.id>.<year>`
      (dùng `level.id` để số không reset khi admin đổi mã khối), `company_id`
      theo lớp, `padding=2`, `implementation='no_gap'` — giống
      `_get_mshs_sequence` ở student.
    - `ms_lop = <company.code>.<level.code>.<yy>.<seq 2 số>`.
  - Giữ nguyên constraint `unique(name, academic_year_id)`.
- **Sequence** (`data/gsms_sequence_data.xml`, file `noupdate="1"`):
  - `seq_gsms_teacher`: code `gsms.teacher`, prefix `GLV`, padding 6,
    `company_id` trống (dùng chung mọi trường, Odoo tự ưu tiên theo công
    ty — giống `seq_gsms_student`).
  - `seq_gsms_class`: code `gsms.class`, prefix `LOP`, padding 6 — **giữ**
    (không xóa, theo quy tắc git/xóa file) cho mã lớp cũ; class create
    mới không còn dùng.
- **Views** (`gsms_teacher_views.xml`, `gsms_class_views.xml`): thêm field
  mã vào list + form + search (giống student có `mshs`).
- **Manifest**: version `19.0.2.1.0` → `19.0.2.2.0`.
- **i18n**: bản dịch `vi.po` — "Teacher ID No." → "Mã giáo viên (GLV)";
  "Class Code" → "Mã lớp học"; "Level Code" → "Mã khối"; các message
  UserError + constraint + help; kèm cập nhật `.pot`.

### 13.2 Kiểm thử

- Test mới (`test_giai_doan_1_core.py`):
  - Tạo teacher → `ms_gv` bắt đầu bằng `GLV`.
  - Tạo class (kèm level + academic year) → `ms_lop` khớp format, vd.
    `GX88.KT.24.01` (company `GX88`, khối `KT`, năm 2024-2025 → `24`).
  - Cùng công ty + khối + năm → số tăng dần (`...01`, `...02`); đổi khối
    hoặc năm → reset về `...01`.
  - `code` khối unique theo công ty (cùng công ty → `IntegrityError`;
    khác công ty → tạo được).
  - Tạo lớp với khối chưa có `code` / công ty chưa có `code` → `UserError`.
- Test cũ dùng seed `level_khai_tam` (đã có mã `KT` sau data/migration)
  không cần sửa assertion về mã lớp cũ.
- Verify: chạy test suite theo `CLAUDE.md` mục 7, kỳ vọng `0 failed`;
   kiểm tra UI tạo teacher → `GLV000001`, tạo class → `GX01.KT.26.01`-style.

### 13.3 Lưu ý khi triển khai

- Có script migration `migrations/19.0.2.2.0/post-migrate.py` để backfill
  `code` cho 5 khối mẫu đã tồn tại (chỉ nơi còn NULL).
- Record giáo viên/lớp **đã có** giữ mã cũ; nếu cần backfill/gán lại mã
  cho dữ liệu cũ phải được người dùng yêu cầu rõ.
- Admin đổi `code` khối sau khi đã có lớp: số STT trong mã lớp giữ nguyên
  (sequence key theo `level.id`), mã lớp mới hiển thị theo mã khối mới.
