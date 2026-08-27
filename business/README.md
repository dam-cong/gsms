# Chiến lược kinh doanh GSMS

> **Trạng thái:** Dự thảo

Tài liệu này tổng hợp buổi thảo luận chiến lược kinh doanh cho GSMS (xem
[../README.md](../README.md) và [../docs/PROJECT_OVERVIEW.md](../docs/PROJECT_OVERVIEW.md)
cho phần nghiệp vụ/kỹ thuật). Đây là tài liệu **kinh doanh**, không phải
kế hoạch kỹ thuật — không thay thế quy trình `docs/giai-doan-*.md`.

## 1. Bối cảnh

Sản phẩm GSMS (quản lý trường Giáo lý trên nền Odoo 19) đã triển khai
xong Giai đoạn 1–2 (core admin + Website Teacher/điểm danh). Người
sáng lập dự định biến sản phẩm thành một doanh nghiệp, đã có quan hệ
sẵn với một vài giáo xứ cụ thể, và cần một nguồn thu bền vững lâu dài
chứ không chỉ là công cụ nội bộ.

### Ý tưởng ban đầu (đã điều chỉnh)

Ý tưởng ban đầu là áp dụng mô hình tăng trưởng tiêu dùng đại chúng:

```
Free Utility → Traffic → Retention → Monetization (ads/affiliate/subscription)
```

(kiểu AI tạo CV, công cụ tính khoản vay, AI lập lịch du lịch...). Sau
khi phân tích, mô hình này **không phù hợp** với GSMS — lý do chi tiết
ở mục 2. Định hướng đã chuyển sang **Freemium B2B(2G) SaaS theo giáo
xứ/giáo phận**, tận dụng quan hệ thể chế (Giáo hội) thay vì viral
consumer.

## 2. Vì sao mô hình "Free Utility → Traffic → Monetization" không khớp

| Giả định của mô hình gốc | Thực tế thị trường GSMS |
|---|---|
| Hàng triệu người dùng cá nhân tự quyết định dùng thử | Người quyết định là Cha xứ/Trưởng xứ đoàn/Ban Giáo lý giáo phận — cấu trúc phân cấp, quyết định chậm, dựa quan hệ |
| Free tool tách biệt với sản phẩm kiếm tiền | "Free hook" duy nhất (điểm danh, sổ điểm) chính là toàn bộ giá trị lõi — không tách funnel được |
| Phân phối qua SEO/TikTok/referral cá nhân | Phân phối thực tế qua quan hệ giáo quyền, hội nghị giáo lý viên — một mối quan hệ mất đi có thể mất cả giáo phận |
| Kiếm tiền qua ads/affiliate từ nhu cầu phái sinh | Dữ liệu xử lý là **trẻ em + tôn giáo** — 2 loại dữ liệu nhạy cảm nhất theo Nghị định 13/2023/NĐ-CP; ads/affiliate trên dữ liệu này là rủi ro pháp lý và uy tín nghiêm trọng, **loại bỏ hoàn toàn** |
| Người dùng sẵn sàng trả tiền cho premium | Giáo xứ vận hành bằng tiền dâng cúng, ngân sách hạn hẹp, tâm lý "đồ nhà thờ phải miễn phí" |
| Rào cản gia nhập tạo bằng traffic/network effect | Rào cản gia nhập thấp: Excel + Zalo đã "đủ tốt" và miễn phí; đối thủ có quan hệ giáo phận sẵn có thể bị "chỉ định chính thức" xuống toàn giáo phận, khóa thị trường bằng quyết định hành chính chứ không phải cạnh tranh sản phẩm |

### Rủi ro khác cần lưu ý

- **Vận hành tập trung**: kiến trúc multi-tenant 1 instance nghĩa là
  một sự cố (mất dữ liệu điểm danh, downtime mùa khai giảng/tổng kết)
  ảnh hưởng tất cả khách hàng cùng lúc; cộng đồng Công giáo VN liên
  thông chặt nên tin xấu lan nhanh hơn thị trường consumer thông
  thường.
- **Rủi ro chính trị/tôn giáo**: dữ liệu hoạt động tôn giáo của trẻ em
  có thể thuộc phạm vi quan tâm của Ban Tôn giáo Chính phủ — cần cân
  nhắc nơi lưu trữ dữ liệu và tính minh bạch, không chỉ là bài toán kỹ
  thuật/kinh doanh thông thường.
- **Lệ thuộc quan hệ cá nhân**: toàn bộ go-to-market ban đầu dựa trên
  quan hệ cá nhân của người sáng lập với vài giáo xứ — nếu người sáng
  lập rút khỏi bức tranh, chưa chắc các giáo xứ này còn tiếp tục dùng/
  trả tiền. Đây là dấu hiệu "dự án thiện nguyện cá nhân" chứ chưa phải
  "doanh nghiệp" cho đến khi được kiểm chứng ở một khách hàng ngoài
  mạng lưới quen biết.
- **Linh mục luân chuyển định kỳ**: Cha xứ ủng hộ hôm nay có thể được
  điều chuyển giáo xứ khác bất kỳ lúc nào; nếu cam kết chỉ nằm ở cá
  nhân (không có con dấu/nghị quyết Hội đồng Giáo xứ), người kế nhiệm
  có thể dừng hợp tác ngay.

## 3. Chiến lược kinh doanh đề xuất

**Mô hình**: Freemium B2B(2G) SaaS theo giáo xứ/giáo phận — không phải
free-consumer-viral.

### Kênh phân phối
Quan hệ trực tiếp với Ban Giáo lý giáo phận, hội nghị/tập huấn giáo lý
viên hằng năm, giới thiệu nội bộ giữa các Cha xứ — **không** SEO/
TikTok/Facebook ads.

### Nguồn thu
- **Subscription bậc thang** theo quy mô giáo xứ (số học sinh) — thu
  phí (dù nhỏ mang tính tượng trưng) **ngay từ giai đoạn pilot**, tránh
  đặt kỳ vọng "mãi mãi miễn phí vì là đồ nhà thờ".
- **Dịch vụ cộng thêm**: SMS thông báo phụ huynh (pass-through chi phí
  + biên lợi nhuận nhỏ), in ấn học bạ/giấy chứng nhận (Rước lễ, Thêm
  sức), đào tạo/hỗ trợ triển khai mùa khai giảng.
- **Gói cấp giáo phận** (deploy + support nhiều giáo xứ cùng lúc) —
  mục tiêu trung hạn sau khi có case study từ pilot.
- **Không dùng**: quảng cáo, affiliate trên dữ liệu trẻ em (rủi ro
  pháp lý + uy tín, xem mục 2).

### Quản trị rủi ro thể chế
- Nâng biên bản hợp tác cá nhân (hiện ký giữa Trưởng xứ đoàn + Cha xứ)
  thành **nghị quyết Hội đồng Giáo xứ có con dấu**, gửi bản sao cho Ban
  Giáo lý giáo phận nếu có thể — tăng tính bền vững qua các đời Cha xứ,
  đồng thời là bước đệm tiếp cận cấp giáo phận sau này.
- Biên bản/thỏa thuận cần ghi rõ: thời hạn pilot, tiêu chí đánh giá
  thành công, mức phí dự kiến sau pilot, và **quyền sở hữu + hoàn trả
  dữ liệu** khi ngừng hợp tác.

### Pháp nhân & tuân thủ dữ liệu
- Khuyến nghị lập **hộ kinh doanh cá thể sớm, trong giai đoạn pilot**
  (không đợi "pilot thành công") — nhẹ, nhanh, chi phí thấp, đủ để xuất
  hóa đơn hợp lệ cho giáo xứ và tách trách nhiệm pháp lý cá nhân khỏi
  rủi ro dữ liệu trẻ em. Nâng cấp lên công ty khi thật sự cần mở rộng
  cấp giáo phận.
- Chuẩn bị **văn bản xin đồng ý của phụ huynh** về việc xử lý dữ liệu
  con em (yêu cầu tối thiểu theo Nghị định 13/2023/NĐ-CP khi xử lý dữ
  liệu trẻ em) — làm từ pilot đầu tiên, không đợi mở rộng.

## 4. Kế hoạch tổng quan (roadmap)

### Giai đoạn Pilot — 1 giáo xứ (đã có quan hệ), 1 học kỳ
Tiêu chí đánh giá (không chỉ đo kỹ thuật):
- **Kỹ thuật** (điều kiện cần, không đủ): không downtime/lỗi nghiêm
  trọng.
- **Adoption thật**: ví dụ ≥80% buổi học được điểm danh qua hệ thống,
  bởi **toàn bộ** giáo lý viên được giao lớp trong giáo xứ đó — không
  chỉ 1 người quen thân dùng còn lại bỏ ngang.
- **Tín hiệu thương mại**: cam kết bằng văn bản từ Cha xứ/Hội đồng
  Giáo xứ về mức phí sẵn sàng trả để tiếp tục năm sau — không suy đoán
  từ cảm tính "có vẻ hài lòng".
- **Checkpoint hàng tháng** trong suốt học kỳ, không đợi đến cuối kỳ
  mới phát hiện vấn đề (vòng phản hồi 1 học kỳ là quá chậm để chỉnh
  sửa kịp).

### Giai đoạn mở rộng — kiểm chứng khả năng nhân rộng
- Bắt buộc thử nghiệm ở **ít nhất 1 giáo xứ ngoài mạng lưới quen biết**
  trước khi kết luận mô hình bán hàng có thể lặp lại — nếu bỏ qua bước
  này, "pilot thành công" chỉ chứng minh bạn bè sẵn sàng giúp đỡ, không
  chứng minh đây là một doanh nghiệp có thể nhân rộng.

### Giai đoạn giáo phận — mục tiêu trung hạn
- Dùng case study từ (các) pilot thành công để tiếp cận Ban Giáo lý
  giáo phận, hướng tới gói triển khai nhiều giáo xứ cùng lúc.

### Song song trong suốt quá trình
- Lập hộ kinh doanh cá thể.
- Chuẩn hóa văn bản đồng ý xử lý dữ liệu + thỏa thuận hợp tác/hợp đồng
  dịch vụ.
- Khảo sát chi tiêu hiện tại của giáo xứ cho SMS/in ấn/sổ sách để neo
  mức giá subscription hợp lý.

## 5. Khó khăn / câu hỏi mở chưa giải quyết

- Biên bản hiện tại (Trưởng xứ đoàn + Cha xứ) chưa rõ có con dấu/thông
  qua Hội đồng Giáo xứ hay chỉ là cam kết cá nhân — cần xác minh và
  nâng cấp nếu cần.
- Chưa có giáo xứ thứ hai ngoài mạng lưới quen biết để kiểm chứng khả
  năng nhân rộng của mô hình bán hàng.
- Chưa xác định mức giá subscription cụ thể — cần khảo sát chi tiêu
  thực tế của giáo xứ trước khi neo giá.
- Chưa lập pháp nhân — hiện dự định chờ đến khi pilot thành công, tiềm
  ẩn rủi ro không xuất hóa đơn hợp lệ được (khó giải ngân từ quỹ giáo
  xứ) và trách nhiệm pháp lý cá nhân với dữ liệu trẻ em trong lúc
  pilot.
- Tiêu chí "pilot thành công" ban đầu chỉ đo kỹ thuật (không downtime/
  lỗi) — đã bổ sung thêm tiêu chí adoption + tín hiệu thương mại ở mục
  4, cần thống nhất lại với các bên liên quan trước khi bắt đầu đo.
- Chưa có phương án dự phòng/backup vận hành khi mở rộng nhiều giáo xứ
  trên cùng 1 instance multi-tenant (rủi ro sự cố ảnh hưởng đồng loạt).
- Chưa có cơ chế xử lý khi Cha xứ luân chuyển trong hoặc ngay sau
  pilot.

## 6. Ghi chú

Tài liệu tổng hợp từ buổi thảo luận chiến lược kinh doanh ngày
2026-08-13. Đây là tài liệu sống — cập nhật khi có quyết định mới,
tương tự cách quản lý file `docs/giai-doan-*.md` (bắt đầu bằng dòng
trạng thái, cập nhật khi có tiến triển).
