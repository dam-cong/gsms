# gsms_core

Module Odoo chứa **data model nghiệp vụ GSMS + Admin**: model
`gsms.*`, view/menu Admin (dùng thẳng Odoo Web Client, không code React
riêng), security (`res.groups` + `ir.model.access.csv` + `ir.rule`).

Xem tài liệu tổng quan ở [`../docs/PROJECT_OVERVIEW.md`](../docs/PROJECT_OVERVIEW.md)
và kế hoạch từng giai đoạn ở `../docs/giai-doan-*.md`. Quy tắc code
module Odoo: `../CLAUDE.md` mục 3.

## Phạm vi

- Model nghiệp vụ (Giai đoạn 1' — xem `../docs/giai-doan-1-core-admin.md`):
  `gsms.level`, `gsms.academic.year`, `gsms.term`, `gsms.subject`,
  `gsms.teacher`, `gsms.class`, `gsms.class.teacher`, `gsms.student`
  (+ `gsms.student.sacrament`, `gsms.student.guardian`),
  `gsms.enrollment`; kế thừa `res.users` (`student_id`/`teacher_id`).
  Giai đoạn 2' (xem `../docs/giai-doan-2-auth-portal-diem-danh.md`) thêm
  `gsms.session` (lịch tuần) + `gsms.session.instance` (buổi thực tế) +
  `gsms.attendance` (điểm danh). Giai đoạn 3' (xem
  `../docs/giai-doan-3-diem-hoc-ba.md`) thêm `gsms.grade` (điểm),
  `gsms.conduct` (hạnh kiểm), `gsms.report.card` (học bạ tổng hợp theo
  năm học, state machine `draft → submitted → approved/rejected` +
  `mail.activity.mixin` cho luồng duyệt của Cha xứ/Trưởng xứ đoàn) +
  QWeb report PDF học bạ (`report/`).
- Security: `security/gsms_groups.xml` (7 role, category "Galilee"),
  `security/ir.model.access.csv`, `security/ir_rule.xml`.
- View/menu Admin: `views/` — bao gồm menu "Attendance" theo dõi điểm
  danh (Admin đọc + sửa được, xem giai đoạn 2' mục 4.3).
- **Không chứa controller** — website controller cho Teacher nằm ở
  module `gsms_portal` (xem `../gsms_portal/README.md`); Admin dùng
  session Odoo Web Client native.

## Phụ thuộc

`base`, `base_import` (wizard import Excel chuẩn cho model học sinh),
`mail` (mixin `mail.thread`/chatter cho các model chính).

## i18n

Code (field `string=`/`help=`, message lỗi...) viết bằng tiếng Anh làm
nguồn; bản dịch tiếng Việt ở `i18n/vi.po` (tạo bằng `odoo i18n export`,
xem `../CLAUDE.md` mục 1). Tên dữ liệu nghiệp vụ thực tế (Khối, Học kỳ)
giữ tiếng Việt vì đó là nội dung, không phải label giao diện.

## Chạy test

Tổng: ~239 tests (160 gsms_core + 79 gsms_portal), 0 failed.

```
docker compose -f ../docker/docker-compose.yml stop gsms-odoo
docker compose -f ../docker/docker-compose.yml run --rm gsms-odoo odoo -d gsms-dev -u gsms_core,gsms_portal --test-enable --stop-after-init
docker rm -f gsms-odoo; docker compose -f ../docker/docker-compose.yml up -d gsms-odoo
```

(luôn chạy cùng `gsms_portal` vì phụ thuộc — xem `../CLAUDE.md` mục 7).
