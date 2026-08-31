# gsms_elearning

Module Odoo chứa **khóa học eLearning theo môn** (video/tài liệu/quiz)
+ **tích điểm/bảng xếp hạng** (Giai đoạn 11). `depends: ['gsms_core',
'gsms_portal', 'website_slides']` — tái dùng data model của
`website_slides`/`gamification`, không tạo model mới cho nội dung/điểm.

## Vì sao module thứ 3 (ngoại lệ với "2 module" ở CLAUDE.md mục 2)

`website_slides` kéo theo dependency chain nặng
(`website_profile`→`portal_rating`/`website_mail`/`html_editor`...) —
tách riêng để `gsms_core`/`gsms_portal` không phải cài thêm các module
này nếu 1 trường không dùng tính năng eLearning. Xem
`docs/giai-doan-11-elearning-gamification.md` mục 5.0 để biết đầy đủ lý
do đổi hướng so với bản dự thảo ban đầu (2 phát hiện kỹ thuật khi khảo
sát source code Odoo: `website_profile` là dependency cứng có bề mặt
public cần chặn; `ir.rule` riêng cho Student/Parent không khả thi do cơ
chế OR-combination của Odoo).

## An toàn trẻ em

`website_slides` bắt buộc kéo theo `website_profile` (route public hiển
thị hồ sơ/avatar không cần đăng nhập). Đã chặn cứng 2 lớp:
1. `models/res_users.py`: loại `website_published` khỏi
   `SELF_WRITEABLE_FIELDS` — không ai tự bật public hồ sơ được.
2. `controllers/website_profile_block.py`: `_inherit` toàn bộ route
   của `WebsiteProfile` → 404.

## Cơ chế phân quyền — không dùng `ir.rule` mới cho Student/Parent

Mọi `slide.channel` luôn bị ép `visibility='members'` (model
`slide_channel.py`). Teacher quản lý qua ACL/`ir.rule` chuẩn
(`security/ir_rule.xml`, scope theo `user_id`/company). Student/Parent
**không có ACL/`ir.rule` riêng** — mọi route Portal
(`controllers/gsms_student_courses.py`) dùng `sudo()` + domain tường
minh tự viết ("check trước, sudo() sau", đúng pattern
`gsms_website.py`), sau đó lazy-join (`_action_add_members`) khi Student
tự mở khóa học lần đầu.

## Route hiện có

**Teacher** (`controllers/gsms_teacher_courses.py`, `website=True,
auth='user'`, link vào từ `gsms_account_menu` "My Courses"):

| Route | Việc |
|---|---|
| `GET /gsms/courses` | Danh sách khóa học của chính Teacher |
| `GET/POST /gsms/courses/new` | Tạo khóa học (chọn Môn trong phạm vi lớp mình dạy) |
| `GET /gsms/courses/<id>` | Chi tiết khóa học: danh sách bài học + nút Submit for Approval |
| `POST /gsms/courses/<id>/submit` | `action_submit()` (draft/rejected → submitted) |
| `GET/POST /gsms/courses/<id>/lessons/new` | Thêm bài học: Video (YouTube URL)/Tài liệu (PDF upload)/Quiz |
| `GET /gsms/courses/<id>/lessons/<slide_id>` | Chi tiết bài học; nếu Quiz: danh sách câu hỏi + form thêm câu hỏi |
| `POST /gsms/courses/<id>/lessons/<slide_id>/questions/new` | Thêm câu hỏi quiz (2-4 đáp án, 1 đáp án đúng) |

**Student/Parent** (`controllers/gsms_student_courses.py`, `_inherit`
`GsmsStudentPortal` — tái dùng `_get_current_student()`):

| Route | Việc |
|---|---|
| `GET /student/courses` | Danh sách khóa học đã duyệt đúng khối+company của học sinh hiện tại |
| `GET /student/courses/<id>` | Chi tiết khóa học + danh sách bài học; Student tự động lazy-join |
| `GET /student/courses/<id>/lessons/<slide_id>` | Nội dung bài học (video/tài liệu tự đánh dấu đã xem) hoặc form quiz |
| `POST /student/courses/<id>/lessons/<slide_id>/quiz/submit` | Chấm quiz phía server (`action_set_viewed`/`_action_set_quiz_done` gốc) |
| `GET /student/leaderboard` | Bảng xếp hạng Lớp/Xứ đoàn, reset theo Kỳ học, Top 10 + vị trí bản thân |

**Duyệt khóa học**: qua Admin backend gốc (không phải Portal) —
`views/slide_channel_views.xml` inherit form `slide.channel` thêm
statusbar + nút Approve/Reject cho School Admin/Cha xứ.

## Gotcha đã gặp khi code (xem chi tiết đầy đủ ở
`docs/giai-doan-11-elearning-gamification.md` mục 5)

- `website_slides.slide_channel.create()` gốc tự chạm field
  group-restricted (`channel_partner_ids`, chỉ dành cho
  `group_website_slides_officer`) — Teacher GSMS phải `sudo()` khi
  CREATE khóa học/bài học/câu hỏi (không phải khi WRITE state qua
  `action_submit()`).
- `_compute_can_publish` gốc của `slide.channel` chỉ nhận `user_id`
  (Teacher) hoặc `group_website_slides_manager` — phải override thêm
  để School Admin/Cha xứ (approver GSMS) publish được, KHÔNG thêm họ
  vào group manager gốc (sẽ mở CRUD toàn company, phá cách ly đa
  tenant).
- Field/method tính theo user hiện tại (`user_has_completed`,
  `is_member`, `action_set_viewed()`, `_action_set_quiz_done()`) đọc
  `self.env.user`/`self.env.uid` thật — gọi trên recordset đang
  `sudo()` sẽ ghi nhận nhầm tiến độ/điểm cho OdooBot. Luôn re-fetch
  KHÔNG sudo cho Student sau lazy-join trước khi gọi các method này.
- `slide.slide.website_published` là field **riêng** (không tự theo
  `channel.website_published`) — bắt buộc `is_published=True` lúc
  Teacher tạo bài học, nếu không quiz sẽ không bao giờ cộng điểm được.
- Ghi trực tiếp `res.users.karma` (thay vì chỉ tạo
  `gamification.karma.tracking`) khiến `gamification`'s `write()`
  override tự tạo THÊM 1 tracking record với ngày hôm nay — seed dữ
  liệu karma cho test/demo chỉ nên tạo thẳng
  `gamification.karma.tracking`.
- `youtube-nocookie.com` **là mặc định gốc** của
  `website_slides._compute_embed_code()` — không cần tự code; chỉ cần
  tự thêm `rel=0` vào URL lúc lưu (`models/slide_slide.py`).

## Chưa làm (lùi lại, không phải phần lõi)

- Badge cơ bản (`gamification.badge`, `rule_auth='nobody'`).
- Vimeo (chỉ hỗ trợ YouTube ở UI soạn bài hiện tại).
- Rate limit chống dò đáp án quiz hàng loạt.
- Parent xem tick "con đã hoàn thành bài nào" (cần tra theo
  `partner_id` của con).
