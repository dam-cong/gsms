/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState, onWillStart, useRef, onMounted, onPatched, onWillUnmount } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { loadBundle } from "@web/core/assets";
import { _t } from "@web/core/l10n/translation";

const SACRAMENT_LABELS = {
    baptism: () => _t("Baptism"),
    communion: () => _t("First Communion"),
    confirmation: () => _t("Confirmation"),
};

class GsmsAdminDashboard extends Component {
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.pieAttendanceRef = useRef("pie-attendance");
        this.barRankingRef = useRef("bar-ranking");
        this.pieConductRef = useRef("pie-conduct");
        this.linePieTrendRef = useRef("line-trend");
        this.pieAcademicRankRef = useRef("pie-academic-rank");
        this.pieConclusionRef = useRef("pie-conclusion");
        this.barSubjectRef = useRef("bar-subject");
        this.pieAttendanceInstance = null;
        this.barRankingInstance = null;
        this.pieConductInstance = null;
        this.lineTrendInstance = null;
        this.pieAcademicRankInstance = null;
        this.pieConclusionInstance = null;
        this.barSubjectInstance = null;
        this._pieAttKey = "";
        this._barKey = "";
        this._pieCondKey = "";
        this._lineTrendKey = "";
        this._pieRankKey = "";
        this._pieConclusionKey = "";
        this._barSubjectKey = "";

        this.currentMonthAnchor = null;

        this.state = useState({
            loading: true,
            attendance: { present: 0, absent: 0, excused: 0, late: 0, early_leave: 0, total: 0 },
            attendancePrevPct: null,
            summary: { students: 0, classes: 0, teachers: 0 },
            concernStudents: [],
            pendingCards: [],
            ranking: [],
            conduct: {},
            academicRank: { excellent: 0, good: 0, average: 0, weak: 0 },
            trend: [],
            classesWithoutHomeroom: [],
            sacraments: {},
            levels: [],
            years: [],
            selectedMonth: { year: 0, month: 0 },
            filters: { levelId: '', yearId: false },
            yoy: { current: 0, previous: null, delta_pct: null },
            conclusion: { promoted: 0, reconsider: 0, held_back: 0 },
            subjectAverage: [],
            reportCardAging: { buckets: { under_3d: 0, from_3_to_7d: 0, over_7d: 0 }, avg_approval_hours: null },
            teachersWithoutClass: [],
            gradeEntryRate: { done: 0, total: 0, pct: null },
        });

        onWillStart(async () => {
            try {
                await loadBundle("web.chartjs_lib");
                await this.loadFilterOptions();
                await this.loadAllData();
            } catch (e) {
                console.error("GsmsAdminDashboard onWillStart error:", e);
            } finally {
                this.state.loading = false;
            }
        });

        onMounted(() => {
            requestAnimationFrame(() => this.renderAllCharts());
        });

        onPatched(() => {
            requestAnimationFrame(() => this.renderAllCharts());
        });

        onWillUnmount(() => {
            for (const instance of [
                this.pieAttendanceInstance, this.barRankingInstance,
                this.pieConductInstance, this.lineTrendInstance,
                this.pieAcademicRankInstance, this.pieConclusionInstance,
                this.barSubjectInstance,
            ]) {
                if (instance) instance.destroy();
            }
        });
    }

    t(str) {
        return _t(str);
    }

    renderAllCharts() {
        this.renderPieAttendance();
        this.renderBarRanking();
        this.renderPieConduct();
        this.renderLineTrend();
        this.renderPieAcademicRank();
        this.renderPieConclusion();
        this.renderBarSubject();
    }

    async loadFilterOptions() {
        const [levels, years] = await Promise.all([
            this.orm.call("gsms.dashboard", "get_levels", []),
            this.orm.call("gsms.dashboard", "get_academic_years", []),
        ]);
        this.state.levels = levels;
        this.state.years = years;
        const current = years.find((y) => y.is_current);
        this.state.filters.yearId = current ? current.id : (years[0] ? years[0].id : false);
    }

    get _yearLevelKwargs() {
        return {
            year_id: this.state.filters.yearId || undefined,
            level_id: this.state.filters.levelId || undefined,
        };
    }

    async loadAllData() {
        const kwargs = this._yearLevelKwargs;
        const [
            att, summary, concern, cards, ranking, conduct, academicRank, trend,
            noHomeroom, sacraments, yoy, conclusion, subjectAverage, aging,
            teachersWithoutClass, gradeEntryRate,
        ] = await Promise.all([
            this.orm.call("gsms.dashboard", "get_attendance_by_month", []),
            this.orm.call("gsms.dashboard", "get_summary_counts", [], { year_id: kwargs.year_id }),
            this.orm.call("gsms.dashboard", "get_concern_students", [], kwargs),
            this.orm.call("gsms.dashboard", "get_pending_report_cards", []),
            this.orm.call("gsms.dashboard", "get_class_attendance_ranking", [], { level_id: kwargs.level_id }),
            this.orm.call("gsms.dashboard", "get_conduct_distribution", [], kwargs),
            this.orm.call("gsms.dashboard", "get_academic_rank_distribution", [], kwargs),
            this.orm.call("gsms.dashboard", "get_attendance_trend", [], { year_id: kwargs.year_id }),
            this.orm.call("gsms.dashboard", "get_classes_without_homeroom", [], { year_id: kwargs.year_id }),
            this.orm.call("gsms.dashboard", "get_sacrament_progress", []),
            this.orm.call("gsms.dashboard", "get_enrollment_yoy", [], { year_id: kwargs.year_id }),
            this.orm.call("gsms.dashboard", "get_conclusion_distribution", [], { year_id: kwargs.year_id }),
            this.orm.call("gsms.dashboard", "get_subject_average", [], { year_id: kwargs.year_id }),
            this.orm.call("gsms.dashboard", "get_pending_report_cards_aging", [], { year_id: kwargs.year_id }),
            this.orm.call("gsms.dashboard", "get_teachers_without_class", []),
            this.orm.call("gsms.dashboard", "get_grade_entry_rate", [], { year_id: kwargs.year_id }),
        ]);
        this.state.attendance = att;
        this.currentMonthAnchor = { year: att.year, month: att.month };
        this.state.selectedMonth = { year: att.year, month: att.month };
        this.state.summary = summary;
        this.state.concernStudents = concern;
        this.state.pendingCards = cards;
        this.state.ranking = ranking;
        this.state.conduct = conduct;
        this.state.academicRank = academicRank;
        this.state.trend = trend;
        this.state.classesWithoutHomeroom = noHomeroom;
        this.state.sacraments = sacraments;
        this.state.yoy = yoy;
        this.state.conclusion = conclusion;
        this.state.subjectAverage = subjectAverage;
        this.state.reportCardAging = aging;
        this.state.teachersWithoutClass = teachersWithoutClass;
        this.state.gradeEntryRate = gradeEntryRate;
        await this._loadPrevMonthAttendance();
    }

    async _loadPrevMonthAttendance() {
        const { year, month } = this.state.selectedMonth;
        const prevMonth = month === 1 ? 12 : month - 1;
        const prevYear = month === 1 ? year - 1 : year;
        const prev = await this.orm.call("gsms.dashboard", "get_attendance_by_month", [], { year: prevYear, month: prevMonth });
        this.state.attendancePrevPct = prev.total ? Math.round((prev.present / prev.total) * 1000) / 10 : null;
    }

    async loadMonthData() {
        const { year, month } = this.state.selectedMonth;
        const kwargs = this._yearLevelKwargs;
        const [att, ranking] = await Promise.all([
            this.orm.call("gsms.dashboard", "get_attendance_by_month", [], { year, month }),
            this.orm.call("gsms.dashboard", "get_class_attendance_ranking", [], { year, month, level_id: kwargs.level_id }),
        ]);
        this.state.attendance = att;
        this.state.ranking = ranking;
        await this._loadPrevMonthAttendance();
    }

    async onFilterChange() {
        await Promise.all([this.loadMonthData(), this._reloadFilteredWidgets()]);
    }

    async _reloadFilteredWidgets() {
        const kwargs = this._yearLevelKwargs;
        const [
            summary, concern, academicRank, trend, noHomeroom, conduct, yoy,
            conclusion, subjectAverage, aging, gradeEntryRate,
        ] = await Promise.all([
            this.orm.call("gsms.dashboard", "get_summary_counts", [], { year_id: kwargs.year_id }),
            this.orm.call("gsms.dashboard", "get_concern_students", [], kwargs),
            this.orm.call("gsms.dashboard", "get_academic_rank_distribution", [], kwargs),
            this.orm.call("gsms.dashboard", "get_attendance_trend", [], { year_id: kwargs.year_id }),
            this.orm.call("gsms.dashboard", "get_classes_without_homeroom", [], { year_id: kwargs.year_id }),
            this.orm.call("gsms.dashboard", "get_conduct_distribution", [], kwargs),
            this.orm.call("gsms.dashboard", "get_enrollment_yoy", [], { year_id: kwargs.year_id }),
            this.orm.call("gsms.dashboard", "get_conclusion_distribution", [], { year_id: kwargs.year_id }),
            this.orm.call("gsms.dashboard", "get_subject_average", [], { year_id: kwargs.year_id }),
            this.orm.call("gsms.dashboard", "get_pending_report_cards_aging", [], { year_id: kwargs.year_id }),
            this.orm.call("gsms.dashboard", "get_grade_entry_rate", [], { year_id: kwargs.year_id }),
        ]);
        this.state.summary = summary;
        this.state.concernStudents = concern;
        this.state.academicRank = academicRank;
        this.state.trend = trend;
        this.state.classesWithoutHomeroom = noHomeroom;
        this.state.conduct = conduct;
        this.state.yoy = yoy;
        this.state.conclusion = conclusion;
        this.state.subjectAverage = subjectAverage;
        this.state.reportCardAging = aging;
        this.state.gradeEntryRate = gradeEntryRate;
    }

    get monthLabel() {
        const { year, month } = this.state.selectedMonth;
        return `${String(month).padStart(2, "0")}/${year}`;
    }

    get isNextMonthDisabled() {
        if (!this.currentMonthAnchor) return true;
        const { year, month } = this.state.selectedMonth;
        return year === this.currentMonthAnchor.year && month === this.currentMonthAnchor.month;
    }

    get attendancePct() {
        const a = this.state.attendance;
        return a.total ? Math.round((a.present / a.total) * 1000) / 10 : null;
    }

    get attendanceDelta() {
        if (this.attendancePct === null || this.state.attendancePrevPct === null) return null;
        return Math.round((this.attendancePct - this.state.attendancePrevPct) * 10) / 10;
    }

    get maxConcernSeverity() {
        return Math.max(1, ...this.state.concernStudents.map((s) => s.severity || 1));
    }

    get hasTrendData() {
        return this.state.trend.some((r) => r.pct !== null && r.pct !== undefined);
    }

    get hasAcademicRankData() {
        const r = this.state.academicRank;
        return !!(r.excellent || r.good || r.average || r.weak);
    }

    get hasConductData() {
        const c = this.state.conduct;
        return !!(c.good || c.fair || c.average || c.weak);
    }

    get hasConclusionData() {
        const c = this.state.conclusion;
        return !!(c.promoted || c.reconsider || c.held_back);
    }

    get gradeEntryRateLabel() {
        const r = this.state.gradeEntryRate;
        return r.pct !== null && r.pct !== undefined ? r.pct + '%' : '-';
    }

    get avgApprovalDaysLabel() {
        const hours = this.state.reportCardAging.avg_approval_hours;
        return hours !== null && hours !== undefined ? Math.round(hours / 24 * 10) / 10 : null;
    }

    async changeMonth(delta) {
        let { year, month } = this.state.selectedMonth;
        month += delta;
        if (month < 1) { month = 12; year -= 1; }
        else if (month > 12) { month = 1; year += 1; }
        this.state.selectedMonth = { year, month };
        await this.loadMonthData();
    }

    prevMonth() {
        this.changeMonth(-1);
    }

    nextMonth() {
        if (this.isNextMonthDisabled) return;
        this.changeMonth(1);
    }

    renderPieAttendance() {
        if (this.pieAttendanceInstance) {
            const key = JSON.stringify(this.state.attendance);
            if (key === this._pieAttKey) return;
        }
        if (this.pieAttendanceInstance) { this.pieAttendanceInstance.destroy(); this.pieAttendanceInstance = null; }
        const canvas = this.pieAttendanceRef.el;
        if (!canvas) return;
        const att = this.state.attendance;
        const data = [att.present, att.absent, att.excused, att.late, att.early_leave].filter(v => v > 0);
        if (!data.length) return;
        const labels = [];
        const colors = [];
        if (att.present) { labels.push(_t("Present")); colors.push("#22c55e"); }
        if (att.absent) { labels.push(_t("Absent")); colors.push("#ef4444"); }
        if (att.excused) { labels.push(_t("Excused")); colors.push("#f59e0b"); }
        if (att.late) { labels.push(_t("Late")); colors.push("#8b5cf6"); }
        if (att.early_leave) { labels.push(_t("Early Leave")); colors.push("#6366f1"); }
        try {
            this._pieAttKey = JSON.stringify(this.state.attendance);
            this.pieAttendanceInstance = new Chart(canvas, {
                type: "doughnut",
                data: {
                    labels: labels,
                    datasets: [{ data, backgroundColor: colors, borderWidth: 0, hoverOffset: 6 }],
                },
                options: {
                    responsive: true, maintainAspectRatio: false,
                    plugins: {
                        legend: { display: true, position: "bottom", labels: { usePointStyle: true, padding: 10, font: { size: 12 }, color: "#475569", boxWidth: 12 } },
                    },
                },
            });
        } catch (e) { console.warn("Pie attendance failed:", e); }
    }

    renderBarRanking() {
        if (this.barRankingInstance) {
            const key = JSON.stringify(this.state.ranking);
            if (key === this._barKey) return;
        }
        if (this.barRankingInstance) { this.barRankingInstance.destroy(); this.barRankingInstance = null; }
        const canvas = this.barRankingRef.el;
        if (!canvas || !this.state.ranking.length) return;
        try {
            this._barKey = JSON.stringify(this.state.ranking);
            // Đặt chiều cao canvas theo số lớp (px cố định, không phải
            // %) — nhiều lớp thì canvas cao hơn khung hiển thị, khung
            // cha (.o_gsms_ranking_wrap) tự cuộn dọc để xem hết, thay vì
            // ép Chart.js co bar/label lại đến mức không đọc được.
            const rowHeight = 32;
            const minHeight = canvas.parentElement.clientHeight || 200;
            canvas.style.height = Math.max(minHeight, this.state.ranking.length * rowHeight) + "px";
            this.barRankingInstance = new Chart(canvas, {
                type: "bar",
                data: {
                    labels: this.state.ranking.map(r => r.class_name),
                    datasets: [{
                        label: _t("Present %"),
                        data: this.state.ranking.map(r => r.present_pct),
                        backgroundColor: this.state.ranking.map(r => r.present_pct >= 80 ? "#22c55e" : r.present_pct >= 60 ? "#f59e0b" : "#ef4444"),
                        barThickness: 28,
                    }],
                },
                options: {
                    indexAxis: "y", responsive: true, maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        x: { beginAtZero: true, max: 100, ticks: { color: "#64748b" }, grid: { color: "#f1f5f9" } },
                        y: { ticks: { color: "#1e293b", font: { weight: "bold", size: 12 } }, grid: { display: false } },
                    },
                },
            });
        } catch (e) { console.warn("Bar ranking failed:", e); }
    }

    renderPieConduct() {
        if (this.pieConductInstance) {
            const key = JSON.stringify(this.state.conduct);
            if (key === this._pieCondKey) return;
        }
        if (this.pieConductInstance) { this.pieConductInstance.destroy(); this.pieConductInstance = null; }
        const canvas = this.pieConductRef.el;
        if (!canvas) return;
        const c = this.state.conduct;
        const data = [c.good, c.fair, c.average, c.weak].filter(v => v > 0);
        if (!data.length) return;
        const labels = [];
        const colors = [];
        if (c.good) { labels.push(_t("Good")); colors.push("#22c55e"); }
        if (c.fair) { labels.push(_t("Fair")); colors.push("#f59e0b"); }
        if (c.average) { labels.push(_t("Average")); colors.push("#f97316"); }
        if (c.weak) { labels.push(_t("Weak")); colors.push("#ef4444"); }
        try {
            this._pieCondKey = JSON.stringify(this.state.conduct);
            this.pieConductInstance = new Chart(canvas, {
                type: "doughnut",
                data: {
                    labels: labels,
                    datasets: [{ data, backgroundColor: colors, borderWidth: 0, hoverOffset: 6 }],
                },
                options: {
                    responsive: true, maintainAspectRatio: false,
                    plugins: {
                        legend: { display: true, position: "bottom", labels: { usePointStyle: true, padding: 10, font: { size: 12 }, color: "#475569", boxWidth: 12 } },
                    },
                },
            });
        } catch (e) { console.warn("Pie conduct failed:", e); }
    }

    renderLineTrend() {
        if (this.lineTrendInstance) {
            const key = JSON.stringify(this.state.trend);
            if (key === this._lineTrendKey) return;
        }
        if (this.lineTrendInstance) { this.lineTrendInstance.destroy(); this.lineTrendInstance = null; }
        const canvas = this.linePieTrendRef.el;
        if (!canvas || !this.hasTrendData) return;
        try {
            this._lineTrendKey = JSON.stringify(this.state.trend);
            this.lineTrendInstance = new Chart(canvas, {
                type: "line",
                data: {
                    labels: this.state.trend.map(r => r.label),
                    datasets: [{
                        label: _t("Attendance %"),
                        data: this.state.trend.map(r => r.pct),
                        borderColor: "#3b82f6",
                        backgroundColor: "rgba(59, 130, 246, 0.12)",
                        fill: true,
                        tension: 0.3,
                        spanGaps: true,
                        pointRadius: 3,
                    }],
                },
                options: {
                    responsive: true, maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        y: { beginAtZero: true, max: 100, ticks: { callback: (v) => v + "%" } },
                        x: { grid: { display: false } },
                    },
                },
            });
        } catch (e) { console.warn("Line trend failed:", e); }
    }

    renderPieAcademicRank() {
        if (this.pieAcademicRankInstance) {
            const key = JSON.stringify(this.state.academicRank);
            if (key === this._pieRankKey) return;
        }
        if (this.pieAcademicRankInstance) { this.pieAcademicRankInstance.destroy(); this.pieAcademicRankInstance = null; }
        const canvas = this.pieAcademicRankRef.el;
        if (!canvas) return;
        const r = this.state.academicRank;
        const data = [r.excellent, r.good, r.average, r.weak].filter(v => v > 0);
        if (!data.length) return;
        const labels = [];
        const colors = [];
        if (r.excellent) { labels.push(_t("Excellent")); colors.push("#0d9488"); }
        if (r.good) { labels.push(_t("Good")); colors.push("#22c55e"); }
        if (r.average) { labels.push(_t("Average")); colors.push("#f59e0b"); }
        if (r.weak) { labels.push(_t("Weak")); colors.push("#ef4444"); }
        try {
            this._pieRankKey = JSON.stringify(this.state.academicRank);
            this.pieAcademicRankInstance = new Chart(canvas, {
                type: "doughnut",
                data: {
                    labels: labels,
                    datasets: [{ data, backgroundColor: colors, borderWidth: 0, hoverOffset: 6 }],
                },
                options: {
                    responsive: true, maintainAspectRatio: false,
                    plugins: {
                        legend: { display: true, position: "bottom", labels: { usePointStyle: true, padding: 10, font: { size: 12 }, color: "#475569", boxWidth: 12 } },
                    },
                },
            });
        } catch (e) { console.warn("Pie academic rank failed:", e); }
    }

    renderPieConclusion() {
        if (this.pieConclusionInstance) {
            const key = JSON.stringify(this.state.conclusion);
            if (key === this._pieConclusionKey) return;
        }
        if (this.pieConclusionInstance) { this.pieConclusionInstance.destroy(); this.pieConclusionInstance = null; }
        const canvas = this.pieConclusionRef.el;
        if (!canvas) return;
        const c = this.state.conclusion;
        const data = [c.promoted, c.reconsider, c.held_back].filter(v => v > 0);
        if (!data.length) return;
        const labels = [];
        const colors = [];
        if (c.promoted) { labels.push(_t("Promoted")); colors.push("#22c55e"); }
        if (c.reconsider) { labels.push(_t("Reconsider")); colors.push("#f59e0b"); }
        if (c.held_back) { labels.push(_t("Held Back")); colors.push("#ef4444"); }
        try {
            this._pieConclusionKey = JSON.stringify(this.state.conclusion);
            this.pieConclusionInstance = new Chart(canvas, {
                type: "doughnut",
                data: {
                    labels: labels,
                    datasets: [{ data, backgroundColor: colors, borderWidth: 0, hoverOffset: 6 }],
                },
                options: {
                    responsive: true, maintainAspectRatio: false,
                    plugins: {
                        legend: { display: true, position: "bottom", labels: { usePointStyle: true, padding: 10, font: { size: 12 }, color: "#475569", boxWidth: 12 } },
                    },
                },
            });
        } catch (e) { console.warn("Pie conclusion failed:", e); }
    }

    renderBarSubject() {
        if (this.barSubjectInstance) {
            const key = JSON.stringify(this.state.subjectAverage);
            if (key === this._barSubjectKey) return;
        }
        if (this.barSubjectInstance) { this.barSubjectInstance.destroy(); this.barSubjectInstance = null; }
        const canvas = this.barSubjectRef.el;
        if (!canvas || !this.state.subjectAverage.length) return;
        try {
            this._barSubjectKey = JSON.stringify(this.state.subjectAverage);
            const rowHeight = 32;
            const minHeight = canvas.parentElement.clientHeight || 200;
            canvas.style.height = Math.max(minHeight, this.state.subjectAverage.length * rowHeight) + "px";
            this.barSubjectInstance = new Chart(canvas, {
                type: "bar",
                data: {
                    labels: this.state.subjectAverage.map(r => r.subject_name),
                    datasets: [{
                        label: _t("Average Score"),
                        data: this.state.subjectAverage.map(r => r.avg_score),
                        backgroundColor: this.state.subjectAverage.map(r =>
                            r.avg_score >= 8 ? "#0d9488" : r.avg_score >= 6.5 ? "#22c55e"
                                : r.avg_score >= 5 ? "#f59e0b" : "#ef4444"),
                        barThickness: 28,
                    }],
                },
                options: {
                    indexAxis: "y", responsive: true, maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        x: { beginAtZero: true, max: 10, ticks: { color: "#64748b" }, grid: { color: "#f1f5f9" } },
                        y: { ticks: { color: "#1e293b", font: { weight: "bold", size: 12 } }, grid: { display: false } },
                    },
                },
            });
        } catch (e) { console.warn("Bar subject failed:", e); }
    }

    sacramentLabel(sacType) {
        const fn = SACRAMENT_LABELS[sacType];
        return fn ? fn() : sacType;
    }

    sacramentTotal(row) {
        return (row.done || 0) + (row.not_done || 0) + (row.unknown || 0);
    }

    sacramentPct(row, key) {
        const total = this.sacramentTotal(row);
        return total ? Math.round(((row[key] || 0) / total) * 1000) / 10 : 0;
    }

    openAbsentList() {
        const today = new Date().toISOString().slice(0, 10);
        this.action.doAction({
            type: "ir.actions.act_window", res_model: "gsms.attendance",
            view_mode: "list,form", target: "current",
            domain: [["state", "=", "absent"], ["date", "=", today]],
        });
    }

    openConcernStudents() {
        const ids = this.state.concernStudents.map(s => s.id);
        this.action.doAction({
            type: "ir.actions.act_window", res_model: "gsms.student",
            view_mode: "list,form", target: "current",
            domain: [["id", "in", ids]],
        });
    }

    openPendingCards() {
        const ids = this.state.pendingCards.map(c => c.id);
        this.action.doAction({
            type: "ir.actions.act_window", res_model: "gsms.report.card",
            view_mode: "list,form", target: "current",
            domain: [["state", "=", "submitted"]],
        });
    }

    openStudentForm(id) {
        this.action.doAction({
            type: "ir.actions.act_window", res_model: "gsms.student",
            res_id: id, view_mode: "form", target: "new",
        });
    }

    openClassForm(id) {
        this.action.doAction({
            type: "ir.actions.act_window", res_model: "gsms.class",
            res_id: id, view_mode: "form", target: "new",
        });
    }

    openTeacherForm(id) {
        this.action.doAction({
            type: "ir.actions.act_window", res_model: "gsms.teacher",
            res_id: id, view_mode: "form", target: "new",
        });
    }

    openConductChart() {
        this.action.doAction({
            type: "ir.actions.act_window", res_model: "gsms.conduct",
            view_mode: "graph,list", target: "current",
        });
    }

    // "Xuất báo cáo" (mục 16.4 nhóm G) — tái dùng action pivot/list đã có
    // ở mục 5.1, không tự viết export riêng.
    openAttendanceReport() {
        this.action.doAction("gsms_core.action_gsms_attendance");
    }
}

GsmsAdminDashboard.template = "gsms.AdminDashboard";
GsmsAdminDashboard.components = {};

registry.category("actions").add("gsms.admin_dashboard_js", GsmsAdminDashboard);
