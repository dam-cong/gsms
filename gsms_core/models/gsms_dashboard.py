# -*- coding: utf-8 -*-
import calendar
from datetime import date

from odoo import _, api, fields, models


class GsmsDashboard(models.TransientModel):
    _name = 'gsms.dashboard'
    _description = 'Admin Dashboard Data Provider'

    @api.model
    def _get_month_bounds(self, year=None, month=None):
        today = fields.Date.context_today(self)
        year = year or today.year
        month = month or today.month
        first_day = date(year, month, 1)
        last_day = date(year, month, calendar.monthrange(year, month)[1])
        return first_day, last_day, year, month

    @api.model
    def _get_current_academic_year(self):
        Year = self.env['gsms.academic.year']
        year = Year.search([('is_current', '=', True)], limit=1)
        if not year:
            year = Year.search([], order='date_start desc', limit=1)
        return year

    @api.model
    def _resolve_academic_year(self, year_id=None):
        if year_id:
            return self.env['gsms.academic.year'].browse(year_id)
        return self._get_current_academic_year()

    @api.model
    def _get_current_term(self, year):
        if not year:
            return self.env['gsms.term']
        today = fields.Date.context_today(self)
        Term = self.env['gsms.term']
        term = Term.search([
            ('academic_year_id', '=', year.id),
            ('date_start', '<=', today),
            ('date_end', '>=', today),
        ], limit=1)
        if not term:
            # Loại các kỳ chưa cấu hình ngày (date_start=NULL) khỏi fallback —
            # Postgres sắp NULL LÊN ĐẦU với ORDER BY ... DESC, nên nếu không
            # loại trừ, kỳ "trống" (vd. Học kỳ 2 chưa cấu hình) sẽ bị chọn
            # nhầm thay cho kỳ thật gần nhất đã có ngày.
            term = Term.search([
                ('academic_year_id', '=', year.id),
                ('date_start', '!=', False),
            ], order='date_start desc', limit=1)
        return term

    @api.model
    def get_attendance_by_month(self, year=None, month=None):
        first_day, last_day, year, month = self._get_month_bounds(year, month)
        domain = [('date', '>=', first_day), ('date', '<=', last_day)]
        counts = {
            state: count
            for state, count in self.env['gsms.attendance']._read_group(
                domain, ['state'], ['__count'],
            )
        }
        present = counts.get('present', 0)
        absent = counts.get('absent', 0)
        excused = counts.get('excused', 0)
        late = counts.get('late', 0)
        early = counts.get('early_leave', 0)
        return {
            'present': present,
            'absent': absent,
            'excused': excused,
            'late': late,
            'early_leave': early,
            'total': present + absent + excused + late + early,
            'year': year,
            'month': month,
        }

    @api.model
    def get_attendance_trend(self, year_id=None):
        """% chuyên cần theo từng tháng của năm học (mục 16.4 nhóm B) —
        dùng lại _get_month_bounds() cho từng tháng thay vì read_group
        theo granularity 'date:month' để tránh phụ thuộc định dạng label
        trả về của Odoo cho group-by theo tháng (không đoán, verify trực
        tiếp qua vòng lặp tường minh)."""
        year = self._resolve_academic_year(year_id)
        if not year or not year.date_start or not year.date_end:
            return []
        result = []
        current = year.date_start.replace(day=1)
        end_month = year.date_end.replace(day=1)
        while current <= end_month:
            first_day, last_day, y, m = self._get_month_bounds(current.year, current.month)
            counts = {
                state: count
                for state, count in self.env['gsms.attendance']._read_group(
                    [('date', '>=', first_day), ('date', '<=', last_day)],
                    ['state'], ['__count'],
                )
            }
            total = sum(counts.values())
            pct = round(counts.get('present', 0) / total * 100, 1) if total else None
            result.append({'label': '%02d/%d' % (m, y), 'pct': pct})
            current = date(y + 1, 1, 1) if m == 12 else date(y, m + 1, 1)
        return result

    @api.model
    def get_summary_counts(self, year_id=None):
        # Vá lỗi mục 16.3.1: bản cũ search_count(active=True) không lọc
        # năm học -> cộng dồn lớp/học sinh của MỌI năm học từng tạo, sai
        # lệch dần theo thời gian với trường vận hành nhiều năm. "classes"
        # và "students" (qua enrollment) nay scope theo 1 năm học cụ thể
        # (mặc định năm đang is_current); "teachers" giữ nguyên đếm toàn
        # trường vì giáo lý viên là thực thể xuyên năm (đã chốt mục 16.9).
        year = self._resolve_academic_year(year_id)
        class_domain = [('active', '=', True)]
        if year:
            class_domain.append(('academic_year_id', '=', year.id))
        classes = self.env['gsms.class'].search(class_domain)
        enrollments = self.env['gsms.enrollment'].search([
            ('class_id', 'in', classes.ids), ('active', '=', True),
        ])
        return {
            'students': len(enrollments.mapped('student_id')),
            'classes': len(classes),
            'teachers': self.env['gsms.teacher'].search_count([('active', '=', True)]),
            'year_id': year.id if year else False,
            'year_name': year.name if year else '',
        }

    @api.model
    def get_academic_rank_distribution(self, year_id=None, level_id=None):
        year = self._resolve_academic_year(year_id)
        domain = [('academic_rank', '!=', False)]
        if year:
            domain.append(('academic_year_id', '=', year.id))
        if level_id:
            domain.append(('class_id.level_id', '=', level_id))
        result = {'excellent': 0, 'good': 0, 'average': 0, 'weak': 0}
        for rank, count in self.env['gsms.report.card']._read_group(
                domain, ['academic_rank'], ['__count']):
            if rank in result:
                result[rank] = count
        return result

    @api.model
    def get_concern_students(self, year_id=None, level_id=None, limit=10):
        # Đổi thuật toán để khớp đúng tiêu chí đã chốt với người dùng ở
        # Portal (mục 10.11/16.9): vắng >=3 buổi trong học kỳ hiện tại
        # HOẶC hạnh kiểm Yếu gần nhất — thay hẳn thuật toán cũ "vắng liên
        # tiếp >=3 tuần" (mục 13) để Cha xứ (Admin) và Giáo lý viên
        # (Portal) luôn thấy cùng 1 con số cho cùng khái niệm nghiệp vụ.
        year = self._resolve_academic_year(year_id)
        term = self._get_current_term(year)
        class_domain = [('active', '=', True)]
        if year:
            class_domain.append(('academic_year_id', '=', year.id))
        if level_id:
            class_domain.append(('level_id', '=', level_id))
        classes = self.env['gsms.class'].search(class_domain)
        if not classes or not term:
            return []
        enrollments = self.env['gsms.enrollment'].search([
            ('class_id', 'in', classes.ids), ('active', '=', True),
        ])
        all_student_ids = set(enrollments.mapped('student_id').ids)
        if not all_student_ids:
            return []

        concern = {}
        absence_domain = [
            ('class_id', 'in', classes.ids),
            ('state', '=', 'absent'),
            ('date', '>=', term.date_start),
            ('date', '<=', term.date_end),
        ]
        for student, count in self.env['gsms.attendance']._read_group(
                absence_domain, ['student_id'], ['__count']):
            if count >= 3 and student.id in all_student_ids:
                concern[student.id] = {
                    'id': student.id,
                    'name': student.name,
                    'mshs': student.mshs or '',
                    'reasons': [_('Absent %(count)s times', count=count)],
                    'severity': count,
                }

        weak_students = self.env['gsms.conduct'].search([
            ('class_id', 'in', classes.ids),
            ('term_id', '=', term.id),
            ('state', '=', 'weak'),
        ]).mapped('student_id')
        for student in weak_students:
            if student.id not in all_student_ids:
                continue
            entry = concern.get(student.id)
            if entry:
                entry['reasons'].append(_('Weak conduct'))
            else:
                concern[student.id] = {
                    'id': student.id,
                    'name': student.name,
                    'mshs': student.mshs or '',
                    'reasons': [_('Weak conduct')],
                    'severity': 3,
                }

        result = sorted(concern.values(), key=lambda r: r['severity'], reverse=True)
        return result[:limit]

    @api.model
    def get_pending_report_cards(self):
        cards = self.env['gsms.report.card'].search_read(
            [('state', '=', 'submitted')],
            ['id', 'student_id', 'academic_year_id'],
        )
        return [{
            'id': c['id'],
            'student_name': c['student_id'][1] if c['student_id'] else '',
            'academic_year': c['academic_year_id'][1] if c['academic_year_id'] else '',
        } for c in cards]

    @api.model
    def get_class_attendance_ranking(self, year=None, month=None, level_id=None):
        first_day, last_day, year, month = self._get_month_bounds(year, month)
        class_domain = [('active', '=', True)]
        if level_id:
            class_domain.append(('level_id', '=', level_id))
        active_class_ids = self.env['gsms.class'].search(class_domain).ids
        domain = [
            ('date', '>=', first_day), ('date', '<=', last_day),
            ('class_id', 'in', active_class_ids),
        ]
        ranking = []
        for klass, avg_present, total in self.env['gsms.attendance']._read_group(
                domain, ['class_id'], ['is_present:avg', '__count']):
            if not total:
                continue
            ranking.append({
                'class_name': klass.name,
                'present_pct': round(avg_present * 100, 1),
                'total': total,
            })
        ranking.sort(key=lambda r: r['present_pct'], reverse=True)
        return ranking

    @api.model
    def get_conduct_distribution(self, year_id=None, level_id=None):
        year = self._resolve_academic_year(year_id)
        domain = []
        if year:
            domain.append(('academic_year_id', '=', year.id))
        if level_id:
            domain.append(('class_id.level_id', '=', level_id))
        result = {}
        for state_val, _label in self.env['gsms.conduct'].fields_get(
                allfields=['state'])['state']['selection']:
            result[state_val] = 0
        for state_val, count in self.env['gsms.conduct']._read_group(
                domain, ['state'], ['__count']):
            if state_val in result:
                result[state_val] = count
        return result

    @api.model
    def get_enrollment_yoy(self, year_id=None):
        """So sánh số học sinh (qua enrollment active) năm nay/năm trước
        (mục 16.4 nhóm A, Phase 2) — ẩn ở frontend nếu previous là None
        (chưa đủ 2 năm dữ liệu, đúng quyết định đã chốt)."""
        year = self._resolve_academic_year(year_id)
        if not year:
            return {'current': 0, 'previous': None, 'delta_pct': None}
        prev_year = self.env['gsms.academic.year'].search([
            ('company_id', '=', year.company_id.id),
            ('date_start', '<', year.date_start),
        ], order='date_start desc', limit=1)

        def _count(y):
            classes = self.env['gsms.class'].search([('academic_year_id', '=', y.id)])
            enrollments = self.env['gsms.enrollment'].search([
                ('class_id', 'in', classes.ids), ('active', '=', True),
            ])
            return len(enrollments.mapped('student_id'))

        current = _count(year)
        if not prev_year:
            return {'current': current, 'previous': None, 'delta_pct': None}
        previous = _count(prev_year)
        delta_pct = round((current - previous) / previous * 100, 1) if previous else None
        return {'current': current, 'previous': previous, 'delta_pct': delta_pct}

    @api.model
    def get_conclusion_distribution(self, year_id=None):
        year = self._resolve_academic_year(year_id)
        domain = [('conclusion', '!=', False)]
        if year:
            domain.append(('academic_year_id', '=', year.id))
        result = {'promoted': 0, 'reconsider': 0, 'held_back': 0}
        for conclusion, count in self.env['gsms.report.card']._read_group(
                domain, ['conclusion'], ['__count']):
            if conclusion in result:
                result[conclusion] = count
        return result

    @api.model
    def get_subject_average(self, year_id=None, term_id=None):
        year = self._resolve_academic_year(year_id)
        term = self.env['gsms.term'].browse(term_id) if term_id else self._get_current_term(year)
        domain = []
        if year:
            domain.append(('academic_year_id', '=', year.id))
        if term:
            domain.append(('term_id', '=', term.id))
        result = []
        for subject, avg_score, count in self.env['gsms.grade']._read_group(
                domain, ['subject_id'], ['score:avg', '__count']):
            if not subject:
                continue
            result.append({
                'subject_name': subject.name,
                'avg_score': round(avg_score, 2),
                'count': count,
            })
        result.sort(key=lambda r: r['avg_score'])
        return result

    @api.model
    def get_pending_report_cards_aging(self, year_id=None):
        """Tuổi chờ duyệt (bucket <3/3-7/>7 ngày) + thời gian duyệt trung
        bình (mục 16.9.1, Phase 2) — dựa trên submitted_date/approved_date."""
        year = self._resolve_academic_year(year_id)
        now = fields.Datetime.now()
        pending_domain = [('state', '=', 'submitted')]
        if year:
            pending_domain.append(('academic_year_id', '=', year.id))
        buckets = {'under_3d': 0, 'from_3_to_7d': 0, 'over_7d': 0}
        for card in self.env['gsms.report.card'].search(pending_domain):
            if not card.submitted_date:
                buckets['under_3d'] += 1
                continue
            age_days = (now - card.submitted_date).total_seconds() / 86400
            if age_days < 3:
                buckets['under_3d'] += 1
            elif age_days <= 7:
                buckets['from_3_to_7d'] += 1
            else:
                buckets['over_7d'] += 1

        approved_domain = [
            ('state', '=', 'approved'),
            ('submitted_date', '!=', False),
            ('approved_date', '!=', False),
        ]
        if year:
            approved_domain.append(('academic_year_id', '=', year.id))
        approved = self.env['gsms.report.card'].search(approved_domain)
        avg_hours = None
        if approved:
            total_hours = sum(
                (c.approved_date - c.submitted_date).total_seconds() / 3600
                for c in approved
            )
            avg_hours = round(total_hours / len(approved), 1)
        return {'buckets': buckets, 'avg_approval_hours': avg_hours}

    @api.model
    def get_teachers_without_class(self):
        # class_count không store được (compute suông) -> không search()
        # trực tiếp trên field này; lọc bằng Python qua class_teacher_ids
        # (stored), cùng cách get_classes_without_homeroom() đã làm.
        teachers = self.env['gsms.teacher'].search([('active', '=', True)])
        missing = teachers.filtered(lambda t: not t.class_teacher_ids)
        return [{'id': t.id, 'name': t.name} for t in missing]

    @api.model
    def get_grade_entry_rate(self, year_id=None, term_id=None):
        """Tỷ lệ lớp đã nhập đủ điểm mọi môn của khối mình trong kỳ (mục
        16.4 nhóm D, Phase 2) — môn kỳ vọng = gsms.subject cùng level_id
        với lớp; môn đã nhập = subject_id có ít nhất 1 gsms.grade của lớp
        đó trong kỳ đang xét."""
        year = self._resolve_academic_year(year_id)
        term = self.env['gsms.term'].browse(term_id) if term_id else self._get_current_term(year)
        class_domain = [('active', '=', True)]
        if year:
            class_domain.append(('academic_year_id', '=', year.id))
        classes = self.env['gsms.class'].search(class_domain)
        if not classes or not term:
            return {'done': 0, 'total': len(classes), 'pct': None}
        expected_by_level = {}
        for level, count in self.env['gsms.subject']._read_group(
                [('level_id', 'in', classes.mapped('level_id').ids)],
                ['level_id'], ['__count']):
            expected_by_level[level.id] = count
        entered_by_class = {}
        for klass, subject, _cnt in self.env['gsms.grade']._read_group(
                [('class_id', 'in', classes.ids), ('term_id', '=', term.id)],
                ['class_id', 'subject_id'], ['__count']):
            entered_by_class.setdefault(klass.id, set()).add(subject.id)
        done = 0
        for klass in classes:
            expected = expected_by_level.get(klass.level_id.id, 0)
            entered = len(entered_by_class.get(klass.id, set()))
            if expected and entered >= expected:
                done += 1
        total = len(classes)
        return {'done': done, 'total': total, 'pct': round(done / total * 100, 1) if total else None}

    @api.model
    def get_classes_without_homeroom(self, year_id=None):
        year = self._resolve_academic_year(year_id)
        domain = [('active', '=', True)]
        if year:
            domain.append(('academic_year_id', '=', year.id))
        classes = self.env['gsms.class'].search(domain)
        missing = classes.filtered(
            lambda c: not c.class_teacher_ids.filtered(lambda ct: ct.role == 'homeroom')
        )
        return [{'id': c.id, 'name': c.name} for c in missing]

    @api.model
    def get_sacrament_progress(self):
        Sacrament = self.env['gsms.student.sacrament']
        type_selection = dict(Sacrament.fields_get(
            allfields=['sacrament_type'])['sacrament_type']['selection'])
        result = {
            sac_type: {'done': 0, 'not_done': 0, 'unknown': 0}
            for sac_type in type_selection
        }
        for sac_type, state, count in Sacrament._read_group(
                [], ['sacrament_type', 'state'], ['__count']):
            if sac_type in result and state in result[sac_type]:
                result[sac_type][state] = count
        return result

    @api.model
    def get_academic_years(self):
        years = self.env['gsms.academic.year'].search([], order='date_start desc')
        return [{'id': y.id, 'name': y.name, 'is_current': y.is_current} for y in years]

    @api.model
    def get_levels(self):
        levels = self.env['gsms.level'].search([])
        return [{'id': level.id, 'name': level.name} for level in levels]
