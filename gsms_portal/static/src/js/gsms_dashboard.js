import { Interaction } from '@web/public/interaction';
import { registry } from '@web/core/registry';

export class GsmsDashboardCharts extends Interaction {
    static selector = '#gsms-dashboard-charts';

    setup() {
        super.setup();
        this._charts = [];
        this._renderCharts();
    }

    destroy() {
        for (const chart of this._charts) {
            chart.destroy();
        }
        this._charts = [];
        super.destroy();
    }

    _getData() {
        const script = document.querySelector('#gsms-dashboard-data');
        if (!script) return null;
        try { return JSON.parse(script.textContent); }
        catch { return null; }
    }

    _renderCharts() {
        const data = this._getData();
        if (!data) return;
        if (window.Chart) {
            this._initCharts(data);
        } else {
            const interval = setInterval(() => {
                if (window.Chart) {
                    clearInterval(interval);
                    this._initCharts(data);
                }
            }, 100);
            setTimeout(() => clearInterval(interval), 5000);
        }
    }

    _initCharts(data) {
        this._renderAttendanceDonut(data.attendance_today_breakdown || {});
        this._renderClassRankingBar(data.class_attendance_ranking || []);
        this._renderConductDoughnut(data.conduct_distribution || {});
    }

    _renderAttendanceDonut(breakdown) {
        const canvas = this.el.querySelector('#gsms-attendance-chart');
        if (!canvas || typeof Chart === 'undefined') return;

        const root = document.documentElement;
        const cs = (v) => getComputedStyle(root).getPropertyValue(v).trim();

        const labels = ['Đúng giờ', 'Đến muộn', 'Vắng mặt', 'Được miễn'];
        const keys = ['present', 'late', 'absent', 'excused'];
        const colorVars = ['--gsms-present', '--gsms-late', '--gsms-absent', '--gsms-excused'];
        const fallbacks = ['#2e7d32', '#ef6c00', '#c62828', '#78909c'];
        const values = keys.map((k) => breakdown[k] || 0);
        const colors = colorVars.map((v, i) => cs(v) || fallbacks[i]);
        const total = values.reduce((a, b) => a + b, 0);

        const chart = new Chart(canvas, {
            type: 'doughnut',
            data: {
                labels,
                datasets: [{
                    data: values,
                    backgroundColor: colors,
                    borderWidth: 0,
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '65%',
                plugins: {
                    legend: { display: false },
                    tooltip: { enabled: true },
                },
            },
        });
        this._charts.push(chart);

        // Center text
        const ctx = canvas.getContext('2d');
        requestAnimationFrame(() => {
            const w = canvas.width;
            const h = canvas.height;
            ctx.save();
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';
            ctx.font = 'bold 1.25rem sans-serif';
            ctx.fillStyle = cs('--gsms-text') || '#263238';
            ctx.fillText(`${total}`, w / 2, h / 2 - 8);
            ctx.font = '0.7rem sans-serif';
            ctx.fillStyle = cs('--gsms-text-muted') || '#78909c';
            ctx.fillText('tổng', w / 2, h / 2 + 12);
            ctx.restore();
        });

        // Legend below chart
        const legendEl = this.el.querySelector('#gsms-attendance-legend');
        if (legendEl) {
            legendEl.innerHTML = labels.map((l, i) =>
                `<span class="o_gsms_legend_item">
                    <span class="o_gsms_legend_dot" style="background:${colors[i]}"></span>
                    ${l}: <strong>${values[i]}</strong>
                </span>`
            ).join('');
        }
    }

    _renderConductDoughnut(distribution) {
        const canvas = this.el.querySelector('#gsms-conduct-chart');
        if (!canvas || typeof Chart === 'undefined') return;

        const root = document.documentElement;
        const cs = (v) => getComputedStyle(root).getPropertyValue(v).trim();

        // Màu khớp đúng .o_gsms_state_btn--good/fair/average/weak ở
        // trang Conduct (mục 8.1 giai-doan-5-bao-cao-dashboard.md).
        const labels = ['Good', 'Fair', 'Average', 'Weak'];
        const colorVars = ['--gsms-present', '--gsms-late', '--gsms-excused', '--gsms-absent'];
        const fallbacks = ['#2e7d32', '#ef6c00', '#78909c', '#c62828'];
        const values = labels.map((l) => distribution[l] || 0);
        const colors = colorVars.map((v, i) => cs(v) || fallbacks[i]);

        const chart = new Chart(canvas, {
            type: 'doughnut',
            data: {
                labels,
                datasets: [{
                    data: values,
                    backgroundColor: colors,
                    borderWidth: 0,
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '65%',
                plugins: {
                    legend: { display: false },
                    tooltip: { enabled: true },
                },
            },
        });
        this._charts.push(chart);

        const legendEl = this.el.querySelector('#gsms-conduct-legend');
        if (legendEl) {
            legendEl.innerHTML = labels.map((l, i) =>
                `<span class="o_gsms_legend_item">
                    <span class="o_gsms_legend_dot" style="background:${colors[i]}"></span>
                    ${l}: <strong>${values[i]}</strong>
                </span>`
            ).join('');
        }
    }

    _renderClassRankingBar(ranking) {
        const canvas = this.el.querySelector('#gsms-class-ranking-chart');
        if (!canvas || typeof Chart === 'undefined' || !ranking.length) return;

        const root = document.documentElement;
        const cs = (v) => getComputedStyle(root).getPropertyValue(v).trim();
        const primary = cs('--gsms-primary') || '#1e88e5';

        const labels = ranking.map((c) => c.name);
        const values = ranking.map((c) => c.rate);
        const barColors = values.map((v) => {
            if (v >= 90) return cs('--gsms-present') || '#2e7d32';
            if (v >= 70) return cs('--gsms-late') || '#ef6c00';
            return cs('--gsms-absent') || '#c62828';
        });

        const chart = new Chart(canvas, {
            type: 'bar',
            data: {
                labels,
                datasets: [{
                    data: values,
                    backgroundColor: barColors,
                    borderRadius: 6,
                    barPercentage: 0.6,
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: (ctx) => `${ctx.parsed.y}%`,
                        },
                    },
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 100,
                        ticks: {
                            callback: (v) => v + '%',
                            precision: 0,
                        },
                        grid: { display: false },
                    },
                    x: { grid: { display: false } },
                },
            },
        });
        this._charts.push(chart);
    }
}

registry.category('public.interactions').add('gsms_portal.gsms_dashboard_charts', GsmsDashboardCharts);
