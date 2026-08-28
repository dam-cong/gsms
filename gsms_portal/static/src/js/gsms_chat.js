import { Interaction } from '@web/public/interaction';
import { registry } from '@web/core/registry';
import { rpc } from '@web/core/network/rpc';

export class GsmsChatBadge extends Interaction {
    static selector = '.o_gsms_bottom_tabbar';

    setup() {
        this.badgeEl = this.el.querySelector('[data-role="messages-badge"]');
        const busService = this.services['bus_service'];
        this.busUnsubscribe = busService.subscribe('gsms.chat/new_message', (payload) => {
            // Nếu đang mở đúng thread đó, GsmsChatThread tự xử lý hiển
            // thị tin mới — không cộng thêm vào badge (đang xem rồi).
            const threadEl = document.querySelector('.o_gsms_chat_thread');
            const openChannelId = threadEl ? parseInt(threadEl.dataset.channelId, 10) : null;
            if (openChannelId === payload.channel_id || !this.badgeEl) {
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

export class GsmsChatThread extends Interaction {
    static selector = '.o_gsms_chat_thread';
    dynamicContent = {
        '[data-role="chat-form"]': { 't-on-submit': this.onSubmit },
    };

    setup() {
        this.channelId = parseInt(this.el.dataset.channelId, 10);
        this.messagesEl = this.el.querySelector('[data-role="chat-messages"]');
        this.scrollToBottom();
        const busService = this.services['bus_service'];
        this.busUnsubscribe = busService.subscribe('gsms.chat/new_message', (payload) => {
            if (payload.channel_id !== this.channelId) {
                return;
            }
            this.appendMessage(payload.body, false);
        });
    }

    scrollToBottom() {
        if (this.messagesEl) {
            this.messagesEl.scrollTop = this.messagesEl.scrollHeight;
        }
    }

    appendMessage(bodyHtml, isOwn) {
        if (!this.messagesEl) {
            return;
        }
        const bubble = document.createElement('div');
        bubble.className = 'o_gsms_chat_bubble' + (isOwn ? ' o_gsms_chat_bubble--own' : '');
        const body = document.createElement('div');
        body.className = 'o_gsms_chat_bubble_body';
        body.innerHTML = bodyHtml;
        bubble.appendChild(body);
        this.messagesEl.appendChild(bubble);
        this.scrollToBottom();
    }

    async onSubmit(ev) {
        ev.preventDefault();
        const textarea = this.el.querySelector('[name="body"]');
        const body = textarea.value.trim();
        if (!body) {
            return;
        }
        textarea.value = '';
        const result = await this.waitFor(rpc(`/gsms/messages/${this.channelId}/send`, { body }));
        if (result && result.ok) {
            this.appendMessage(result.body, true);
        }
    }

    destroy() {
        if (this.busUnsubscribe) {
            this.busUnsubscribe();
        }
        super.destroy();
    }
}

registry.category('public.interactions').add('gsms_portal.gsms_chat_badge', GsmsChatBadge);
registry.category('public.interactions').add('gsms_portal.gsms_chat_thread', GsmsChatThread);
