# Giai đoạn 11 — Khóa học Online theo Môn + Tích điểm/Xếp hạng

> **Trạng thái:** Dự thảo — **chỉ phân tích & lên kế hoạch, chưa code**.
> Toàn bộ câu hỏi mở đã được người dùng chốt (xem mục 9) — sẵn sàng để
> triển khai thật theo mục 10 khi được yêu cầu.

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

## 5. Kiến trúc đề xuất

### 5.1 Cấu trúc khóa học

- 1 `slide.channel` (`_inherit`, thêm field `subject_id` m2o
  `gsms.subject`) = 1 khóa học cho 1 **môn** của 1 **khối** (vì
  `gsms.subject` đã có `level_id` sẵn — không cần thêm field khối
  riêng). Nhiều lớp cùng khối dùng chung 1 khóa học.
- `slide.slide` (bài học) dùng nguyên trạng: video, tài liệu, quiz, có
  thể nhóm theo `is_category` (chương).
- **Trạng thái duyệt** — tái dùng đúng pattern đã kiểm chứng ở
  `gsms.report.card` (`giai-doan-3-diem-hoc-ba.md`): thêm field `state`
  (`draft`/`submitted`/`approved`/`rejected`) qua `_inherit` trên
  `slide.channel`, override `write()` chặn ghi trực tiếp `state`/
  `website_published` ngoài các action có kiểm tra quyền (giống guard
  `ALLOW_STATE_WRITE_KEY` đã có ở `gsms_report_card.py`). `action_submit()`
  tạo `mail.activity` giao cho School Admin/Cha xứ (dùng
  `mail.activity.mixin` sẵn có trên `slide.channel`? — **cần verify**:
  agent khảo sát không xác nhận `slide.channel` có kế thừa
  `mail.activity.mixin` hay không, chỉ thấy `rating.mixin` — nếu chưa
  có, thêm qua `_inherit` là thao tác nhỏ, không phải model mới). Chỉ
  `action_approve()` (giới hạn `has_group('gsms_core.group_school_admin')`
  hoặc `group_cha_xu`) mới được set `website_published=True`.

### 5.2 Phân quyền hiển thị theo Lớp/Môn — dùng `ir.rule`, không dùng group-sync

Thay vì cơ chế `enroll_group_ids` gốc (đòi hỏi tự đồng bộ `res.groups`
theo từng lớp/khối, tạo gánh nặng vận hành khi lớp được tạo/archive mỗi
năm học — đúng như agent khảo sát cảnh báo), đề xuất **thêm `ir.rule`**
riêng cho `group_student`/`group_parent` trên `slide.channel`/`slide.slide`
(giống 100% pattern đang dùng cho mọi model `gsms.*` khác trong dự án):

- Student: domain `[('subject_id.level_id', 'in',
  user.student_id.enrollment_ids.filtered('active').class_id.level_id.ids),
  ('state', '=', 'approved')]`.
- Parent: tương tự nhưng qua `user.partner_id.gsms_student_ids`.

⚠️ **Rủi ro kỹ thuật cần verify bằng test trước khi tin tưởng** (không
đoán): `website_slides` đã có sẵn `ir.rule` riêng cho
`base.group_portal` (`rule_slide_channel_visibility_signed_in_user`,
yêu cầu `is_member`/`is_member_invited`). Odoo kết hợp domain nhiều
`ir.rule` theo group bằng **OR** (không phải AND) khi cùng model có
nhiều rule gắn với các group khác nhau mà user đang có — về lý thuyết
rule mới gắn `group_student`/`group_parent` sẽ **mở rộng** quyền đọc
(OR với rule portal gốc), không bị rule gốc chặn lại. Đây là hành vi
tiêu chuẩn của Odoo nhưng **bắt buộc có test HttpCase xác nhận thực tế**
trước khi coi là xong (một Student không phải "member" của channel vẫn
đọc được đúng khóa học thuộc khối của mình, và **không** đọc được khóa
học khối khác) — vì đây là điểm có thể sai lệch nếu hiểu nhầm cơ chế
kết hợp rule.

- **Việc "ghi danh" (enrollment, để tiến độ/karma hoạt động)** vẫn cần
  tạo bản ghi `slide.channel.partner` thật (không chỉ có quyền đọc) —
  đề xuất: tự động tạo (`sudo()`) khi Student lần đầu vào xem 1 bài học
  thuộc khóa học họ có quyền đọc (lazy-join), thay vì đồng bộ hàng loạt
  theo lớp — đơn giản hơn, và khớp đúng lúc học sinh thực sự bắt đầu
  học. Cần xác nhận method chính xác để tạo membership
  (`_action_add_members` hay tương đương) lúc code, agent khảo sát chưa
  xác nhận rõ tên method này.

### 5.3 Bảng xếp hạng (Leaderboard)

Route Portal mới (nằm trong `/student/*` theo Giai đoạn 10), ví dụ
`GET /student/leaderboard`:

- Gọi `request.env['res.users'].sudo()._get_user_ids_ranked_by_karma(domain, from_date, to_date, limit=N)`.
- **Theo Lớp**: `domain` lọc theo học sinh cùng lớp (khuyến nghị thêm 1
  field mới **stored, related** trên `res.users` — ví dụ
  `gsms_class_id` — để domain là 1 cột thật trên `res.users` thay vì
  phải nối qua `student_id.enrollment_ids.class_id` nhiều tầng, vì
  method này chạy SQL thô join thẳng bảng `res_users` — **cần verify
  domain nhiều tầng quan hệ có hoạt động được với method này hay không
  trước khi quyết định có cần thêm field related hay không**, tương tự
  cách `gsms.attendance.is_present` đã làm — 1 field denormalize nhỏ
  cho hiệu năng, có tiền lệ trong dự án).
- **Theo Xứ đoàn**: `domain = [('company_id', '=', user.company_id.id)]`
  — **không cần field mới**, `res.users.company_id` đã có sẵn (đa
  tenant qua `res.company` là nguyên tắc lõi của dự án).
- **Reset theo kỳ** (đã chốt mục 4.6): dùng tham số `from_date`/`to_date`
  của chính method có sẵn — lọc theo `gsms.term` hiện tại (tái dùng
  `_get_current_term()` đã có trong `gsms_website.py`) thay vì cộng dồn
  karma vô thời hạn.
- **Hiển thị** (đã chốt mục 4.9): tên thật + điểm, **Top 10** theo đúng
  phạm vi domain (lớp/xứ đoàn) + **luôn kèm 1 dòng riêng hiển thị vị
  trí/điểm hiện tại của chính học sinh đang xem** nếu không nằm trong
  Top 10 (dùng `_get_karma_position(domain)`/`_get_tracking_karma_gain_position(domain, from_date, to_date)`
  có sẵn — cùng nhóm method với `_get_user_ids_ranked_by_karma`, không
  cần tự tính lại thứ hạng).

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
  (bài học từ Khan Academy, mục 2) nếu framework quiz hiện có của
  `website_slides` hỗ trợ tuỳ chọn này — xác nhận lúc code, không phải
  yêu cầu bắt buộc.

## 6. Bảo mật & quyền riêng tư trẻ em — checklist

1. **Không có bề mặt public/anonymous nào** — mọi route dưới
   `/student/*`, `auth='user'` (giống toàn bộ Portal hiện tại), không
   cài đặt `website_profile`/`website_slides_forum` (theo cảnh báo của
   agent khảo sát: 2 module này mặc định public-facing, không phù hợp
   trẻ em).
2. **Tắt hoàn toàn tính năng rating/bình luận công khai** của
   `slide.channel`/`slide.slide` (`rating.mixin`, `allow_comment`) —
   đặt `allow_comment=False` mặc định, ẩn UI bình luận/đánh giá sao
   trong template Portal tự viết (không dùng template gốc của
   `website_slides`).
3. **Không cho học sinh tự trao huy hiệu/điểm cho nhau** —
   `gamification.badge.rule_auth='nobody'` cho mọi badge của tính năng
   này (chỉ hệ thống tự cấp qua hoàn thành khóa học).
4. **Media an toàn cho trẻ em**: đã chốt (mục 4.8) nhúng YouTube/Vimeo
   ở chế độ **unlisted** — **bắt buộc** dùng domain
   `youtube-nocookie.com` và tắt gợi ý video liên quan (`rel=0`) để
   tránh trẻ bị dẫn sang nội dung không kiểm soát ngoài nền tảng. Đây
   là điều kiện bắt buộc đi kèm quyết định dùng YouTube/Vimeo, không
   phải tuỳ chọn.
5. **Audit trail đầy đủ**: mọi lần cộng điểm đều qua
   `gamification.karma.tracking` (đã có sẵn `reason`/`origin_ref`) —
   không tự viết cơ chế cộng điểm song song làm mất audit.
6. **Không rò rỉ dữ liệu chéo giáo xứ**: mọi domain xếp hạng/nội dung
   đều phải lọc theo `company_id` hiện tại của user — bắt buộc có test
   xác nhận 2 company khác nhau không thấy dữ liệu của nhau (đúng
   nguyên tắc multi-tenant xuyên suốt dự án).
7. **Chống gian lận cơ bản**:
   - Chấm điểm/số lần sai xử lý **hoàn toàn phía server** (route
     `type='jsonrpc'`), không tin dữ liệu điểm số gửi từ client.
   - Không cho phép 1 request tự khai "đã đúng" mà không đối chiếu
     `is_correct` thật của `slide.answer` trong DB.
   - Giới hạn tốc độ gọi API quiz-submit (rate limit theo user/route,
     tương tự khuyến nghị OWASP) để tránh script dò đáp án hàng loạt —
     cụ thể hoá cơ chế lúc code (vd. đếm số request trong khoảng thời
     gian ngắn qua `ir.config_parameter`/cache đơn giản, không cần
     framework rate-limit ngoài).
   - **Giới hạn đã biết, không giải quyết trong phạm vi này**: phụ
     huynh có thể đăng nhập bằng tài khoản của con để làm hộ quiz — đây
     là giới hạn cố hữu của mọi nền tảng học online tự học ở nhà (kể cả
     Khan Academy/Duolingo), không có giải pháp kỹ thuật triệt để nếu
     không thêm xác thực sinh trắc/giám sát — không đặt mục tiêu giải
     quyết ở giai đoạn này, chỉ ghi nhận.
8. **RBAC**: dùng đúng `res.groups`/`ir.model.access.csv` hiện có —
   Teacher: read/write/create trên khóa học của mình (chưa `approved`);
   School Admin/Cha xứ: thêm quyền `action_approve`/`action_reject`
   (code tay `has_group()`, đúng `CLAUDE.md` mục 3.2 — không qua ACL
   CRUD chuẩn cho hành động đặc biệt); Student/Parent: chỉ đọc + ghi
   đúng bản ghi tiến độ/quiz của chính mình (không ghi hộ người khác —
   `ir.rule` chặn `write` trên `slide.channel.partner`/attempt model
   của người khác).

## 7. UX theo từng vai trò (tóm tắt, chi tiết hoá lúc thiết kế template)

- **Giáo lý viên**: soạn khóa học trong Portal (đã chốt mục 4.5 — tự
  viết trang soạn bài trong `gsms_portal`, không dùng giao diện Admin
  eLearning gốc, nhất quán "mọi thứ qua Portal" đang có cho Teacher).
  Nút "Gửi duyệt" thay vì "Công khai" trực tiếp.
- **School Admin/Cha xứ**: nhận `mail.activity` "Khóa học chờ duyệt",
  xem trước nội dung, Duyệt/Từ chối (kèm lý do, giống luồng
  `gsms.report.card`).
- **Học sinh**: vào `/student/courses` → danh sách khóa học đúng khối
  của mình → học bài → làm quiz → thấy điểm/tiến độ → vào
  `/student/leaderboard` xem xếp hạng lớp/xứ đoàn.
- **Phụ huynh**: xem tiến độ/điểm của con (không làm quiz hộ về mặt
  giao diện — nút làm bài chỉ hiện cho Student, Parent ở chế độ xem;
  không ngăn được việc đăng nhập bằng tài khoản con như đã nêu ở mục
  6.7).

## 8. Phạm vi KHÔNG làm trong đợt này (đã chốt)

- Không dùng `gamification.karma.rank` (đã chốt mục 4.7 — thang rank
  toàn hệ thống, không công bằng giữa các giáo xứ quy mô khác nhau).
- Không tạo model `gsms.slide.question.attempt` (đã chốt mục 4.4 —
  dùng nguyên trạng cơ chế thưởng theo số lần thử của `website_slides`).
- Không cài `website_slides_forum`/`website_profile` (public-facing,
  không phù hợp trẻ em).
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
2. **UI soạn khóa học**: tự viết trong Portal (`gsms_portal`).
3. **Chu kỳ reset bảng xếp hạng**: theo Kỳ học (`gsms.term`).
4. **Rank/Level**: bỏ qua, chỉ giữ điểm số + thứ tự xếp hạng.
5. **Lưu trữ video**: nhúng YouTube/Vimeo unlisted + `youtube-nocookie.com`.
6. **Hiển thị leaderboard**: Top 10 + luôn hiển thị vị trí/điểm hiện tại
   của chính học sinh.

Không còn câu hỏi mở nào chặn việc bắt đầu triển khai thật (mục 10).

## 10. Kế hoạch triển khai — các bước theo thứ tự

1. Cài `website_slides` làm dependency của `gsms_core` hoặc 1 module
   con mới (vd. `gsms_elearning/`) — quyết định lúc code có tách module
   riêng hay gộp vào `gsms_core`/`gsms_portal` theo đúng ranh giới kiến
   trúc hiện có (data/Admin vs Portal UI). Không cần
   `website_slides_survey` (đã chốt không dùng `survey.survey`).
2. `_inherit slide.channel`: thêm `subject_id`, `state` + workflow
   duyệt (mục 5.1).
3. `ir.rule` mới cho `group_student`/`group_parent` trên
   `slide.channel`/`slide.slide` (mục 5.2) — viết test xác nhận cơ chế
   OR domain trước khi làm tiếp các bước sau.
4. Cơ chế ghi danh tự động (lazy-join) khi Student/Parent xem bài học
   lần đầu.
5. Cấu hình điểm thưởng quiz theo mục 5.4 (chỉnh giá trị field có sẵn
   nếu cần khác mặc định) — không cần code chấm điểm riêng.
6. Route `/student/courses`, `/student/courses/<id>`, bài học, quiz —
   nằm trong `gsms_portal` theo đúng route `/student/*` của Giai đoạn 10.
7. Route `/student/leaderboard` (mục 5.3).
8. Khoá các bề mặt public không phù hợp (mục 6.1/6.2), đảm bảo video
   nhúng đúng cấu hình `youtube-nocookie`/`rel=0` (mục 6.4).
9. Test + verify bằng mắt theo `CLAUDE.md` mục 6/7 (đặc biệt: 2 company
   khác nhau không lộ dữ liệu nhau — mục 6.6).

## 11. Tiêu chí hoàn thành (DoD) — áp dụng khi triển khai thật

- Giáo lý viên tạo được khóa học, School Admin/Cha xứ duyệt được, Học
  sinh chỉ thấy khóa học đã duyệt đúng khối của mình.
- Điểm cộng đúng cho cả hoàn thành bài học và quiz, có audit trail qua
  `gamification.karma.tracking`.
- Bảng xếp hạng đúng phạm vi Lớp/Xứ đoàn, không lộ chéo company.
- Không có bề mặt public/anonymous nào lộ dữ liệu trẻ em ra internet.
- Test HttpCase xác nhận rule OR-domain hoạt động đúng (mục 5.2), test
  chống ghi hộ (mục 6.8), test đa tenant (mục 6.6).
- Cập nhật trạng thái tài liệu thành "Đã triển khai" sau khi verify
  xong, đúng `CLAUDE.md` mục 6.
