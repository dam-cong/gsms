/* Service Worker riêng của GSMS Portal (Giai đoạn 4', Bước 5) — không
 * dùng service_worker.js của mail (bản đó import idbKeyval/IndexedDB cho
 * riêng messenger). Chỉ xử lý 2 sự kiện: hiển thị notification khi nhận
 * web push (payload chuẩn của mail: {title, options:{body,icon,data}} —
 * xem mail_thread._notify_by_web_push_prepare_payload) và mở chi tiết
 * thông báo khi user bấm vào. */
self.addEventListener('push', (event) => {
    const data = event.data ? event.data.json() : {};
    event.waitUntil(self.registration.showNotification(data.title || '', data.options || {}));
});

self.addEventListener('notificationclick', (event) => {
    event.notification.close();
    const notifData = (event.notification.data && event.notification.data.data) || {};
    if (notifData.model === 'gsms.notification' && notifData.res_id) {
        event.waitUntil(self.clients.openWindow('/gsms/notifications/' + notifData.res_id));
    } else if (notifData.model === 'discuss.channel' && notifData.res_id) {
        // Giai đoạn 8' — tin nhắn chat: message_post(message_type='comment')
        // trên discuss.channel tự gửi qua đúng payload chuẩn này (model/
        // res_id của mail.message), không cần route VAPID/device mới —
        // dùng chung mail.push.device đã đăng ký từ Giai đoạn 4'.
        event.waitUntil(self.clients.openWindow('/gsms/messages/' + notifData.res_id));
    }
});
