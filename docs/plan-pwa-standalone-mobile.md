> **Trạng thái:** Dự thảo

# Ẩn thanh điều hướng trình duyệt trên điện thoại (PWA standalone) cho Portal GSMS

## Context

80% Giáo lý viên/Thiếu nhi dùng Portal (`/gsms/*`) qua điện thoại, chỉ
~20% dùng laptop (CLAUDE.md mục 5 — Portal mobile-first). Khi mở qua tab
trình duyệt thường (Safari/Chrome), hệ điều hành luôn hiện thanh điều
hướng gốc của trình duyệt (mũi tên trái/phải, `+`, số tab, `...`) ở dưới
màn hình — đây là UI của trình duyệt, app không vẽ ra nên không thể tự ẩn
khi mở qua tab thông thường.

Cách khắc phục giống dự án `pos-manager` đã làm (tham khảo plan người
dùng cung cấp): biến `/gsms` thành PWA chạy chế độ `display: standalone`.
Khi Giáo lý viên "Thêm vào màn hình chính" (iOS Safari) / "Cài đặt ứng
dụng" (Android Chrome) và mở app từ icon đó, trình duyệt ẩn toàn bộ thanh
địa chỉ + thanh điều hướng, chỉ còn UI của app — giống hệt cơ chế Manifest
Web App chuẩn, không có gì đặc thù riêng cho pos-manager.

**Khác biệt quan trọng so với pos-manager** (đã kiểm tra lại trong repo
này, không giả định giống 100%): pos-manager là SPA Vite/React tự build
(`frontend/index.html`, `frontend/public/manifest.webmanifest`, tự viết
`nginx.conf`). GSMS Portal là **website controller + QWeb template của
Odoo** (`gsms_portal/controllers/gsms_website.py`,
`gsms_portal/views/gsms_website_templates.xml`, layout chung
`gsms_portal.layout` — xem mục 1.1
`docs/giai-doan-2-auth-portal-diem-danh.md`), không có `index.html`/
`nginx.conf` riêng. Vì vậy cách gắn manifest/meta tag và serve file tĩnh
phải theo đúng cơ chế Odoo (route `http.Controller` + QWeb `<head>`), tái
dùng pattern đã có sẵn trong chính module này (`notification_service_worker()`
ở `gsms_portal/controllers/gsms_website.py:804` — serve file tĩnh kèm
header thủ công) thay vì bê nguyên cách làm của pos-manager.

**Phạm vi có chủ đích thu hẹp** (giống quyết định của pos-manager — không
thêm Service Worker/cơ chế cache phức tạp):
- Chỉ gắn manifest cho khu vực **đã đăng nhập** `/gsms/*` (layout dùng
  chung `gsms_portal.layout`) — đây là nơi Giáo lý viên thực sự dùng hằng
  ngày và sẽ "Thêm vào màn hình chính" từ đó (`/gsms` là màn Dashboard,
  hợp lý làm `start_url`).
- **Không** đụng tới `/web/login` (đã có layout riêng theo
  `docs/giai-doan-6-ve-chung-toi-ban-quyen.md` mục 7) — nếu session hết
  hạn, mở icon vẫn có thể rơi về `/web/login` hiện trong khung standalone
  (browser chrome vẫn ẩn, chỉ là nội dung là màn login) — chấp nhận, ghi
  chú rõ đây là hành vi bình thường của PWA khi session hết hạn, không
  phải bug.
- **Không thêm Service Worker mới cho mục đích PWA/offline** — module đã
  có sẵn 1 service worker (`gsms_portal/static/src/service_worker.js`,
  Giai đoạn 4') nhưng chỉ phục vụ Web Push, scope riêng
  `/gsms/notifications/`, không đụng tới. iOS Safari "Thêm vào màn hình
  chính" ẩn browser chrome chỉ cần manifest + meta tag, **không** bắt
  buộc Service Worker; Android Chrome cũng cho "Thêm vào màn hình chính"
  ở chế độ standalone tương tự dù chưa đạt tiêu chí "cài đặt" đầy đủ
  (banner cài đặt tự động) — chấp nhận đánh đổi này, đúng tinh thần "viết
  code ít nhất" (mục 3.2 CLAUDE.md) và đúng quyết định pos-manager đã
  chốt trước đó.
- **Không** cần build step như Vite (`npm run build`) — đây là module
  Odoo thuần XML/Python, thay đổi có hiệu lực ngay qua `-u gsms_portal`.

## Phạm vi thay đổi

| File | Thay đổi |
|---|---|
| `gsms_portal/static/src/img/icon-192.png`, `icon-512.png`, `apple-touch-icon.png` (mới) | Icon PWA, resize từ `gsms_portal/static/description/icon.png` (đã có sẵn, 512×512, dùng tạm — **chưa có logo thật của GSMS**, thay khi có logo chính thức, đúng tinh thần đã áp dụng cho pos-manager). Resize qua Pillow (đã có sẵn trong image Odoo — `docker exec odoo19-odoo python3 -c "import PIL"` xác nhận `10.2.0`), không cần cài thêm tool. |
| `gsms_portal/controllers/gsms_website.py` | 1 route mới `GET /gsms/manifest.webmanifest` (`auth='public'`, vì trình duyệt có thể fetch manifest trước khi biết session còn hạn hay không — cùng tinh thần `notification_service_worker()` đã `auth='public'`), trả JSON tĩnh kèm `Content-Type: application/manifest+json` (không dùng static file serving mặc định của Odoo vì đuôi `.webmanifest` có thể không được `mimetypes` nhận diện đúng, gây browser từ chối manifest). |
| `gsms_portal/views/gsms_website_templates.xml` | Sửa template `gsms_portal.layout` — thêm `<t t-set="head">` (đặt trước `<t t-set="title">` hiện có, cùng cơ chế `t-set` đã dùng cho `no_header`/`no_footer`/`title` trong chính template này) chứa: `<link rel="manifest" href="/gsms/manifest.webmanifest"/>`, `<meta name="theme-color">`, `<meta name="apple-mobile-web-app-capable" content="yes">`, `<meta name="apple-mobile-web-app-title" content="GSMS">`, `<link rel="apple-touch-icon" href="...">`. |
| `gsms_portal/tests/test_gsms_website.py` | Test mới: `GET /gsms/manifest.webmanifest` trả 200, `Content-Type` đúng, JSON có `display: standalone`; `GET /gsms` (đã đăng nhập) chứa `rel="manifest"`. |

Không đổi `service_worker.js`, không đổi `/web/login`, không đổi
`BottomNav`/bottom tab bar hay bất kỳ UI nào khác.

## Nội dung `manifest.webmanifest` (đề xuất)

```json
{
  "name": "Galilee GSMS",
  "short_name": "GSMS",
  "start_url": "/gsms",
  "scope": "/gsms",
  "display": "standalone",
  "background_color": "#f4f6f9",
  "theme_color": "#1565c0",
  "icons": [
    {"src": "/gsms_portal/static/src/img/icon-192.png", "sizes": "192x192", "type": "image/png"},
    {"src": "/gsms_portal/static/src/img/icon-512.png", "sizes": "512x512", "type": "image/png"}
  ]
}
```

`background_color`/`theme_color` tái dùng đúng token đã có trong
`gsms_theme.scss` (`--gsms-bg: #f4f6f9`, `--gsms-primary-dark: #1565c0`)
— không bịa màu mới, nhất quán với design system hiện tại.

## Các bước

1. Resize icon từ `static/description/icon.png` → 3 file PNG (192, 512 —
   copy thẳng vì đã đúng size, 180 cho apple-touch-icon) qua Pillow trong
   container Odoo.
2. Thêm route `manifest.webmanifest` vào `gsms_website.py`.
3. Sửa `gsms_portal.layout` thêm `<t t-set="head">`.
4. Thêm test HttpCase.
5. `-u gsms_portal` qua Docker dev (skill `run`), verify.

## Kiểm thử

- `HttpCase`: `GET /gsms/manifest.webmanifest` → 200, `Content-Type:
  application/manifest+json`, JSON parse được, `display == "standalone"`.
- `GET /gsms` (đã đăng nhập) → HTML chứa `rel="manifest"` trỏ đúng URL.
- Test suite `gsms_portal` đầy đủ: `0 failed`.
- **Kiểm tra thủ công trên điện thoại thật** (bắt buộc — mục 3.3
  `docs/giai-doan-6-ve-chung-toi-ban-quyen.md` đã có tiền lệ yêu cầu test
  thiết bị thật cho Portal):
  1. iOS Safari: đăng nhập `/gsms` → "Thêm vào Màn hình chính" → mở từ
     icon → xác nhận **không còn** thanh địa chỉ/thanh điều hướng Safari.
  2. Android Chrome: đăng nhập `/gsms` → menu → "Thêm vào màn hình chính"
     → mở từ icon → xác nhận tương tự.
  3. Test trường hợp session hết hạn khi đang ở chế độ standalone: mở
     icon → rơi về `/web/login` vẫn ở chế độ standalone (không phải bug,
     ghi chú lại hành vi này để không bị hiểu nhầm là lỗi).
- Không regression trên toàn bộ test suite `gsms_portal`/`gsms_core`
  hiện có.
- Sau khi verify xong trên thiết bị thật, cập nhật trạng thái đầu file
  thành "Đã triển khai" (mục 6 CLAUDE.md).

## Câu hỏi mở — đã xác nhận với người dùng (2026-08-28)

1. **Icon tạm**: đồng ý dùng `static/description/icon.png` hiện có làm
   icon màn hình chính tạm thời, thay sau khi có logo chính thức.
2. **`start_url`**: chốt `/gsms` (Dashboard).
3. **Phạm vi**: tính luôn cho **Student/Parent** dù UI Portal riêng của
   2 vai trò này chưa xây (mới có Teacher ở G2) — `scope: "/gsms"` là
   tiền tố URL chung, không cần tách riêng theo vai trò; `name`/`icons`
   trong manifest giữ trung tính "Galilee GSMS" (không riêng cho
   Teacher) để dùng chung khi Student/Parent có UI sau này.
