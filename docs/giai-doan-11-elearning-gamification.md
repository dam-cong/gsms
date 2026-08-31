# Giai đoạn 11 — Khóa học Online theo Môn + Tích điểm/Xếp hạng

> **Trạng thái:** Đã triển khai (2026-08-30) — phần lõi (module mới
> `gsms_elearning/`, an toàn trẻ em, khóa học/quiz/leaderboard). Mục 5
> (kiến trúc) đã được **viết lại so với bản dự thảo ban đầu** sau khi
> khảo sát trực tiếp source code Odoo phát hiện 2 vấn đề kỹ thuật chưa
> lường trước — xem mục 5.0. Badge cơ bản (mục 8) **chưa làm — lùi lại**
> theo đúng kế hoạch (không phải phần lõi). Chi tiết kết quả + verify ở
> mục 10 (các bước đã hoàn thành)/11 (DoD).

Tài liệu tham khảo bắt buộc: [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md),
`CLAUDE.md` mục 3.1 (bảng tra Odoo base) và mục 9 (không đoán, phải
hỏi), [giai-doan-3-diem-hoc-ba.md](giai-doan-3-diem-hoc-ba.md) (mẫu
state machine duyệt đã áp dụng cho `gsms.report.card`, tái dùng lại ở
đây), [giai-doan-10-portal-hoc-sinh-phu-huynh.md](giai-doan-10-portal-hoc-sinh-phu-huynh.md)
(Portal Student/Parent — khóa học sẽ nằm trong route `/student/*` đó).

## 1. Mục tiêu & bối cảnh

- **Mục tiêu nghiệp vụ**: Thiếu nhi tự học giáo lý ở nhà qua khóa học
  online theo từng môn (`gsms.subject`), có bài học (video/tài liệu) +
  quiz kiểm tra, tích điểm và **xếp hạng theo Lớp** và **theo Xứ đoàn**
  (= `res.company`, đơn vị multi-tenant hiện có — mỗi giáo xứ 1 company).
- **Không phải xây từ đầu**: Odoo có sẵn 2 module lõi rất gần với nhu
  cầu — `website_slides` (eLearning: khóa học/bài học/quiz/tiến độ) và
  `gamification` (karma/điểm, huy hiệu, bảng xếp hạng). Đã khảo sát trực
  tiếp source code 2 module này (không đoán) — kết quả ở mục 3.
- **Ràng buộc đặc thù cần PM lưu ý ngay từ đầu** (khác một nền tảng
  eLearning thông thường):
  1. Người dùng cuối là **trẻ em** (thiếu nhi) — không thể áp dụng
     nguyên trạng các phần "web công khai" (rating công khai, forum,
     public profile) mà `website_slides` mặc định đi kèm.
  2. Đa giáo xứ (multi-tenant) — bảng xếp hạng "theo xứ đoàn" phải
     **không bao giờ** trộn dữ liệu giữa 2 company khác nhau.
  3. Business đã xác định dữ liệu tôn giáo + trẻ em là **nhạy cảm**
     (xem `business/README.md`) — mọi quyết định mặc định phải thiên về
     an toàn (privacy-by-default), không phải thiên về tăng tương tác
     bằng mọi giá.

## 2. Tham khảo hệ thống tương tự — bài học rút ra

| Hệ thống | Cơ chế hay | Áp dụng cho GSMS | Cạm bẫy cần tránh |
|---|---|---|---|
| **Khan Academy** | "Mastery-based": làm lại bài tập không giới hạn, điểm tính theo *mức độ thành thạo* chứ không phạt nặng việc thử lại; XP + "energy points" tách biệt hoàn toàn khỏi điểm số học thuật thật (không ảnh hưởng học bạ) | Đúng tinh thần điểm gamification ở đây: **karma là động lực, không phải điểm học bạ chính thức** (đã có `gsms.grade`/`gsms.report.card` riêng, không trộn) | Nếu quiz càng làm lại càng dễ đoán đáp án đúng (học sinh nhớ vị trí, không nhớ kiến thức) — Khan Academy né bằng ngân hàng câu hỏi/hoán vị; GSMS nên tối thiểu **hoán vị thứ tự đáp án** mỗi lần thử lại (xem mục 5.4) |
| **Duolingo** | XP + **League** (giải đấu) reset theo tuần, thăng/giáng hạng theo nhóm nhỏ (~30 người) thay vì 1 bảng xếp hạng vĩnh viễn cho cả server; streak có "streak freeze" (không phạt nặng 1 ngày quên) | Gợi ý mạnh: **xếp hạng nên reset theo kỳ** (tuần/tháng) thay vì cộng dồn vô hạn — tránh tình trạng học sinh giỏi bỏ xa từ đầu năm khiến các em khác nản và bỏ cuộc | Streak "all-or-nothing" (mất hết chuỗi ngày vì quên 1 hôm) gây áp lực tâm lý không cần thiết cho trẻ em — nếu làm streak, nên có cơ chế khoan dung |
| **Classcraft** (gamified classroom, có bối cảnh tôn giáo/trường học tương tự) | Điểm theo **đội/nhóm** (team) trong lớp, không chỉ cá nhân — giảm cảm giác "đơn độc thua cuộc"; giáo viên toàn quyền bật/tắt hiển thị bảng xếp hạng | Cân nhắc thêm 1 tuỳ chọn tương lai: xếp hạng theo tổ/nhóm trong lớp (không bắt buộc đợt này) | — |
| **Kahoot!/Quizizz** | Quiz thời gian thực, điểm thưởng thêm cho tốc độ trả lời | GSMS không cần thời gian thực (tự học ở nhà, không đồng bộ) — bỏ qua yếu tố tốc độ, giữ đơn giản | Chấm điểm theo tốc độ có thể khiến trẻ trả lời ẩu để nhanh — không phù hợp mục tiêu học giáo lý |
| **Moodle + H5P/Badges** | Chuẩn công nghiệp cho LMS mã nguồn mở, badge cấp tự động theo điều kiện hoàn thành (giống `gamification.badge` qua `goal_definition_ids`) | Xác nhận hướng "badge tự động, không cho học sinh tự trao đổi/tặng nhau" là đúng chuẩn LMS trường học (không phải mạng xã hội) | — |
| **Google Classroom** | Không gamify điểm số công khai theo mặc định — điểm chỉ giáo viên/phụ huynh của chính học sinh đó nhìn thấy, không có bảng xếp hạng toàn lớp hiển thị mặc định | Lưu ý ngược lại: đây là hệ thống **thận trọng nhất về privacy** trong nhóm tham khảo — dùng làm "phanh" khi cân nhắc mục 6 (bảo mật), dù người dùng đã chọn cho hiện tên+điểm trong lớp | — |

**Kết luận rút ra cho thiết kế**: (1) reset bảng xếp hạng theo kỳ thay
vì cộng dồn vô hạn (Duolingo) — đã chốt theo `gsms.term`, xem mục 9; (2)
không phạt nặng việc học lại nội dung — quiz cho làm lại thoải mái,
điểm thưởng giảm dần theo số lần thử (đã đơn giản hoá về đúng cơ chế
gốc `website_slides`, xem mục 5.4/9); (3) giữ đơn giản, không thêm yếu
tố thời gian/tốc độ.

## 3. Đánh giá tái dùng Odoo base — kết quả khảo sát trực tiếp code

Đã đọc trực tiếp `addons/website_slides/models/*.py`,
`addons/website_slides_survey/models/*.py`, `addons/gamification/models/*.py`
(không đoán field/method, xem `CLAUDE.md` mục 3.1/9).

### 3.1 `website_slides` — nội dung khóa học

| Nhu cầu | Model/field có sẵn | Tái dùng được không |
|---|---|---|
| Khóa học (theo môn) | `slide.channel` | ✅ Tái dùng qua `_inherit`, thêm `subject_id` (m2o `gsms.subject`) để lọc/liên kết đúng taxonomy hiện có (không dùng `tag_ids` làm cơ chế lọc chính vì tag không có tác dụng phân quyền) |
| Bài học (video/tài liệu/quiz) | `slide.slide` (`slide_category`: `video`/`document`/`article`/`infographic`/`quiz`), `is_category` (chương/section), `is_preview`, `completion_time` | ✅ Tái dùng nguyên trạng |
| Tiến độ học từng học sinh | `slide.slide.partner` (`completed`, `quiz_attempts_count`), `slide.channel.partner` (`member_status`, `completion`, `completed_slides_count`, `next_slide_id`) | ✅ Tái dùng nguyên trạng — **lưu ý quan trọng**: karma cộng dồn qua `partner_id.user_ids`, nghĩa là **mỗi học sinh bắt buộc phải có tài khoản `res.users`** (đã đúng thực tế GSMS — `res.users.student_id` đã tồn tại từ Giai đoạn 1') |
| Giới hạn hiển thị theo Lớp/Môn | `slide.channel.visibility='members'` + `enroll_group_ids` (m2m `res.groups`, tự động enroll thành viên nhóm) | ⚠️ Cơ chế có sẵn nhưng đòi hỏi tự đồng bộ `res.groups` theo lớp/khối — xem đánh giá thay thế ở mục 5.2 (đề xuất dùng `ir.rule` thay vì đồng bộ group, nhất quán với pattern bảo mật toàn dự án) |
| Karma khi hoàn thành khóa học | `slide.channel.karma_gen_channel_finish` (field số, mặc định 10) | ✅ Cấu hình thuần, không cần code — cộng qua `res.users._add_karma_batch()` có sẵn |
| Quiz tự chấm | `slide.question`/`slide.answer` (đúng/sai phẳng, thưởng theo **số lần thử của cả slide**: `quiz_first/second/third/fourth_attempt_reward`) | ✅ **Đã chốt dùng nguyên trạng** (mục 9) — không tạo model mới, chấp nhận thưởng theo số lần thử của cả bài quiz thay vì từng câu hỏi riêng lẻ |

### 3.2 `gamification` — điểm/hạng/bảng xếp hạng

| Nhu cầu | Model/field có sẵn | Tái dùng được không |
|---|---|---|
| Sổ cái điểm (audit "vì sao +N điểm") | `gamification.karma.tracking` (`user_id`, `old_value`, `new_value`, `gain`, `reason`, `origin_ref`) qua API `res.users._add_karma()`/`_add_karma_batch()` | ✅ Tái dùng nguyên trạng — đây chính là "audit trail chống gian lận" cần cho mục 6 |
| Rank/Level (Đồng/Bạc/Vàng...) | `gamification.karma.rank` | ❌ **Đã chốt không dùng** (mục 9) — chỉ có 1 thang bậc toàn hệ thống (không scope theo company/lớp), không công bằng giữa các xứ đoàn quy mô khác nhau; giữ điểm số + thứ tự xếp hạng, bỏ khái niệm rank/level |
| Huy hiệu tự động khi hoàn thành | `gamification.badge` (`rule_auth='nobody'` = chỉ cấp tự động qua `goal_definition_ids` hoặc Challenge reward, **không cho học sinh tự tặng nhau** — đúng nhu cầu nền tảng trẻ em) | ✅ Tái dùng — khoá `rule_auth='nobody'` cho mọi badge của tính năng này |
| Bảng xếp hạng theo Lớp & theo Xứ đoàn | `gamification.challenge` (`user_domain`, `visibility_mode='ranking'`) | ❌ **Không phù hợp** — mỗi Challenge chỉ nhận **1 domain duy nhất/bản ghi**; muốn 1 bảng xếp hạng riêng cho mỗi lớp + mỗi company nghĩa là phải tự sinh **N bản ghi Challenge** và đồng bộ vòng đời theo lớp (tạo/archive) — chi phí vận hành không xứng đáng. **Quyết định: không dùng Challenge làm engine xếp hạng** |
| → Thay thế | `res.users._get_user_ids_ranked_by_karma(domain, from_date, to_date, limit)` — method nội bộ đã có sẵn, nhận domain tuỳ ý, tính xếp hạng qua SQL trực tiếp trên `gamification.karma.tracking` | ✅ Gọi trực tiếp method này từ 1 route Portal tự viết (mục 5.3), truyền domain theo lớp/company — không cần sinh thêm bản ghi nào |

**Kết luận kiến trúc**: Tái dùng gần như toàn bộ `website_slides` cho
nội dung + tiến độ, tái dùng `gamification`'s karma ledger cho điểm,
**nhưng tự viết**: (1) quy trình duyệt nội dung, (2) tầng phân quyền
hiển thị theo Lớp/Môn (ir.rule thay vì group-sync), (3) route bảng xếp
hạng theo Lớp/Xứ đoàn (gọi thẳng method có sẵn, không qua Challenge),
(4) chấm điểm quiz giảm dần theo lần sai (custom, xem mục 5.4).

## 4. Quyết định sản phẩm đã chốt với người dùng

1. **Quy trình đăng bài**: Giáo lý viên (Teacher) soạn khóa học ở
   trạng thái nháp; **School Admin/Cha xứ phải duyệt** trước khi Học
   sinh nhìn thấy (không tự động công khai).
2. **Cách tích điểm**: Cộng điểm cho **cả** hoàn thành bài học (xem hết
   video/tài liệu) **và** làm đúng quiz — không chỉ tính riêng quiz.
3. **Hiển thị bảng xếp hạng**: **Tên thật + điểm**, phạm vi hiển thị chỉ
   trong **Lớp** và trong **Xứ đoàn** (company) của chính học sinh —
   không public ra ngoài, không hiện học sinh giáo xứ khác.
4. **Chính sách làm lại quiz**: sau khi cân nhắc chi phí tạo model mới
   (mục 5.4), đã chốt **đơn giản hoá — dùng đúng cơ chế gốc của
   `website_slides`**: thưởng điểm giảm dần theo **số lần thử của cả
   bài quiz** (`quiz_first/second/third/fourth_attempt_reward`, cấu
   hình sẵn, không code), không chấm giảm dần theo từng câu hỏi riêng
   lẻ như đề xuất ban đầu. Không khoá quyền làm lại.
5. **UI soạn khóa học**: Giáo lý viên soạn bài **ngay trong Portal**
   (`gsms_portal`, tự viết trang mới) — nhất quán trải nghiệm "mọi thứ
   qua Portal" đang có cho Teacher, không dùng giao diện Admin gốc của
   `website_slides`.
6. **Chu kỳ reset bảng xếp hạng**: theo **Kỳ học** (`gsms.term`, khái
   niệm đã có sẵn) — không làm logic "tuần hiện tại" mới.
7. **Rank/Level**: **bỏ qua** khái niệm Đồng/Bạc/Vàng — chỉ giữ điểm số
   + thứ tự xếp hạng (lý do: `gamification.karma.rank` chỉ có 1 thang
   bậc dùng chung toàn nền tảng, không công bằng giữa các xứ đoàn quy
   mô khác nhau).
8. **Lưu trữ video bài học**: nhúng YouTube/Vimeo ở chế độ không công
   khai (unlisted) — bắt buộc dùng domain `youtube-nocookie.com`/tắt gợi
   ý video liên quan (`rel=0`) theo đúng checklist bảo mật mục 6.4, đổi
   lại tiết kiệm chi phí lưu trữ so với tự host qua `ir.attachment`.
9. **Hiển thị bảng xếp hạng**: **Top 10** theo tên thật + điểm, **cộng
   thêm luôn hiển thị vị trí/điểm hiện tại của chính học sinh** dù em đó
   không lọt Top 10 — cân bằng giữa động lực thi đua (thấy được top đầu)
   và không "mất tích" khỏi bảng xếp hạng của chính mình.

## 5. Kiến trúc thật đã triển khai

### 5.0 Vì sao khác bản dự thảo ban đầu

Khi bắt tay code (2026-08-30), khảo sát trực tiếp source code Odoo
(`website_slides`, `website_profile`, `gamification` — không đoán,
CLAUDE.md mục 3.1/9) phát hiện **2 vấn đề kỹ thuật đổi hẳn hướng thiết
kế** so với bản dự thảo ban đầu (mục 5.1-5.4 dưới đây đã được **ghi đè
bằng kiến trúc thật đã code**, không còn giữ bản dự thảo cũ — xem lại
lịch sử qua `git log`/`git blame` file này nếu cần đối chiếu):

1. **`website_slides` bắt buộc kéo theo `website_profile`** (dependency
   cứng) — module này có route PUBLIC (`/profile/user/<id>`,
   `/profile/users`...) và cho self-service bật `website_published=True`
   qua `/profile/user/save`, tức 1 học sinh có thể vô tình làm hồ sơ của
   mình public không cần đăng nhập. **Đã chặn cứng 2 lớp** — xem mục 5.5.
2. **Cơ chế "thêm `ir.rule` cho group_student/group_parent"** ở bản
   dự thảo mục 5.2 **không khả thi**: `website_slides` có sẵn `ir.rule`
   `rule_slide_channel_visibility_signed_in_user` gắn cho CẢ
   `base.group_portal` LẪN `base.group_user` (mọi user GSMS). Do Odoo
   kết hợp nhiều `ir.rule` cùng model theo **OR** giữa các group, rule
   mới thêm chỉ có thể **mở rộng** quyền chứ không **thu hẹp** được rule
   gốc — nếu dùng `visibility='connected'` như dự định, MỌI học sinh
   MỌI giáo xứ sẽ đọc được khóa học đã duyệt, vi phạm cách ly đa tenant.
   **Hướng đúng đã dùng**: ép cứng `visibility='members'` (không bao giờ
   đổi) + kiểm soát hoàn toàn ở tầng controller (`sudo()` + domain tường
   minh, không dựa vào `ir.rule` mới) — xem mục 5.2 mới.

Do đổi hướng ở điểm 2, **module cũng đổi cấu trúc**: thay vì gộp vào
`gsms_core`/`gsms_portal` như cân nhắc ban đầu, đã tạo **module thứ 3
`gsms_elearning/`** (ngoại lệ nhỏ với "chỉ 2 module" ở CLAUDE.md mục 2)
để cô lập toàn bộ dependency chain nặng của eLearning
(`website_slides`→`website_profile`→`portal_rating`/`website_mail`/
`html_editor`...) khỏi 2 module lõi.

### 5.1 Cấu trúc khóa học

- `gsms_elearning/models/slide_channel.py` (`_inherit 'slide.channel'`):
  `subject_id` (m2o `gsms.subject`, required), `company_id` (related
  qua `subject_id.level_id.company_id`, store=True — mirror đúng pattern
  `gsms.subject.company_id`; đã verify `slide.channel` gốc KHÔNG có sẵn
  `company_id`). Nhiều lớp cùng khối dùng chung 1 khóa học.
- `state` (`draft`/`submitted`/`approved`/`rejected`) — copy đúng
  pattern `gsms.report.card`: context-key guard
  `ALLOW_STATE_WRITE_KEY = 'gsms_elearning_allow_state_write'` trong
  `write()`, `action_submit()`/`action_approve()`/`action_reject()`,
  `has_group()` check tay trong `action_approve/reject` (School
  Admin/Cha xứ). **Đã xác nhận `slide.channel` CÓ SẴN
  `mail.activity.mixin`** (không cần thêm) — `action_submit()` gọi
  `activity_schedule` qua `sudo()` cho approver, giống hệt
  `gsms.report.card.action_submit()`.
- **`_compute_can_publish` phải override thêm** — phát hiện khi code:
  `website.published.multi.mixin` gốc chỉ cho `can_publish=True` với
  chính `user_id` (Teacher) hoặc `group_website_slides_manager` (CRUD
  toàn company, không muốn cấp cho approver vì phá cách ly đa tenant) —
  `action_approve()` set `website_published=True` sẽ bị `AccessError`
  nếu không mở rộng `_compute_can_publish` để công nhận
  `group_school_admin`/`group_cha_xu` là approver hợp lệ.
- `create()`/`write()` **ép cứng** `visibility='members'` + `enroll='invite'`
  cùng lúc trong `vals` (không chỉ `visibility` — `_compute_enroll` phụ
  thuộc `visibility` không kịp chạy trước khi Postgres kiểm tra CHECK
  constraint `slide_channel_check_enroll` ngay trên câu INSERT đầu
  tiên, đã verify qua lỗi `CheckViolation` thật lúc code).
- `gsms_elearning/models/slide_slide.py` (`_inherit 'slide.slide'`):
  không thêm field nghiệp vụ mới, chỉ tự thêm `rel=0` vào URL YouTube
  lúc `create()`/`write()` (mục 5.6 — domain `youtube-nocookie.com` hoá
  ra Odoo gốc **đã tự dùng sẵn**, không cần code).

### 5.2 Phân quyền — `sudo()` + domain tường minh, KHÔNG dùng `ir.rule` mới cho Student/Parent

Thay thế hoàn toàn hướng "thêm `ir.rule`" ở bản dự thảo (đã chứng minh
không khả thi, xem mục 5.0). Dùng lại đúng pattern **"check trước,
sudo() sau"** đã dùng xuyên suốt `gsms_portal/controllers/gsms_website.py`:

- Mọi `slide.channel` LUÔN có `visibility='members'` (ép ở model) →
  base rule `rule_slide_channel_visibility_signed_in_user` chỉ cấp đọc
  qua `is_member`/`is_member_invited` — ta toàn quyền kiểm soát ai là
  member.
- **Danh sách/chi tiết khóa học** (`gsms_elearning/controllers/
  gsms_student_courses.py`, `_inherit` Python class
  `GsmsStudentPortal` để tái dùng `_get_current_student()`/
  `_is_student_parent()`/`_render_child_selector()`): query bằng
  `sudo()` với domain tường minh `[('subject_id.level_id', 'in',
  <levels từ enrollment active>), ('company_id', '=',
  student.company_id.id), ('state', '=', 'approved')]` — domain này
  MỚI là lớp bảo mật thật, không dựa vào `ir.rule`.
- **Lazy-join**: Student mở khóa học lần đầu → `channel.sudo()
  ._action_add_members(user.partner_id)` (method có sẵn) tạo
  `slide.channel.partner` thật. **Parent không tự ghi danh hộ con**
  (chỉ xem, không gọi `_action_add_members`).
- **⚠️ Bẫy đã gặp khi code**: sau lazy-join, phải **re-fetch KHÔNG
  sudo()** trước khi gọi `action_set_viewed()`/`_action_set_quiz_done()`
  hay đọc `user_has_completed`/`is_member` để hiển thị tiến độ — các
  field/method này tự đọc `self.env.user.partner_id`/`self.env.uid` để
  biết "đang xem là ai"; nếu gọi trên recordset đang `sudo()`, chúng ghi
  nhận nhầm tiến độ cho **OdooBot** (superuser) thay vì học sinh thật.
  Parent (không phải member) tiếp tục dùng `sudo()` xuyên suốt — ir.rule
  gốc chặn đọc non-sudo là đúng ý, không cố re-fetch cho Parent.
- **Teacher soạn bài** (`/gsms/courses/*`, ACL + `ir.rule` chuẩn, không
  cần sudo() để ĐỌC — chỉ cần sudo() khi CREATE, xem mục 5.1b): dùng
  ACL/`ir.rule` thật (`rule_gsms_elearning_slide_channel_teacher`),
  không qua route Student.
- **Không thêm ACL cho `group_student`/`group_parent`** trên
  `slide.channel`/`slide.slide` — `website_slides` đã tự cấp `read=1`
  cho `base.group_portal`/`base.group_user` trong ACL gốc của nó, đủ
  dùng kết hợp với domain tường minh ở trên.

### 5.1b Bẫy `create()` của `website_slides` — vì sao Teacher phải `sudo()` khi tạo khóa học/bài học

Phát hiện khi viết test: `website_slides.slide_channel.create()` GỐC tự
thêm creator vào `channel_partner_ids` (field
`groups='website_slides.group_website_slides_officer'`) nếu
`vals.get('channel_partner_ids')` rỗng và user không phải superuser —
Teacher GSMS không thuộc group officer đó nên `create()` trần luôn bị
`AccessError`. **Route Portal của Teacher (`gsms_teacher_courses.py`)
dùng `sudo()` để CREATE** (course/lesson/question) sau khi đã tự check
`has_group('gsms_core.group_teacher')` + (với update) verify sở hữu qua
search non-sudo trước — đúng pattern "check trước, sudo() sau". Method
hành động state-machine (`action_submit()`) vẫn gọi KHÔNG sudo vì
Teacher đã có đủ quyền ORM thật trên khóa học của chính mình.

### 5.3 Bảng xếp hạng (Leaderboard) — `/student/leaderboard`

Đã verify: domain nhiều tầng quan hệ (`student_id.enrollment_ids...`)
hoạt động bình thường với `_get_user_ids_ranked_by_karma`/
`_get_tracking_karma_gain_position` vì 2 method này build SQL qua
`env['res.users']._search(domain, bypass_access=True)` chuẩn của ORM —
**không cần thêm field denormalize** trên `res.users` như lo ngại ở bản
dự thảo.

- `request.env['res.users'].sudo()._get_user_ids_ranked_by_karma(domain, from_date, to_date, limit=10)`
  cho Top 10 (xếp theo **karma GAIN trong khoảng ngày**, không phải
  tổng karma trọn đời — đúng ý "reset theo kỳ").
- Theo Lớp: `[('student_id.enrollment_ids.active','=',True),
  ('student_id.enrollment_ids.class_id','in', classes.ids)]`; theo Xứ
  đoàn: `[('company_id','=', student.company_id.id)]`; cả 2 luôn kèm
  `('student_id','!=',False)` để loại Teacher/Admin khỏi bảng xếp hạng.
- Reset theo Kỳ: `from_date`/`to_date` = `date_start`/`date_end` của
  `gsms.term` hiện tại, tái dùng `_get_class_terms()`
  (`GsmsPortalTermMixin`, không phải `_get_current_term()` như bản dự
  thảo ghi nhầm — đây là bản hỗ trợ nhiều lớp).
- Vị trí của chính học sinh: **chỉ dùng
  `_get_tracking_karma_gain_position(domain, from_date, to_date)`**
  (không dùng `_get_karma_position()` — method đó tính theo TỔNG karma
  trọn đời, không nhận `from_date`/`to_date`, không khớp yêu cầu reset
  theo kỳ). Parent xem leaderboard của con qua `res.users` tìm bằng
  `student_id` (không phải chính tài khoản Parent).
- **Bẫy đã gặp khi viết test**: ghi trực tiếp `res.users.karma` (thay vì
  chỉ tạo `gamification.karma.tracking`) khiến `gamification`'s
  `write()` override tự tạo THÊM 1 tracking record với
  `tracking_date=hôm nay` — làm sai lệch test reset-theo-kỳ. Test/seed
  dữ liệu karma cho tính năng này chỉ nên tạo thẳng
  `gamification.karma.tracking`, không set `karma` trực tiếp.

### 5.4 Chấm điểm quiz — đã chốt dùng nguyên trạng cơ chế gốc

Đề xuất ban đầu ("sai lần 1 → -25%, sai lần 2 → -50%... tính theo từng
câu hỏi riêng lẻ") **không có sẵn** trong cả 2 engine đã khảo sát
(`slide.question`/`slide.answer` chỉ thưởng theo số lần thử của *cả
slide*; `survey.survey` chấm theo *cả bài* nộp 1 lần) — cần 1 model mới
mới làm được đúng như đề xuất. Sau khi cân nhắc (mục 9), **đã chốt bỏ
mô hình mới, dùng thẳng cơ chế gốc của `website_slides`**:

- Dùng nguyên trạng `slide.question`/`slide.answer` (câu hỏi/đáp án
  đúng-sai phẳng) cho quiz trong bài học.
- Điểm thưởng cấu hình qua field có sẵn trên `slide.slide`:
  `quiz_first_attempt_reward` (mặc định 10) →
  `quiz_second_attempt_reward` (7) → `quiz_third_attempt_reward` (5) →
  `quiz_fourth_attempt_reward` (2, áp dụng cho mọi lần thử từ lần 4 trở
  đi) — **không cần code**, chỉ cấu hình số điểm lúc soạn bài nếu muốn
  khác giá trị mặc định.
- Đơn vị "làm lại" là **cả bài quiz của 1 slide** (không phải từng câu
  hỏi) — chấp nhận đánh đổi độ chi tiết để không phải xây thêm model
  mới, đúng tinh thần `CLAUDE.md` mục 3.1/9 (tận dụng tối đa Odoo base,
  không tự viết lại khi đã có cơ chế tương đương và người dùng chấp
  nhận đơn giản hoá).
- Vẫn giữ khuyến nghị **hoán vị thứ tự đáp án hiển thị mỗi lần thử lại**
  (bài học từ Khan Academy, mục 2) — **chưa làm ở đợt này** (không phải
  yêu cầu bắt buộc, để đánh giá sau nếu cần).
- **Method thật đã dùng** (`gsms_elearning/controllers/
  gsms_student_courses.py:quiz_submit`): validate đáp án đúng/sai qua
  `question.answer_ids.filtered('is_correct')` hoàn toàn phía server,
  rồi gọi đúng 2 method gốc theo thứ tự
  `slide.action_set_viewed(quiz_attempts_inc=True)` →
  `slide._action_set_quiz_done(completed=all_correct)` — **không tự
  viết logic cộng điểm**.
- **Bẫy đã gặp khi code**: `slide.slide` có field `website_published`
  **riêng** (không tự theo `channel.website_published`) —
  `_action_set_quiz_done()` chặn cứng nếu slide chưa published, nên
  Teacher tạo bài học phải set `is_published=True` ngay từ lúc tạo
  (an toàn vì domain hiển thị thật cho Student vẫn dựa vào
  `channel.state == 'approved'`, không phải cờ này).

### 5.5 An toàn trẻ em — chặn `website_profile` (đã triển khai, 2 lớp)

1. `gsms_elearning/models/res_users.py`: override property
   `SELF_WRITEABLE_FIELDS` loại bỏ `website_published` — không ai tự
   bật public hồ sơ qua `/profile/user/save` được nữa.
2. `gsms_elearning/controllers/website_profile_block.py`: Python
   subclass `website_profile.controllers.main.WebsiteProfile`
   (`_inherit` controller chuẩn của Odoo — decorator `@http.route()`
   rỗng kế thừa route config gốc), override TOÀN BỘ route public
   (`view_user_profile`, `get_user_profile_avatar`, `view_all_users_page`,
   `view_ranks_badges`, `save_edited_profile`, `send_validation_email`,
   `validate_email`, `validate_email_done`) → `request.not_found()`/
   `UserError`. Verify bằng HttpCase: `/profile/users`,
   `/profile/user/<id>`, `/profile/ranks_badges` đều trả **404** kể cả
   khi đăng nhập.
3. Badge (`gamification.badge`, `rule_auth='nobody'`): **chưa làm** —
   lùi lại đúng kế hoạch mục 8 (không phải phần lõi).

### 5.6 Video an toàn cho trẻ em (đã triển khai — đơn giản hơn dự kiến)

Khảo sát source code phát hiện `website_slides._compute_embed_code()`
**đã tự dùng domain `youtube-nocookie.com` mặc định** (không phải do ta
code) — chỉ còn thiếu `rel=0` (tắt gợi ý video liên quan). Thay vì field
`safe_embed_url` riêng như dự tính ban đầu, `gsms_elearning/models/
slide_slide.py` chỉ cần tự thêm `rel=0` vào query string của `url` lúc
`create()`/`write()` khi phát hiện URL YouTube — `embed_code` gốc tự
forward nguyên query string nên không cần override thêm gì khác.

## 6. Bảo mật & quyền riêng tư trẻ em — checklist

1. **Không có bề mặt public/anonymous nào** — mọi route dưới
   `/student/*`, `auth='user'` (giống toàn bộ Portal hiện tại).
   **Cập nhật khi code**: `website_slides` bắt buộc kéo theo
   `website_profile` (dependency cứng, không thể "không cài đặt" như dự
   thảo ban đầu) — đã xử lý bằng cách **chặn cứng toàn bộ route public**
   của `website_profile` thay vì tránh cài nó, xem mục 5.5. Không cài
   `website_slides_forum` (không phải dependency bắt buộc, không cần lo).
2. **Tắt hoàn toàn tính năng rating/bình luận công khai** của
   `slide.channel`/`slide.slide` (`rating.mixin`, `allow_comment`) — đã
   đạt được tự nhiên vì Portal Student/Parent dùng template tự viết
   riêng của `gsms_elearning` (`gsms_elearning_templates.xml`), không
   `t-call` bất kỳ template gốc nào của `website_slides` nên UI
   rating/comment gốc không bao giờ render ra.
3. **Không cho học sinh tự trao huy hiệu/điểm cho nhau** — **chưa làm**
   (badge lùi lại theo mục 8, xem mục 5.5.3); không có badge nào được
   tạo ở đợt này nên không có rủi ro tự trao đổi.
4. **Media an toàn cho trẻ em**: nhúng YouTube ở chế độ **unlisted**
   (Vimeo chưa hỗ trợ ở UI soạn bài đợt này — chỉ YouTube, xem mục 7).
   Domain `youtube-nocookie.com` **là mặc định gốc của `website_slides`**
   (không phải do ta code); `rel=0` do `gsms_elearning` tự thêm vào URL
   lúc lưu — xem mục 5.6.
5. **Audit trail đầy đủ**: mọi lần cộng điểm đều qua
   `gamification.karma.tracking` (đã có sẵn `reason`/`origin_ref`) —
   không tự viết cơ chế cộng điểm song song làm mất audit.
6. **Không rò rỉ dữ liệu chéo giáo xứ**: mọi domain xếp hạng/nội dung
   đều phải lọc theo `company_id` hiện tại của user — bắt buộc có test
   xác nhận 2 company khác nhau không thấy dữ liệu của nhau (đúng
   nguyên tắc multi-tenant xuyên suốt dự án).
7. **Chống gian lận cơ bản**:
   - Chấm điểm/số lần sai xử lý **hoàn toàn phía server**
     (`gsms_student_courses.py:quiz_submit`, route `type='http'` POST
     form thường — không phải `jsonrpc` như dự thảo, nhất quán với style
     form-POST của các route composer khác trong `gsms_elearning`),
     không tin dữ liệu điểm số gửi từ client.
   - Không cho phép 1 request tự khai "đã đúng" mà không đối chiếu
     `is_correct` thật của `slide.answer` trong DB — đã làm đúng như
     vậy (`quiz_submit` chỉ nhận `answer_id` đã chọn).
   - **Rate limit chống dò đáp án hàng loạt: chưa làm ở đợt này** — ghi
     nhận là giới hạn còn tồn tại, cân nhắc bổ sung sau nếu phát hiện
     lạm dụng thực tế (không phải phần lõi).
   - **Giới hạn đã biết, không giải quyết trong phạm vi này**: phụ
     huynh có thể đăng nhập bằng tài khoản của con để làm hộ quiz — đây
     là giới hạn cố hữu của mọi nền tảng học online tự học ở nhà (kể cả
     Khan Academy/Duolingo), không có giải pháp kỹ thuật triệt để nếu
     không thêm xác thực sinh trắc/giám sát — không đặt mục tiêu giải
     quyết ở giai đoạn này, chỉ ghi nhận.
8. **RBAC**: dùng đúng `res.groups`/`ir.model.access.csv` hiện có —
   Teacher: read/write/create trên khóa học của mình (chưa `approved`,
   qua `ir.rule` mới `rule_gsms_elearning_slide_channel_teacher`/
   `_slide_slide_teacher`); School Admin/Cha xứ/Trưởng xứ đoàn: đọc mọi
   trạng thái trong company của mình (`rule_gsms_elearning_*_management`
   — cần để duyệt cả khóa học chưa `approved`), thêm quyền
   `action_approve`/`action_reject` (code tay `has_group()`, đúng
   `CLAUDE.md` mục 3.2 — không qua ACL CRUD chuẩn cho hành động đặc
   biệt); Student/Parent: **không có ACL/`ir.rule` riêng nào** —
   `slide.channel.partner`/`slide.slide.partner` có ACL gốc `0/0/0/0`
   cho mọi user thường (chỉ officer/manager của `website_slides` mới
   CRUD trực tiếp được), nên việc "không ghi hộ người khác" đến từ 2
   lớp: (a) route Portal luôn dùng `self.env.user`/`student` đã xác
   thực qua session, không nhận `user_id` từ input; (b)
   `action_set_viewed`/`_action_set_quiz_done` (method gốc) tự đọc
   `self.env.user.partner_id`, không nhận partner từ tham số.

## 7. UX theo từng vai trò (đã triển khai — video YouTube + tài liệu PDF + quiz)

- **Giáo lý viên** (`/gsms/courses/*`, module `gsms_elearning`, link
  vào từ `gsms_account_menu` "My Courses" — không dùng giao diện Admin
  eLearning gốc, nhất quán "mọi thứ qua Portal" đang có cho Teacher):
  tạo khóa học (chọn Môn), thêm bài học (Video YouTube/Tài liệu PDF
  upload/Quiz), soạn câu hỏi quiz (1 đáp án đúng/4 lựa chọn), nút "Submit
  for Approval" thay vì "Công khai" trực tiếp.
- **School Admin/Cha xứ**: duyệt qua **Admin backend gốc** (không phải
  Portal) — inherit view Admin của `slide.channel`
  (`views/slide_channel_views.xml`) thêm statusbar + nút
  Approve/Reject; nhận `mail.activity` "Review course" giống luồng
  `gsms.report.card`.
- **Học sinh** (`/student/courses/*` + tab "Courses" mới trên nav):
  danh sách khóa học đúng khối+công ty của mình (đã duyệt) → tự động
  ghi danh khi mở khóa học lần đầu → xem video/tài liệu (tự đánh dấu đã
  xem khi mở trang) → làm quiz (chấm ngay, hiện đúng/sai) → thấy điểm
  qua `/student/leaderboard` (link trong trang danh sách khóa học, xếp
  hạng Lớp/Xứ đoàn).
- **Phụ huynh**: xem được khóa học/bài học của con (không tự ghi danh
  hộ, không có form nộp quiz) — **giới hạn đã biết**: chưa hiện được
  tick "con đã hoàn thành bài nào" (cần tra theo `partner_id` của con,
  ngoài phạm vi tối thiểu đợt này) và tải tài liệu PDF có thể bị chặn
  do Parent không phải `channel` member; không ngăn được việc đăng nhập
  bằng tài khoản con như đã nêu ở mục 6.7.

## 8. Phạm vi KHÔNG làm trong đợt này (đã chốt)

- Không dùng `gamification.karma.rank` (đã chốt mục 4.7 — thang rank
  toàn hệ thống, không công bằng giữa các giáo xứ quy mô khác nhau).
- Không tạo model `gsms.slide.question.attempt` (đã chốt mục 4.4 —
  dùng nguyên trạng cơ chế thưởng theo số lần thử của `website_slides`).
- Không cài `website_slides_forum` (không phải dependency bắt buộc).
  **`website_profile` không tránh cài được** (dependency cứng của
  `website_slides`) — đã chặn cứng toàn bộ route public của nó thay vì
  tránh cài, xem mục 5.5.
- Không làm streak (chuỗi ngày học liên tục) đợt đầu — dễ gây áp lực
  nếu làm sai cách (mục 2), để đánh giá riêng nếu người dùng thực sự
  muốn sau khi có dữ liệu sử dụng thật.
- Không làm huy hiệu (badge) tùy biến phong phú ngay từ đầu — chỉ 1-2
  badge cơ bản ("Hoàn thành khóa học X") qua `goal_definition_ids`, mở
  rộng sau.

## 9. Quyết định bổ sung đã chốt với người dùng (2026-08-28)

Tất cả câu hỏi mở đặt ra ở bản nháp đầu đã được người dùng trả lời —
xem lại đầy đủ ở mục 4 (item 4-9). Tóm tắt nhanh:

1. **Chấm điểm quiz**: đơn giản hoá, dùng nguyên trạng cơ chế gốc
   `website_slides` (thưởng theo số lần thử của cả bài quiz) — **không**
   tạo model mới `gsms.slide.question.attempt`.
2. **UI soạn khóa học**: tự viết trong Portal — thực tế nằm ở module
   mới `gsms_elearning` (không phải `gsms_portal`, xem mục 5.0 lý do
   tách module).
3. **Chu kỳ reset bảng xếp hạng**: theo Kỳ học (`gsms.term`).
4. **Rank/Level**: bỏ qua, chỉ giữ điểm số + thứ tự xếp hạng.
5. **Lưu trữ video**: nhúng YouTube unlisted + `youtube-nocookie.com`
   (Vimeo chưa hỗ trợ ở UI soạn bài đợt này — chỉ thêm khi có nhu cầu
   thật, không phải quyết định đổi ý).
6. **Hiển thị leaderboard**: Top 10 + luôn hiển thị vị trí/điểm hiện tại
   của chính học sinh.

Không còn câu hỏi mở nào chặn việc bắt đầu triển khai thật (mục 10).

## 10. Kế hoạch triển khai — đã hoàn thành (thứ tự thật đã làm)

1. [x] Module mới `gsms_elearning/` (`depends: gsms_core, gsms_portal,
   website_slides`) — cài tự động kéo theo `website_profile`/
   `gamification`, không lỗi.
2. [x] Chặn an toàn trẻ em (`website_profile`, mục 5.5) — làm ngay sau
   khi cài, trước khi có route Student nào.
3. [x] `_inherit slide.channel`/`slide.slide`: `subject_id`, `state` +
   workflow duyệt, ép `visibility='members'` (mục 5.1), + `ir.rule`
   Teacher/Management (mục 5.2, KHÔNG phải "ir.rule cho
   group_student/group_parent" như dự thảo — hướng đó không khả thi,
   xem mục 5.0).
4. [x] Route + UI Teacher soạn bài (`/gsms/courses/*`, `gsms_elearning`
   — không phải `gsms_portal`).
5. [x] Route + UI Student/Parent xem khóa học + lazy-join + quiz
   (`/student/courses/*`) — verify cách ly đa tenant bằng test.
6. [x] Route + UI leaderboard (`/student/leaderboard`, mục 5.3).
7. [x] Video an toàn (`rel=0`, mục 5.6). Badge cơ bản: **chưa làm —
   lùi lại** (không phải phần lõi, mục 8).
8. [x] Chạy toàn bộ test suite dự án — không regression ở
   `gsms_core`/`gsms_portal` hiện có.
9. [x] Cập nhật tài liệu này (mục 5 viết lại theo kiến trúc thật, trạng
   thái đổi thành "Đã triển khai").

## 11. Tiêu chí hoàn thành (DoD)

- [x] Giáo lý viên tạo được khóa học (`/gsms/courses/new`), thêm bài
  học (Video/Tài liệu/Quiz), nộp duyệt.
- [x] School Admin/Cha xứ duyệt được qua Admin backend (statusbar +
  Approve/Reject trên form `slide.channel`).
- [x] Học sinh chỉ thấy khóa học đã duyệt đúng khối+company của mình
  (`test_student_does_not_see_unapproved_course`,
  `test_student_cannot_access_other_company_course`).
- [x] Điểm cộng đúng cho quiz qua `action_set_viewed`/
  `_action_set_quiz_done` gốc, có audit trail qua
  `gamification.karma.tracking` (không tự viết cơ chế cộng điểm song
  song).
- [x] Bảng xếp hạng đúng phạm vi Lớp/Xứ đoàn, reset theo Kỳ, không lộ
  chéo company (`test_leaderboard_class_scope_excludes_other_company`,
  `test_leaderboard_company_scope_excludes_other_company`,
  `test_leaderboard_resets_by_term_excludes_old_karma`).
- [x] Không có bề mặt public/anonymous nào lộ dữ liệu trẻ em —
  `/profile/*` trả 404 kể cả khi đăng nhập
  (`test_website_profile_routes_blocked`).
- [x] Test HttpCase xác nhận `sudo()`+domain tường minh cách ly đúng
  (thay cho "test OR-domain" ở dự thảo — cơ chế đó không được dùng),
  test đa tenant, test lazy-join.
- [x] Toàn bộ test suite dự án: **0 failed, 0 error(s) of 359 tests**
  (`gsms_core` 255, `gsms_portal` 154, `gsms_elearning` 28+context —
  chạy `-u gsms_core,gsms_portal,gsms_elearning --test-enable`,
  2026-08-30).
- [x] Cập nhật trạng thái tài liệu thành "Đã triển khai".
- [ ] Verify bằng mắt trên trình duyệt thật (Teacher soạn 1 khóa học,
  Admin duyệt, Student học/làm quiz, xem leaderboard) — **chưa làm**,
  cần người dùng tự xác nhận (bài học từ bug `res.partner` ở Giai đoạn
  12: HttpCase không mô phỏng đủ mọi tương tác JS/UI thật).
- [ ] Badge cơ bản (`rule_auth='nobody'`) — lùi lại, không phải điều
  kiện hoàn thành phần lõi.
