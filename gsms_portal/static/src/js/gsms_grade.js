import { Interaction } from '@web/public/interaction';
import { registry } from '@web/core/registry';
import { rpc } from '@web/core/network/rpc';
import { _t } from '@web/core/l10n/translation';

export class GsmsGrade extends Interaction {
    static selector = '.o_gsms_grades';
    dynamicContent = {
        '.o_gsms_grade_input': { 't-on-change': this.onChangeScore },
    };

    /**
     * Lưu ngay khi rời ô điểm (change) qua JSON-RPC, không reload trang -
     * cùng tinh thần tap-to-save với màn điểm danh.
     *
     * @param {Event} ev
     */
    async onChangeScore(ev) {
        const input = ev.currentTarget;
        const key = `${input.dataset.studentId}_${input.dataset.subjectId}`;
        const classId = this.el.dataset.classId;
        const termId = this.el.dataset.termId;
        const statusEl = this.el.querySelector('[data-role="save-status"]');

        if (statusEl) {
            statusEl.textContent = _t('Saving...');
            statusEl.className = 'o_gsms_save_status';
        }
        try {
            await this.waitFor(rpc(`/gsms/classes/${classId}/grades/save`, {
                term_id: parseInt(termId, 10),
                scores: { [key]: input.value },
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

export class GsmsGradeSelector extends Interaction {
    static selector = '.o_gsms_grades';
    dynamicContent = {
        '[data-role="subject-apply"]': { 't-on-click': this.onApply },
    };

    onApply(ev) {
        ev.preventDefault();
        const modal = this.el.querySelector('#gsms_subject_modal');
        if (!modal) return;
        const checked = [...modal.querySelectorAll('input[type="checkbox"]:checked')];
        const comma = checked.map(cb => cb.value).join(',');
        const hidden = modal.querySelector('#subject_ids_comma');
        if (hidden) {
            hidden.value = comma;
        }
        const form = modal.querySelector('form');
        if (form) {
            form.submit();
        }
    }
}

registry.category('public.interactions').add('gsms_portal.gsms_grade', GsmsGrade);
registry.category('public.interactions').add('gsms_portal.gsms_grade_selector', GsmsGradeSelector);
