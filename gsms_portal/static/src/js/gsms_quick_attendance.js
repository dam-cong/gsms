import { Interaction } from '@web/public/interaction';
import { registry } from '@web/core/registry';

/**
 * Popup "Quick actions" (modal #gsms_qa_modal trong gsms_portal.layout):
 * 2 chế độ — Attendance (tạo bản chấm công) và Grades (đi tới trang
 * nhập điểm).  Tab switching do JS xử lý, không cần page reload.
 */
export class GsmsQuickAttendanceModal extends Interaction {
    static selector = '.o_gsms_qa_modal';

    setup() {
        super.setup();
        const modal = this.el;
        modal.addEventListener('show.bs.modal', this.onShow.bind(this));
        modal.addEventListener('hidden.bs.modal', this.onHidden.bind(this));
        // Tab switching
        for (const tab of this.el.querySelectorAll('.o_gsms_qa_tab')) {
            tab.addEventListener('click', this._onTabClick.bind(this));
        }
        // Grades form submit → redirect
        const gradesForm = this.el.querySelector('[data-panel="grades"] form');
        if (gradesForm) {
            gradesForm.addEventListener('submit', this._onGradesSubmit.bind(this));
        }
    }

    onShow(ev) {
        // Reset to attendance tab
        this._switchTab('attendance');

        const select = this.el.querySelector('.o_gsms_qa_panel--active select[name="class_id"]');
        if (!select) {
            return;
        }
        const trigger = ev.relatedTarget;
        const classId = trigger && trigger.dataset.defaultClassId;
        if (classId) {
            select.value = classId;
        } else {
            select.selectedIndex = 0;
        }
        this._setDefaultTitle(select);

        // Pre-select class on grades tab too
        const gradeSelect = this.el.querySelector('[data-panel="grades"] select[name="class_id"]');
        if (gradeSelect && classId) {
            gradeSelect.value = classId;
        } else if (gradeSelect) {
            gradeSelect.selectedIndex = 0;
        }
    }

    _setDefaultTitle(select) {
        const input = this.el.querySelector('.o_gsms_qa_panel--active input[name="name"]');
        if (!input) {
            return;
        }
        const option = select.options[select.selectedIndex];
        const className = option ? option.textContent.trim() : '';
        const userName = this.el.dataset.userName || '';
        const now = new Date();
        const yymmdd = [
            String(now.getFullYear()).slice(2),
            String(now.getMonth() + 1).padStart(2, '0'),
            String(now.getDate()).padStart(2, '0'),
        ].join('');
        input.value = [className, userName, yymmdd].filter(Boolean).join(' - ');
    }

    onHidden() {
        const select = this.el.querySelector('.o_gsms_qa_panel--active select[name="class_id"]');
        if (select) {
            select.selectedIndex = 0;
        }
        this._switchTab('attendance');
    }

    _onTabClick(ev) {
        const mode = ev.currentTarget.dataset.mode;
        this._switchTab(mode);
    }

    _switchTab(mode) {
        for (const tab of this.el.querySelectorAll('.o_gsms_qa_tab')) {
            tab.classList.toggle('o_gsms_qa_tab--active', tab.dataset.mode === mode);
        }
        for (const panel of this.el.querySelectorAll('.o_gsms_qa_panel')) {
            panel.classList.toggle('o_gsms_qa_panel--active', panel.dataset.panel === mode);
        }
    }

    _onGradesSubmit(ev) {
        ev.preventDefault();
        const select = this.el.querySelector('[data-panel="grades"] select[name="class_id"]');
        if (select && select.value) {
            window.location.href = `/gsms/classes/${select.value}/grades`;
        }
    }
}

registry.category('public.interactions').add('gsms_portal.gsms_quick_attendance_modal', GsmsQuickAttendanceModal);
