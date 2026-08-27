import { Interaction } from '@web/public/interaction';
import { registry } from '@web/core/registry';
import { rpc } from '@web/core/network/rpc';

export class GsmsAttendance extends Interaction {
    static selector = '.o_gsms_attendance';
    dynamicContent = {
        '.o_gsms_state_btn': { 't-on-click': this.onClickState },
    };

    /**
     * Tap-to-save: bấm 1 nút state -> lưu ngay qua JSON-RPC, không reload
     * trang (docs/giai-doan-2-auth-portal-diem-danh.md mục 4.1).
     *
     * @param {Event} ev
     */
    async onClickState(ev) {
        const button = ev.currentTarget;
        const row = button.closest('.o_gsms_attendance_row');
        const state = button.dataset.state;
        const attendanceId = row.dataset.attendanceId;
        const instanceId = this.el.dataset.instanceId;
        const statusEl = this.el.querySelector('[data-role="save-status"]');

        row.querySelectorAll('.o_gsms_state_btn').forEach((btn) => btn.classList.remove('active'));
        button.classList.add('active');
        this.updatePresentCount();
        statusEl.textContent = 'Saving...';
        statusEl.className = 'o_gsms_save_status';

        try {
            await this.waitFor(rpc(`/gsms/attendance/${instanceId}/save`, {
                states: { [attendanceId]: state },
            }));
            statusEl.textContent = 'Saved';
            statusEl.classList.add('o_gsms_save_status--ok');
        } catch (error) {
            statusEl.textContent = 'Save failed';
            statusEl.classList.add('o_gsms_save_status--error');
        }
    }

    /**
     * Đếm lại số học sinh đang ở trạng thái "Present" và cập nhật vào
     * đầu chuỗi hiển thị (dạng "20/30 ...") — chỉ thay số đầu, giữ
     * nguyên phần chữ đã dịch theo ngôn ngữ user (không hardcode text).
     */
    updatePresentCount() {
        const countEl = this.el.querySelector('[data-role="present-count"]');
        if (!countEl) {
            return;
        }
        const presentCount = this.el.querySelectorAll('.o_gsms_state_btn--present.active').length;
        countEl.textContent = countEl.textContent.replace(/^\d+/, presentCount);
    }
}

registry.category('public.interactions').add('gsms_portal.gsms_attendance', GsmsAttendance);
