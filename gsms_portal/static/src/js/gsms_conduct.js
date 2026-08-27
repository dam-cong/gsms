import { Interaction } from '@web/public/interaction';
import { registry } from '@web/core/registry';
import { rpc } from '@web/core/network/rpc';
import { _t } from '@web/core/l10n/translation';

export class GsmsConduct extends Interaction {
    static selector = '.o_gsms_conduct';
    dynamicContent = {
        '.o_gsms_state_btn': { 't-on-click': this.onClickState },
    };

    /**
     * Tap-to-save hạnh kiểm — cùng pattern với màn điểm danh
     * (GsmsAttendance), khác domain (student thay vì attendance record).
     *
     * @param {Event} ev
     */
    async onClickState(ev) {
        const button = ev.currentTarget;
        const row = button.closest('.o_gsms_attendance_row');
        const state = button.dataset.state;
        const studentId = row.dataset.studentId;
        const classId = this.el.dataset.classId;
        const termId = this.el.dataset.termId;
        const statusEl = this.el.querySelector('[data-role="save-status"]');

        row.querySelectorAll('.o_gsms_state_btn').forEach((btn) => btn.classList.remove('active'));
        button.classList.add('active');
        if (statusEl) {
            statusEl.textContent = _t('Saving...');
            statusEl.className = 'o_gsms_save_status';
        }

        try {
            await this.waitFor(rpc(`/gsms/classes/${classId}/conduct/save`, {
                term_id: parseInt(termId, 10),
                states: { [studentId]: state },
            }));
            if (statusEl) {
                statusEl.textContent = _t('Saved');
                statusEl.classList.add('o_gsms_save_status--ok');
            }
        } catch (error) {
            if (statusEl) {
                statusEl.textContent = _t('Save failed');
                statusEl.classList.add('o_gsms_save_status--error');
            }
        }
    }
}

registry.category('public.interactions').add('gsms_portal.gsms_conduct', GsmsConduct);
