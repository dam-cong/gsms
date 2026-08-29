import { Interaction } from '@web/public/interaction';
import { registry } from '@web/core/registry';
import { rpc } from '@web/core/network/rpc';
import { _t } from '@web/core/l10n/translation';

function urlBase64ToUint8Array(base64String) {
    const padding = '='.repeat((4 - (base64String.length % 4)) % 4);
    const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/');
    const rawData = window.atob(base64);
    const outputArray = new Uint8Array(rawData.length);
    for (let i = 0; i < rawData.length; ++i) {
        outputArray[i] = rawData.charCodeAt(i);
    }
    return outputArray;
}

export class GsmsNotificationCompose extends Interaction {
    static selector = '.o_gsms_notification_compose';
    dynamicContent = {
        '[name="scope"]': { 't-on-change': this.onScopeChange },
    };

    setup() {
        this.classGroup = this.el.querySelector('[data-role="class-group"]');
        this.partnerGroup = this.el.querySelector('[data-role="partner-group"]');
        this.applyScopeState();
    }

    applyScopeState() {
        const scope = this.el.querySelector('[name="scope"]:checked')?.value;
        const isCustom = scope === 'custom';
        if (this.classGroup) {
            this.classGroup.hidden = isCustom;
        }
        if (this.partnerGroup) {
            this.partnerGroup.hidden = !isCustom;
        }
    }

    onScopeChange() {
        this.applyScopeState();
    }
}

export class GsmsPushEnable extends Interaction {
    static selector = '.o_gsms_push_button';
    dynamicContent = {
        '_root': { 't-on-click': this.onClick },
    };

    async onClick() {
        const statusEl = this.el.closest('.o_gsms_push_enable')?.querySelector('[data-role="push-status"]');
        const setStatus = (text) => {
            if (statusEl) {
                statusEl.textContent = text;
            }
        };
        if (!('serviceWorker' in navigator)) {
            setStatus(_t('Not supported'));
            return;
        }
        try {
            const permission = await Notification.requestPermission();
            if (permission !== 'granted') {
                setStatus(_t('Permission denied'));
                return;
            }
            const vapidKey = await this.waitFor(rpc('/gsms/notifications/push/vapid'));
            const registration = await navigator.serviceWorker.register(
                '/gsms/notifications/service-worker.js',
                { scope: '/gsms/notifications/' }
            );
            let subscription = await registration.pushManager.getSubscription();
            if (!subscription) {
                subscription = await registration.pushManager.subscribe({
                    userVisibleOnly: true,
                    applicationServerKey: urlBase64ToUint8Array(vapidKey),
                });
            }
            await this.waitFor(rpc('/gsms/notifications/push/register', {
                ...subscription.toJSON(),
                previousEndpoint: subscription.endpoint,
                vapid_public_key: vapidKey,
            }));
            setStatus(_t('Notifications enabled'));
        } catch (error) {
            setStatus(_t('Enable failed'));
        }
    }
}

export class GsmsNotificationBadge extends Interaction {
    static selector = '.o_gsms_bottom_tabbar';

    setup() {
        this.badgeEl = this.el.querySelector('[data-role="notif-badge"]');
        const busService = this.services['bus_service'];
        // addChannel() bắt buộc để bus_service thật sự mở kết nối websocket
        // — subscribe() một mình chỉ đăng ký callback cục bộ, không tự kết
        // nối (cùng bug thật phát hiện ở Giai đoạn 8' mục 14, xem
        // gsms_chat.js) — kênh riêng của user được server tự thêm vào bất
        // kể tên kênh gửi lên (`_build_bus_channel_list()`,
        // addons/bus/models/ir_websocket.py).
        busService.addChannel('gsms_portal.notification');
        this.busUnsubscribe = busService.subscribe('gsms.notification/new', () => {
            if (!this.badgeEl) {
                return;
            }
            const current = parseInt(this.badgeEl.textContent, 10) || 0;
            this.badgeEl.textContent = String(current + 1);
        });
    }

    destroy() {
        if (this.busUnsubscribe) {
            this.busUnsubscribe();
        }
        super.destroy();
    }
}

registry.category('public.interactions').add('gsms_portal.gsms_notification_compose', GsmsNotificationCompose);
registry.category('public.interactions').add('gsms_portal.gsms_push_enable', GsmsPushEnable);
registry.category('public.interactions').add('gsms_portal.gsms_notification_badge', GsmsNotificationBadge);
