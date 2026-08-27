import { Interaction } from '@web/public/interaction';
import { registry } from '@web/core/registry';
import { rpc } from '@web/core/network/rpc';

export class GsmsReportCard extends Interaction {
    static selector = '.o_gsms_report_cards';
    dynamicContent = {
        '.o_gsms_submit_btn': { 't-on-click': this.onClickSubmit },
    };

    /**
     * Nộp học bạ (draft/rejected -> submitted) qua JSON-RPC, cập nhật badge
     * trạng thái tại chỗ thay vì reload cả trang.
     *
     * @param {Event} ev
     */
    async onClickSubmit(ev) {
        const button = ev.currentTarget;
        const row = button.closest('.o_gsms_list_item');
        const cardId = button.dataset.cardId;
        button.disabled = true;

        try {
            const result = await this.waitFor(rpc(`/gsms/report-cards/${cardId}/submit`, {}));
            if (result.ok) {
                const badge = row.querySelector('[data-role="state-badge"]');
                if (badge) {
                    badge.textContent = result.state_label || result.state;
                    badge.className = `o_gsms_badge o_gsms_badge--${result.state}`;
                }
                button.remove();
            } else {
                button.disabled = false;
            }
        } catch (error) {
            button.disabled = false;
        }
    }
}

registry.category('public.interactions').add('gsms_portal.gsms_report_card', GsmsReportCard);
