import { Interaction } from '@web/public/interaction';
import { registry } from '@web/core/registry';
import { rpc } from '@web/core/network/rpc';
import { Component, useRef, xml } from '@odoo/owl';
import { useEmojiPicker } from '@web/core/emoji_picker/emoji_picker';
import { _t } from '@web/core/l10n/translation';

// Bộ reaction nhanh cố định (mục 14 docs/giai-doan-8-nhan-tin.md) — không
// clone toàn bộ full emoji picker cho reaction (over-engineer so với MVP),
// giống tinh thần "quick reaction" mặc định của Discuss gốc.
const QUICK_REACTIONS = ['👍', '❤️', '😂', '😮', '😢', '🙏'];

// Component nhỏ bọc nút emoji trong composer — useEmojiPicker() bắt buộc
// gọi trong setup() của 1 Component (dùng useComponent() nội bộ), không
// gọi được thẳng trong Interaction — mount qua Interaction.mountComponent()
// (đã có sẵn ở base class, xem public_component_interaction.js).
class GsmsChatEmojiButton extends Component {
    static template = xml`
        <button type="button" class="o_gsms_chat_composer_menu_item" t-ref="emoji-toggle">
            <i class="fa fa-smile-o"/>
            <span t-esc="label"/>
        </button>
    `;
    static props = ['onSelect'];

    setup() {
        this.label = _t('Emoji');
        useEmojiPicker(useRef('emoji-toggle'), {
            onSelect: (emoji) => this.props.onSelect(emoji),
        });
    }
}

export class GsmsChatBadge extends Interaction {
    static selector = '.o_gsms_bottom_tabbar';

    setup() {
        this.badgeEl = this.el.querySelector('[data-role="messages-badge"]');
        const busService = this.services['bus_service'];
        // subscribe() chỉ đăng ký callback cục bộ — KHÔNG tự mở kết nối
        // websocket (bug thật phát hiện qua test tay 2026-08-29: tin nhắn
        // từ người khác không tới, phải tải lại trang). Phải gọi
        // addChannel() để bus_service thật sự bắt đầu kết nối/subscribe;
        // kênh riêng của user (res.partner) được server tự thêm vào bất kể
        // tên kênh gửi lên là gì (`_build_bus_channel_list()`,
        // addons/bus/models/ir_websocket.py) nên không cần đúng tên thật.
        busService.addChannel('gsms_portal.chat');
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
        '[name="body"]': { 't-on-keydown': this.onBodyKeydown },
        '[data-role="composer-menu-toggle"]': { 't-on-click': this.onComposerMenuToggleClick },
        '[data-role="attach-toggle"]': { 't-on-click': this.onAttachToggleClick },
        '[data-role="attach-input"]': { 't-on-change': this.onAttachInputChange },
        '[data-role="gif-toggle"]': { 't-on-click': this.onGifToggleClick },
        '[data-role="gif-search"]': { 't-on-input': this.onGifSearchInput },
        '[data-role="chat-messages"]': { 't-on-click': this.onMessagesClick },
        '[data-role="thread-menu-toggle"]': { 't-on-click': this.onThreadMenuToggleClick },
        '[data-role="thread-search-toggle"]': { 't-on-click': this.onThreadSearchToggleClick },
        '[data-role="thread-search-input"]': { 't-on-input': this.onThreadSearchInput },
        '[data-role="thread-search-close"]': { 't-on-click': this.onThreadSearchCloseClick },
        '[data-role="rename-toggle"]': { 't-on-click': this.onRenameToggleClick },
        '[data-role="rename-save"]': { 't-on-click': this.onRenameSaveClick },
    };

    setup() {
        this.channelId = parseInt(this.el.dataset.channelId, 10);
        this.messagesEl = this.el.querySelector('[data-role="chat-messages"]');
        this.pendingAttachmentsEl = this.el.querySelector('[data-role="pending-attachments"]');
        this.pendingAttachments = [];
        this.scrollToBottom();
        // Subscribe bus TRƯỚC khi mount OWL Component emoji — nếu mount
        // ném lỗi (vd. service phụ thuộc của EmojiPicker chưa sẵn sàng ở
        // môi trường frontend/portal, khác hẳn backend), phần realtime
        // chat vẫn phải hoạt động bình thường, không được phép bị chặn
        // theo (bug thật phát hiện qua test tay 2026-08-29: tin nhắn từ
        // Discuss backend không tới realtime, phải tải lại trang).
        const busService = this.services['bus_service'];
        // addChannel() bắt buộc để bus_service thật sự mở kết nối
        // websocket — subscribe() một mình không đủ (xem giải thích ở
        // GsmsChatBadge phía trên).
        busService.addChannel('gsms_portal.chat');
        this.busUnsubscribe = busService.subscribe('gsms.chat/new_message', (payload) => {
            if (payload.channel_id !== this.channelId) {
                return;
            }
            // Đính kèm/GIF của tin nhắn tới qua bus không kèm danh sách
            // attachment thật (chỉ có body/author) — người nhận cần tải
            // lại trang để thấy đính kèm dạng ảnh/file (giới hạn chấp
            // nhận, mục 14); riêng GIF vẫn hiện đúng vì đã nằm sẵn trong
            // body dạng <img>.
            this.appendMessage(payload.body, false, [], payload.message_id, payload.author_avatar_url);
        });
        const emojiSlot = this.el.querySelector('[data-role="emoji-slot"]');
        if (emojiSlot) {
            try {
                this.mountComponent(emojiSlot, GsmsChatEmojiButton, {
                    onSelect: (emoji) => {
                        this.insertAtCursor(emoji);
                        this.closeComposerMenu();
                    },
                });
            } catch (error) {
                console.error('GsmsChatThread: could not mount emoji picker button', error);
            }
        }
    }

    scrollToBottom() {
        if (this.messagesEl) {
            this.messagesEl.scrollTop = this.messagesEl.scrollHeight;
        }
    }

    insertAtCursor(text) {
        const textarea = this.el.querySelector('[name="body"]');
        const start = textarea.selectionStart ?? textarea.value.length;
        const end = textarea.selectionEnd ?? textarea.value.length;
        textarea.value = textarea.value.slice(0, start) + text + textarea.value.slice(end);
        const cursor = start + text.length;
        textarea.setSelectionRange(cursor, cursor);
        textarea.focus();
    }

    appendMessage(bodyHtml, isOwn, attachments = [], messageId = null, avatarUrl = null) {
        if (!this.messagesEl) {
            return;
        }
        const row = document.createElement('div');
        row.className = 'o_gsms_chat_bubble_row' + (isOwn ? ' o_gsms_chat_bubble_row--own' : '');
        if (!isOwn && avatarUrl) {
            const avatar = document.createElement('img');
            avatar.className = 'o_gsms_chat_avatar';
            avatar.src = avatarUrl;
            avatar.alt = '';
            row.appendChild(avatar);
        }
        const bubble = document.createElement('div');
        bubble.className = 'o_gsms_chat_bubble';
        if (messageId) {
            bubble.dataset.messageId = String(messageId);
        }
        const body = document.createElement('div');
        body.className = 'o_gsms_chat_bubble_body';
        body.innerHTML = bodyHtml;
        bubble.appendChild(body);
        if (attachments.length) {
            const wrap = document.createElement('div');
            wrap.className = 'o_gsms_chat_attachments';
            for (const att of attachments) {
                const link = document.createElement('a');
                link.href = att.url;
                link.target = '_blank';
                if (att.is_image) {
                    link.className = 'o_gsms_chat_attachment_image';
                    const img = document.createElement('img');
                    img.src = att.url;
                    img.alt = att.name;
                    link.appendChild(img);
                } else {
                    link.className = 'o_gsms_chat_attachment_file';
                    link.textContent = att.name;
                }
                wrap.appendChild(link);
            }
            bubble.appendChild(wrap);
        }
        const reactionsEl = document.createElement('div');
        reactionsEl.className = 'o_gsms_chat_reactions';
        reactionsEl.dataset.role = 'reactions';
        bubble.appendChild(reactionsEl);
        row.appendChild(bubble);
        const reactBtn = document.createElement('button');
        reactBtn.type = 'button';
        reactBtn.className = 'o_gsms_chat_react_btn';
        reactBtn.dataset.role = 'react-trigger';
        reactBtn.setAttribute('aria-label', 'React');
        reactBtn.innerHTML = '<i class="fa fa-smile-o"/>';
        row.appendChild(reactBtn);
        this.messagesEl.appendChild(row);
        this.scrollToBottom();
    }

    onBodyKeydown(ev) {
        if (ev.key === 'Enter' && !ev.shiftKey) {
            ev.preventDefault();
            this.el.querySelector('[data-role="chat-form"]').requestSubmit();
        }
    }

    async onSubmit(ev) {
        ev.preventDefault();
        const textarea = this.el.querySelector('[name="body"]');
        const body = textarea.value.trim();
        const attachmentIds = this.pendingAttachments.map((att) => att.id);
        if (!body && !attachmentIds.length) {
            return;
        }
        textarea.value = '';
        this.pendingAttachments = [];
        this.renderPendingAttachments();
        const result = await this.waitFor(
            rpc(`/gsms/messages/${this.channelId}/send`, { body, attachment_ids: attachmentIds }));
        if (result && result.ok) {
            this.appendMessage(result.body, true, result.attachments || [], result.id);
        }
    }

    // ---------- Nút "+" xổ menu Emoji/Đính kèm/GIF (mục 14) ----------

    onComposerMenuToggleClick() {
        this.el.querySelector('[data-role="composer-menu"]').classList.toggle('d-none');
    }

    closeComposerMenu() {
        this.el.querySelector('[data-role="composer-menu"]').classList.add('d-none');
    }

    // ---------- Menu tên chủ đề: tìm kiếm/tệp đính kèm/đổi tên (mục 14,
    // tham khảo Discuss backend theo yêu cầu người dùng 2026-08-29) ----------

    onThreadMenuToggleClick() {
        this.el.querySelector('[data-role="thread-menu"]').classList.toggle('d-none');
    }

    closeThreadMenu() {
        const menu = this.el.querySelector('[data-role="thread-menu"]');
        if (menu) {
            menu.classList.add('d-none');
        }
    }

    onThreadSearchToggleClick() {
        this.closeThreadMenu();
        const bar = this.el.querySelector('[data-role="thread-search-bar"]');
        bar.classList.remove('d-none');
        this.el.querySelector('[data-role="thread-search-input"]').focus();
    }

    onThreadSearchCloseClick() {
        this.el.querySelector('[data-role="thread-search-bar"]').classList.add('d-none');
        const input = this.el.querySelector('[data-role="thread-search-input"]');
        input.value = '';
        this.applyThreadSearch('');
    }

    onThreadSearchInput(ev) {
        this.applyThreadSearch(ev.target.value.trim().toLowerCase());
    }

    applyThreadSearch(term) {
        // Lọc ngay trên DOM đã render (toàn bộ tin nhắn của kênh đã tải
        // sẵn 1 lần, không phân trang) — không cần route/backend mới cho
        // tìm kiếm.
        const rows = this.messagesEl.querySelectorAll('.o_gsms_chat_bubble_row');
        let count = 0;
        for (const row of rows) {
            const body = row.querySelector('.o_gsms_chat_bubble_body');
            const text = (body ? body.textContent : '').toLowerCase();
            const matches = !term || text.includes(term);
            row.classList.toggle('o_gsms_chat_bubble_row--hidden', !matches);
            if (matches && term) {
                count += 1;
            }
        }
        const countEl = this.el.querySelector('[data-role="thread-search-count"]');
        if (countEl) {
            countEl.textContent = term ? String(count) : '';
        }
    }

    onRenameToggleClick() {
        this.closeThreadMenu();
        const panel = this.el.querySelector('[data-role="rename-panel"]');
        if (panel) {
            panel.classList.toggle('d-none');
            if (!panel.classList.contains('d-none')) {
                this.el.querySelector('[data-role="rename-input"]').focus();
            }
        }
    }

    async onRenameSaveClick() {
        const input = this.el.querySelector('[data-role="rename-input"]');
        const name = input.value.trim();
        if (!name) {
            return;
        }
        const result = await this.waitFor(rpc(`/gsms/messages/${this.channelId}/rename`, { name }));
        if (result && result.ok) {
            const titleEl = this.el.querySelector('.o_gsms_card_title');
            if (titleEl) {
                titleEl.textContent = result.name;
            }
            this.el.querySelector('[data-role="rename-panel"]').classList.add('d-none');
        }
    }

    // ---------- Đính kèm ảnh/file (mục 14) ----------

    onAttachToggleClick() {
        this.closeComposerMenu();
        this.el.querySelector('[data-role="attach-input"]').click();
    }

    async onAttachInputChange(ev) {
        const files = Array.from(ev.target.files || []);
        ev.target.value = '';
        for (const file of files) {
            await this.uploadAttachment(file);
        }
    }

    async uploadAttachment(file) {
        // Route gốc /mail/attachment/upload (mail/controllers/attachment.py)
        // — is_pending=true tạo ir.attachment tạm (res_model=
        // 'mail.compose.message'), message_post() ở route send sẽ tự lọc
        // + re-parent khi gửi (đúng cơ chế bảo mật có sẵn của Odoo core,
        // xem mục 14 docs/giai-doan-8-nhan-tin.md).
        const formData = new FormData();
        formData.append('ufile', file);
        formData.append('thread_id', String(this.channelId));
        formData.append('thread_model', 'discuss.channel');
        formData.append('is_pending', 'true');
        formData.append('csrf_token', this.el.querySelector('[name="csrf_token"]').value);
        const response = await this.waitFor(
            fetch('/mail/attachment/upload', { method: 'POST', body: formData }));
        const result = await response.json();
        if (result && result.data && result.data.attachment_id) {
            this.pendingAttachments.push({ id: result.data.attachment_id, name: file.name });
            this.renderPendingAttachments();
        }
    }

    renderPendingAttachments() {
        if (!this.pendingAttachmentsEl) {
            return;
        }
        this.pendingAttachmentsEl.replaceChildren();
        for (const att of this.pendingAttachments) {
            const chip = document.createElement('span');
            chip.className = 'o_gsms_chat_pending_chip';
            const label = document.createElement('span');
            label.textContent = att.name;
            chip.appendChild(label);
            const removeBtn = document.createElement('button');
            removeBtn.type = 'button';
            removeBtn.setAttribute('aria-label', 'Remove');
            removeBtn.textContent = '×';
            removeBtn.addEventListener('click', () => {
                this.pendingAttachments = this.pendingAttachments.filter((a) => a.id !== att.id);
                this.renderPendingAttachments();
            });
            chip.appendChild(removeBtn);
            this.pendingAttachmentsEl.appendChild(chip);
        }
    }

    // ---------- Reaction (mục 14) ----------

    async onMessagesClick(ev) {
        const chip = ev.target.closest('.o_gsms_chat_reaction_chip');
        if (chip) {
            const bubble = chip.closest('.o_gsms_chat_bubble');
            const isMine = chip.classList.contains('o_gsms_chat_reaction_chip--mine');
            await this.toggleReaction(bubble.dataset.messageId, chip.dataset.content, isMine ? 'remove' : 'add');
            return;
        }
        const quick = ev.target.closest('.o_gsms_chat_quick_reaction');
        if (quick) {
            const bar = quick.closest('.o_gsms_chat_quick_bar');
            const bubble = quick.closest('.o_gsms_chat_bubble_row').querySelector('.o_gsms_chat_bubble');
            await this.toggleReaction(bubble.dataset.messageId, quick.textContent, 'add');
            bar.remove();
            return;
        }
        const trigger = ev.target.closest('[data-role="react-trigger"]');
        if (trigger) {
            this.toggleQuickReactionBar(trigger.closest('.o_gsms_chat_bubble_row'));
            return;
        }
        const pinTrigger = ev.target.closest('[data-role="pin-trigger"]');
        if (pinTrigger) {
            const bubble = pinTrigger.closest('.o_gsms_chat_bubble_row').querySelector('.o_gsms_chat_bubble');
            await this.togglePin(bubble);
            return;
        }
        // Nút react chỉ hiện khi hover (CSS) — thiết bị cảm ứng không có
        // hover nên chạm vào bong bóng sẽ bật/tắt hiện nút thay thế (mục
        // 14, người dùng xác nhận 2026-08-29). Bỏ qua click trên link
        // đính kèm (để mở file bình thường).
        const bubble = ev.target.closest('.o_gsms_chat_bubble');
        if (bubble && !ev.target.closest('a')) {
            const row = bubble.closest('.o_gsms_chat_bubble_row');
            const wasActive = row.classList.contains('o_gsms_chat_bubble_row--active');
            this.el.querySelectorAll('.o_gsms_chat_bubble_row--active').forEach(
                (el) => el.classList.remove('o_gsms_chat_bubble_row--active'));
            if (!wasActive) {
                row.classList.add('o_gsms_chat_bubble_row--active');
            }
        }
    }

    toggleQuickReactionBar(row) {
        // Gắn vào .o_gsms_chat_bubble_row (không phải bubble) — nổi lên
        // TRÊN tin nhắn (position:absolute, xem gsms_theme.scss) theo
        // đúng kiểu "pill" của Zalo, không đẩy thêm chiều cao dòng tin
        // nhắn (người dùng yêu cầu 2026-08-29, tham khảo Zalo).
        const existing = row.querySelector('.o_gsms_chat_quick_bar');
        this.el.querySelectorAll('.o_gsms_chat_quick_bar').forEach((el) => el.remove());
        if (existing) {
            return;
        }
        const bar = document.createElement('div');
        bar.className = 'o_gsms_chat_quick_bar';
        for (const emoji of QUICK_REACTIONS) {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'o_gsms_chat_quick_reaction';
            btn.textContent = emoji;
            bar.appendChild(btn);
        }
        row.appendChild(bar);
    }

    async toggleReaction(messageId, content, action) {
        // Route gốc /mail/message/reaction (mail/controllers/
        // message_reaction.py, auth='public') — tự kiểm tra quyền +
        // sudo() nội bộ, không cần route/model riêng ở gsms_portal.
        await this.waitFor(rpc('/mail/message/reaction', {
            message_id: parseInt(messageId, 10), content, action,
        }));
        // Cập nhật lạc quan phía người bấm — người khác thấy khi tải lại
        // trang (giới hạn chấp nhận, mục 14: không tái dùng được bus event
        // gốc của reaction, giống lý do đã né payload Store() ở mục 1).
        this.updateReactionChip(messageId, content, action === 'add');
    }

    async togglePin(bubble) {
        // Tận dụng nguyên vẹn cơ chế ghim có sẵn của Odoo core
        // (discuss.channel.set_message_pin(), mail/models/discuss/
        // discuss_channel.py) qua route riêng /gsms/messages/<id>/pin —
        // không tự viết field/route ghi đè ORM (mục 14).
        const messageId = bubble.dataset.messageId;
        const pinned = bubble.dataset.pinned === '1';
        const result = await this.waitFor(rpc(`/gsms/messages/${this.channelId}/pin`, {
            message_id: parseInt(messageId, 10), pinned: !pinned,
        }));
        if (result && result.ok) {
            bubble.dataset.pinned = pinned ? '0' : '1';
            let badge = bubble.querySelector('.o_gsms_chat_pin_badge');
            if (pinned) {
                if (badge) {
                    badge.remove();
                }
            } else if (!badge) {
                badge = document.createElement('i');
                badge.className = 'fa fa-thumb-tack o_gsms_chat_pin_badge';
                badge.title = 'Pinned';
                bubble.insertBefore(badge, bubble.firstChild);
            }
        }
    }

    updateReactionChip(messageId, content, added) {
        const bubble = this.el.querySelector(`[data-message-id="${messageId}"]`);
        const reactionsEl = bubble && bubble.querySelector('[data-role="reactions"]');
        if (!reactionsEl) {
            return;
        }
        let chip = Array.from(reactionsEl.children).find((el) => el.dataset.content === content);
        if (added) {
            if (!chip) {
                chip = document.createElement('button');
                chip.type = 'button';
                chip.className = 'o_gsms_chat_reaction_chip';
                chip.dataset.content = content;
                chip.innerHTML = `<span>${content}</span> <span data-role="count">1</span>`;
                reactionsEl.appendChild(chip);
            } else {
                const countEl = chip.querySelector('[data-role="count"]');
                countEl.textContent = String(parseInt(countEl.textContent, 10) + 1);
            }
            chip.classList.add('o_gsms_chat_reaction_chip--mine');
        } else if (chip) {
            const countEl = chip.querySelector('[data-role="count"]');
            const newCount = parseInt(countEl.textContent, 10) - 1;
            if (newCount <= 0) {
                chip.remove();
            } else {
                countEl.textContent = String(newCount);
                chip.classList.remove('o_gsms_chat_reaction_chip--mine');
            }
        }
    }

    // ---------- GIF (Tenor, mục 14) ----------

    onGifToggleClick() {
        this.closeComposerMenu();
        const panel = this.el.querySelector('[data-role="gif-panel"]');
        panel.classList.toggle('d-none');
        if (!panel.classList.contains('d-none')) {
            this.el.querySelector('[data-role="gif-search"]').focus();
        }
    }

    onGifSearchInput(ev) {
        const term = ev.target.value.trim();
        clearTimeout(this._gifSearchTimeout);
        const grid = this.el.querySelector('[data-role="gif-grid"]');
        if (!term) {
            grid.replaceChildren();
            return;
        }
        this._gifSearchTimeout = setTimeout(() => this.searchGif(term), 400);
    }

    async searchGif(term) {
        // Route gốc /discuss/gif/search (mail/controllers/discuss/gif.py,
        // auth='user') — cần ir.config_parameter discuss.tenor_api_key đã
        // cấu hình, xem mục 14 docs/giai-doan-8-nhan-tin.md.
        const result = await this.waitFor(rpc('/discuss/gif/search', { search_term: term }));
        const grid = this.el.querySelector('[data-role="gif-grid"]');
        grid.replaceChildren();
        for (const gif of (result && result.results) || []) {
            const media = gif.media_formats && (gif.media_formats.tinygif || gif.media_formats.gif);
            if (!media) {
                continue;
            }
            const img = document.createElement('img');
            img.src = media.url;
            img.className = 'o_gsms_chat_gif_thumb';
            img.loading = 'lazy';
            img.addEventListener('click', () => this.sendGif(media.url));
            grid.appendChild(img);
        }
    }

    async sendGif(url) {
        const result = await this.waitFor(rpc(`/gsms/messages/${this.channelId}/send`, { gif_url: url }));
        if (result && result.ok) {
            this.appendMessage(result.body, true, [], result.id);
            this.el.querySelector('[data-role="gif-panel"]').classList.add('d-none');
        }
    }

    destroy() {
        if (this.busUnsubscribe) {
            this.busUnsubscribe();
        }
        super.destroy();
    }
}

// Lọc danh sách chọn người khi tạo nhóm mới (mục 16) — danh sách có thể
// dài (cả xứ đoàn), lọc ngay trên DOM đã render, không cần route mới.
export class GsmsNewGroupPicker extends Interaction {
    static selector = '[data-role="new-group-picker"]';
    dynamicContent = {
        '[data-role="new-group-search"]': { 't-on-input': this.onSearchInput },
    };

    onSearchInput(ev) {
        const term = ev.target.value.trim().toLowerCase();
        const items = this.el.querySelectorAll('[data-role="new-group-list"] .o_gsms_check_item');
        for (const item of items) {
            const matches = !term || (item.dataset.search || '').includes(term);
            item.classList.toggle('d-none', !matches);
        }
    }
}

// Danh sách "nhắn 1:1" (khung thanh liên hệ) có thể dài (mọi người cùng
// giáo xứ) — hiển thị ban đầu giới hạn (limit), có ô tìm kiếm lọc ngay
// trên DOM đã render + nút "xem thêm/thu gọn" mở rộng toàn bộ danh sách.
export class GsmsDirectPicker extends Interaction {
    static selector = '[data-role="direct-picker"]';
    limit = 5;
    dynamicContent = {
        '[data-role="direct-search"]': { 't-on-input': this.onSearchInput },
        '[data-role="direct-more"]': { 't-on-click': this.onToggleMore },
    };

    start() {
        this.items = [...this.el.querySelectorAll('[data-role="direct-list"] [data-search]')];
        this._moreBtn = this.el.querySelector('[data-role="direct-more"]');
        if (this.items.length <= this.limit) {
            this._moreBtn.classList.add('d-none');
        }
        this._render();
        return super.start();
    }

    _term() {
        const input = this.el.querySelector('[data-role="direct-search"]');
        return input ? input.value.trim().toLowerCase() : '';
    }

    onToggleMore(ev) {
        ev.preventDefault();
        this._expanded = !this._expanded;
        this._render();
    }

    onSearchInput() {
        this._render();
    }

    _render() {
        const term = this._term();
        const expanded = !!this._expanded;
        this.el.querySelector('[data-role="direct-more-label"]').classList.toggle('d-none', expanded);
        this.el.querySelector('[data-role="direct-less-label"]').classList.toggle('d-none', !expanded);
        this.items.forEach((item, i) => {
            const matches = !term || (item.dataset.search || '').includes(term);
            const inRange = i < this.limit || expanded;
            item.classList.toggle('d-none', !(matches && inRange));
        });
    }
}

registry.category('public.interactions').add('gsms_portal.gsms_chat_badge', GsmsChatBadge);
registry.category('public.interactions').add('gsms_portal.gsms_chat_thread', GsmsChatThread);
registry.category('public.interactions').add('gsms_portal.gsms_new_group_picker', GsmsNewGroupPicker);
registry.category('public.interactions').add('gsms_portal.gsms_direct_picker', GsmsDirectPicker);
