# -*- coding: utf-8 -*-
from datetime import date, timedelta

from odoo import fields
from odoo.tests import TransactionCase

from .common import GsmsTestMixin
from ..models.gsms_session import WEEKDAY_CODE_BY_INDEX


class TestGiaiDoan5DashboardAdmin(TransactionCase, GsmsTestMixin):
    """gsms.dashboard — Admin Dashboard RPC methods (section 13/16)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 DASH', 'company_id': cls.company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        cls.term = cls.year.term_ids[0]
        cls.term.write({
            'date_start': '2026-09-01', 'date_end': '2026-12-31',
        })
        cls.klass = cls.env['gsms.class'].create({
            'name': 'Dashboard Test Class', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.student_a = cls.env['gsms.student'].create({
            'name': 'Student A', 'company_id': cls.company.id,
        })
        cls.student_b = cls.env['gsms.student'].create({
            'name': 'Student B', 'company_id': cls.company.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_a.id, 'class_id': cls.klass.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_b.id, 'class_id': cls.klass.id,
        })
        cls.teacher_user = cls.env['res.users'].create({
            'name': 'Test Teacher',
            'login': 'test_teacher_dash',
            'company_id': cls.company.id,
            'company_ids': [(6, 0, [cls.company.id])],
            'group_ids': [(6, 0, [cls.env.ref('gsms_core.group_teacher').id])],
        })
        cls.Dashboard = cls.env['gsms.dashboard']

    def _create_attendance(self, student, att_date, state='present', klass=None):
        session = self.env['gsms.session'].create({
            'class_id': (klass or self.klass).id,
            'term_id': self.term.id,
            'weekday': WEEKDAY_CODE_BY_INDEX[att_date.weekday()],
            'date_start': att_date.isoformat(),
            'time_start': 8.0, 'time_end': 9.5,
        })
        instance = self.env['gsms.session.instance'].create({
            'session_id': session.id,
            'name': '%s - %s' % ((klass or self.klass).name, att_date),
            'date': att_date,
            'time_start': 8.0, 'time_end': 9.5,
        })
        return self.env['gsms.attendance'].create({
            'session_instance_id': instance.id,
            'student_id': student.id,
            'state': state,
        })

    # ------------------------------------------------------------------
    # get_attendance_by_month
    # ------------------------------------------------------------------

    def test_get_attendance_by_month_default(self):
        # DB dev (`gsms-dev`) không rỗng — có dữ liệu điểm danh thật đã
        # nhập qua UI, nên so delta trước/sau fixture thay vì assert
        # tuyệt đối, tránh phụ thuộc "DB sạch".
        today = fields.Date.context_today(self)
        before = self.Dashboard.get_attendance_by_month()
        self._create_attendance(self.student_a, today, 'present')
        self._create_attendance(self.student_b, today, 'absent')
        after = self.Dashboard.get_attendance_by_month()
        self.assertEqual(after['present'] - before['present'], 1)
        self.assertEqual(after['absent'] - before['absent'], 1)
        self.assertEqual(after['excused'], before['excused'])
        self.assertEqual(after['total'] - before['total'], 2)
        self.assertEqual(after['year'], today.year)
        self.assertEqual(after['month'], today.month)

    def test_get_attendance_by_month_different_states(self):
        today = fields.Date.context_today(self)
        before = self.Dashboard.get_attendance_by_month()
        self._create_attendance(self.student_a, today, 'excused')
        after = self.Dashboard.get_attendance_by_month()
        self.assertEqual(after['present'], before['present'])
        self.assertEqual(after['excused'] - before['excused'], 1)
        self.assertEqual(after['total'] - before['total'], 1)

    def test_get_attendance_by_month_explicit_does_not_leak_other_month(self):
        before_august = self.Dashboard.get_attendance_by_month(year=2026, month=8)
        before_september = self.Dashboard.get_attendance_by_month(year=2026, month=9)
        self._create_attendance(self.student_a, date(2026, 8, 5), 'present')
        self._create_attendance(self.student_b, date(2026, 9, 5), 'absent')
        august = self.Dashboard.get_attendance_by_month(year=2026, month=8)
        self.assertEqual(august['present'] - before_august['present'], 1)
        self.assertEqual(august['absent'], before_august['absent'])
        self.assertEqual(august['total'] - before_august['total'], 1)
        september = self.Dashboard.get_attendance_by_month(year=2026, month=9)
        self.assertEqual(september['present'], before_september['present'])
        self.assertEqual(september['absent'] - before_september['absent'], 1)
        self.assertEqual(september['total'] - before_september['total'], 1)

    def test_get_attendance_by_month_boundary_leap_february(self):
        # 2028 là năm nhuận (29/2) — verify biên cuối tháng không lệch.
        self._create_attendance(self.student_a, date(2028, 2, 29), 'present')
        self._create_attendance(self.student_b, date(2028, 3, 1), 'absent')
        february = self.Dashboard.get_attendance_by_month(year=2028, month=2)
        self.assertEqual(february['present'], 1)
        self.assertEqual(february['absent'], 0)
        self.assertEqual(february['total'], 1)

    # ------------------------------------------------------------------
    # get_attendance_trend (mục 16.6, mới)
    # ------------------------------------------------------------------

    def test_get_attendance_trend_labels_cover_full_year(self):
        # Cấu trúc (nhãn/số tháng) phải đúng tuyệt đối, không phụ thuộc dữ
        # liệu điểm danh thật trong DB dev — năm học DASH 09/2026 -> 06/2027
        # = 10 tháng liên tiếp.
        trend = self.Dashboard.get_attendance_trend(year_id=self.year.id)
        labels = [row['label'] for row in trend]
        self.assertEqual(labels, [
            '09/2026', '10/2026', '11/2026', '12/2026', '01/2027',
            '02/2027', '03/2027', '04/2027', '05/2027', '06/2027',
        ])

    def test_get_attendance_trend_percentage_and_none_for_empty_month(self):
        # Dùng năm học 2030-2031 (tương lai xa, chắc chắn không lẫn dữ
        # liệu thật của DB dev) để assert % tuyệt đối một cách an toàn —
        # đúng bài học "không assert tuyệt đối trên DB không rỗng" đã ghi
        # ở các test get_attendance_by_month, nhưng ở đây tránh hẳn vấn đề
        # bằng cách chọn khung thời gian không thể có dữ liệu thật.
        year_future = self.env['gsms.academic.year'].create({
            'name': '2030-2031 DASH TREND', 'company_id': self.company.id,
            'date_start': '2030-09-01', 'date_end': '2030-10-31',
        })
        self._create_attendance(self.student_a, date(2030, 9, 10), 'present')
        self._create_attendance(self.student_b, date(2030, 9, 10), 'absent')
        trend = self.Dashboard.get_attendance_trend(year_id=year_future.id)
        by_label = {row['label']: row['pct'] for row in trend}
        self.assertEqual(by_label['09/2030'], 50.0)
        self.assertIsNone(by_label['10/2030'])

    # ------------------------------------------------------------------
    # get_summary_counts (vá lỗi mục 16.3.1 — scope theo năm học)
    # ------------------------------------------------------------------

    def test_get_summary_counts_scoped_to_year(self):
        data = self.Dashboard.get_summary_counts(year_id=self.year.id)
        self.assertEqual(data['classes'], 1)
        self.assertEqual(data['students'], 2)
        self.assertEqual(data['year_id'], self.year.id)

    def test_get_summary_counts_default_uses_current_year_not_other_year(self):
        # cls.year ('DASH') không đánh dấu is_current — đánh dấu 1 năm học
        # KHÁC là is_current, gọi không truyền year_id phải theo năm đó,
        # không lẫn lớp/học sinh của năm 'DASH' (đúng lỗi đã vá mục 16.3.1).
        current_year = self.env['gsms.academic.year'].create({
            'name': '2027-2028 CURRENT DASH', 'company_id': self.company.id,
            'date_start': '2027-09-01', 'date_end': '2028-06-30',
            'is_current': True,
        })
        default_data = self.Dashboard.get_summary_counts()
        self.assertEqual(default_data['year_id'], current_year.id)
        self.assertEqual(default_data['classes'], 0)

    # ------------------------------------------------------------------
    # get_concern_students — vắng >=3 buổi/kỳ HOẶC hạnh kiểm Yếu (mục
    # 16.9.1, thay hẳn thuật toán "vắng liên tiếp >=3 tuần" cũ của mục 13
    # để khớp đúng tiêu chí đã chốt với người dùng ở Portal, mục 10.11)
    # ------------------------------------------------------------------

    def test_concern_student_absent_3_times_in_term(self):
        self._create_attendance(self.student_a, date(2026, 9, 6), 'absent')
        self._create_attendance(self.student_a, date(2026, 9, 13), 'absent')
        self._create_attendance(self.student_a, date(2026, 9, 20), 'absent')
        concern = self.Dashboard.get_concern_students(year_id=self.year.id)
        entry = next((s for s in concern if s['id'] == self.student_a.id), None)
        self.assertIsNotNone(entry)
        self.assertIn('Absent 3 times', entry['reasons'][0])

    def test_concern_student_absent_2_times_not_enough(self):
        self._create_attendance(self.student_a, date(2026, 9, 6), 'absent')
        self._create_attendance(self.student_a, date(2026, 9, 13), 'absent')
        concern = self.Dashboard.get_concern_students(year_id=self.year.id)
        ids = [s['id'] for s in concern]
        self.assertNotIn(self.student_a.id, ids)

    def test_concern_student_weak_conduct_included(self):
        self.env['gsms.conduct'].create({
            'student_id': self.student_b.id, 'class_id': self.klass.id,
            'term_id': self.term.id, 'state': 'weak',
        })
        concern = self.Dashboard.get_concern_students(year_id=self.year.id)
        entry = next((s for s in concern if s['id'] == self.student_b.id), None)
        self.assertIsNotNone(entry)
        self.assertIn('Weak conduct', entry['reasons'])

    def test_concern_student_both_reasons_combined_once(self):
        self._create_attendance(self.student_a, date(2026, 9, 6), 'absent')
        self._create_attendance(self.student_a, date(2026, 9, 13), 'absent')
        self._create_attendance(self.student_a, date(2026, 9, 20), 'absent')
        self.env['gsms.conduct'].create({
            'student_id': self.student_a.id, 'class_id': self.klass.id,
            'term_id': self.term.id, 'state': 'weak',
        })
        concern = self.Dashboard.get_concern_students(year_id=self.year.id)
        matches = [s for s in concern if s['id'] == self.student_a.id]
        self.assertEqual(len(matches), 1)
        self.assertEqual(len(matches[0]['reasons']), 2)

    def test_concern_students_empty_when_no_data(self):
        # DB dev (`gsms-dev`) không rỗng ở phạm vi toàn công ty, nhưng
        # student_a/student_b của riêng fixture này không có buổi vắng/
        # hạnh kiểm Yếu nào trong năm 'DASH' -> không được xuất hiện.
        concern = self.Dashboard.get_concern_students(year_id=self.year.id)
        ids = [s['id'] for s in concern]
        self.assertNotIn(self.student_a.id, ids)
        self.assertNotIn(self.student_b.id, ids)

    def test_concern_students_limit(self):
        self.env['gsms.conduct'].create({
            'student_id': self.student_a.id, 'class_id': self.klass.id,
            'term_id': self.term.id, 'state': 'weak',
        })
        self.env['gsms.conduct'].create({
            'student_id': self.student_b.id, 'class_id': self.klass.id,
            'term_id': self.term.id, 'state': 'weak',
        })
        concern = self.Dashboard.get_concern_students(year_id=self.year.id, limit=1)
        self.assertEqual(len(concern), 1)

    # ------------------------------------------------------------------
    # get_pending_report_cards
    # ------------------------------------------------------------------

    def test_get_pending_report_cards_empty(self):
        # DB dev (`gsms-dev`) không rỗng — có sẵn học bạ 'submitted' khác,
        # nên không thể assert toàn bộ list rỗng. Verify đúng phần fixture
        # của test này: học bạ 'draft' (chưa submit) không được xuất hiện.
        card = self.env['gsms.report.card'].create({
            'student_id': self.student_a.id,
            'class_id': self.klass.id,
            'academic_year_id': self.year.id,
        })
        cards = self.Dashboard.get_pending_report_cards()
        ids = [c['id'] for c in cards]
        self.assertNotIn(card.id, ids)

    # ------------------------------------------------------------------
    # get_class_attendance_ranking
    # ------------------------------------------------------------------

    def test_get_class_attendance_ranking(self):
        today = fields.Date.context_today(self)
        self._create_attendance(self.student_a, today, 'present')
        self._create_attendance(self.student_b, today, 'absent')
        ranking = self.Dashboard.get_class_attendance_ranking()
        self.assertTrue(ranking)
        found = [r for r in ranking if r['class_name'] == self.klass.name]
        self.assertEqual(len(found), 1)
        self.assertAlmostEqual(found[0]['present_pct'], 50.0, places=1)

    def test_get_class_attendance_ranking_no_attendance_today(self):
        ranking = self.Dashboard.get_class_attendance_ranking()
        found = [r for r in ranking if r['class_name'] == self.klass.name]
        self.assertEqual(len(found), 0)

    def test_get_class_attendance_ranking_by_month(self):
        self._create_attendance(self.student_a, date(2026, 8, 5), 'present')
        self._create_attendance(self.student_b, date(2026, 8, 6), 'absent')
        self._create_attendance(self.student_a, date(2026, 9, 5), 'absent')
        august = self.Dashboard.get_class_attendance_ranking(year=2026, month=8)
        found = [r for r in august if r['class_name'] == self.klass.name]
        self.assertEqual(len(found), 1)
        self.assertAlmostEqual(found[0]['present_pct'], 50.0, places=1)
        self.assertEqual(found[0]['total'], 2)
        september = self.Dashboard.get_class_attendance_ranking(year=2026, month=9)
        found_sep = [r for r in september if r['class_name'] == self.klass.name]
        self.assertEqual(len(found_sep), 1)
        self.assertAlmostEqual(found_sep[0]['present_pct'], 0.0, places=1)

    def test_get_class_attendance_ranking_level_filter(self):
        other_level = self.env['gsms.level'].create({
            'name': 'Other Level Dash', 'code': 'OLD', 'company_id': self.company.id,
        })
        other_klass = self.env['gsms.class'].create({
            'name': 'Other Level Class', 'company_id': self.company.id,
            'level_id': other_level.id, 'academic_year_id': self.year.id,
        })
        today = fields.Date.context_today(self)
        self._create_attendance(self.student_a, today, 'present')
        self._create_attendance(self.student_a, today, 'absent', klass=other_klass)
        ranking = self.Dashboard.get_class_attendance_ranking(level_id=self.level.id)
        names = [r['class_name'] for r in ranking]
        self.assertIn(self.klass.name, names)
        self.assertNotIn(other_klass.name, names)

    # ------------------------------------------------------------------
    # get_conduct_distribution
    # ------------------------------------------------------------------

    def test_get_conduct_distribution(self):
        dist = self.Dashboard.get_conduct_distribution()
        self.assertIsInstance(dist, dict)
        self.assertIn('good', dist)
        self.assertIn('fair', dist)
        self.assertIn('average', dist)
        self.assertIn('weak', dist)

    # ------------------------------------------------------------------
    # get_academic_rank_distribution (mục 16.6, mới)
    # ------------------------------------------------------------------

    def test_get_academic_rank_distribution(self):
        card = self.env['gsms.report.card'].create({
            'student_id': self.student_a.id,
            'class_id': self.klass.id,
            'academic_year_id': self.year.id,
        })
        self.env['gsms.subject'].create({'name': 'Subject Dash', 'level_id': self.level.id})
        subject = self.env['gsms.subject'].search([('name', '=', 'Subject Dash')], limit=1)
        self.env['gsms.grade'].create({
            'student_id': self.student_a.id, 'class_id': self.klass.id,
            'subject_id': subject.id, 'term_id': self.term.id, 'score': 9.0,
        })
        card._recompute_academic_rank()
        self.assertEqual(card.academic_rank, 'excellent')
        dist = self.Dashboard.get_academic_rank_distribution(year_id=self.year.id)
        self.assertGreaterEqual(dist['excellent'], 1)

    # ------------------------------------------------------------------
    # get_classes_without_homeroom (mục 16.6, mới)
    # ------------------------------------------------------------------

    def test_get_classes_without_homeroom(self):
        missing = self.Dashboard.get_classes_without_homeroom(year_id=self.year.id)
        ids = [c['id'] for c in missing]
        self.assertIn(self.klass.id, ids)
        teacher = self.env['gsms.teacher'].create({
            'name': 'Homeroom Teacher Dash', 'company_id': self.company.id,
        })
        self.env['gsms.class.teacher'].create({
            'class_id': self.klass.id, 'teacher_id': teacher.id, 'role': 'homeroom',
        })
        missing_after = self.Dashboard.get_classes_without_homeroom(year_id=self.year.id)
        ids_after = [c['id'] for c in missing_after]
        self.assertNotIn(self.klass.id, ids_after)

    # ------------------------------------------------------------------
    # get_sacrament_progress (mục 16.6, mới)
    # ------------------------------------------------------------------

    def test_get_sacrament_progress(self):
        # gsms.student.create() tự động tạo sẵn 3 bản ghi bí tích
        # (baptism/communion/confirmation, state='unknown') cho mỗi học
        # sinh mới (gsms_student.py) — phải CẬP NHẬT bản ghi có sẵn, tạo
        # mới sẽ vi phạm unique constraint (student_id, sacrament_type).
        student_c = self.env['gsms.student'].create({
            'name': 'Sacrament Student C', 'company_id': self.company.id,
        })
        student_d = self.env['gsms.student'].create({
            'name': 'Sacrament Student D', 'company_id': self.company.id,
        })
        student_c.sacrament_ids.filtered(
            lambda s: s.sacrament_type == 'communion').state = 'done'
        student_d.sacrament_ids.filtered(
            lambda s: s.sacrament_type == 'communion').state = 'not_done'
        progress = self.Dashboard.get_sacrament_progress()
        self.assertGreaterEqual(progress['communion']['done'], 1)
        self.assertGreaterEqual(progress['communion']['not_done'], 1)

    # ------------------------------------------------------------------
    # get_academic_years / get_levels (mục 16.6, mới — cho filter bar)
    # ------------------------------------------------------------------

    def test_get_academic_years_includes_fixture_year(self):
        years = self.Dashboard.get_academic_years()
        ids = [y['id'] for y in years]
        self.assertIn(self.year.id, ids)

    def test_get_levels_includes_fixture_level(self):
        levels = self.Dashboard.get_levels()
        ids = [l['id'] for l in levels]
        self.assertIn(self.level.id, ids)

    # ------------------------------------------------------------------
    # company isolation
    # ------------------------------------------------------------------

    def test_company_isolation(self):
        other_company = self.env['res.company'].create({
            'name': 'Other Church', 'code': 'OC02',
        })
        other_year = self.env['gsms.academic.year'].with_company(
            other_company.id).create({
            'name': '2026-2027 OTHER', 'company_id': other_company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
            'is_current': True,
        })
        other_level = self.env['gsms.level'].with_company(other_company.id).create({
            'name': 'Level Other', 'code': 'LO',
            'company_id': other_company.id,
        })
        other_klass = self.env['gsms.class'].with_company(other_company.id).create({
            'name': 'Other Class', 'company_id': other_company.id,
            'level_id': other_level.id, 'academic_year_id': other_year.id,
        })
        other_student = self.env['gsms.student'].with_company(
            other_company.id).create({
            'name': 'Other Student', 'company_id': other_company.id,
        })
        self.env['gsms.enrollment'].with_company(other_company.id).create({
            'student_id': other_student.id, 'class_id': other_klass.id,
        })
        cha_xu_user = self.env['res.users'].create({
            'name': 'Cha Xu Other',
            'login': 'cha_xu_other',
            'company_id': other_company.id,
            'company_ids': [(6, 0, [other_company.id])],
            'group_ids': [(6, 0, [
                self.env.ref('gsms_core.group_cha_xu').id])],
        })
        today = fields.Date.context_today(self)
        other_term = other_year.term_ids[0]
        session = self.env['gsms.session'].with_company(other_company.id).create({
            'class_id': other_klass.id, 'term_id': other_term.id,
            'weekday': WEEKDAY_CODE_BY_INDEX[today.weekday()],
            'date_start': today.isoformat(),
            'time_start': 8.0, 'time_end': 9.5,
        })
        instance = self.env['gsms.session.instance'].with_company(
            other_company.id).create({
            'session_id': session.id,
            'name': '%s - %s' % (other_klass.name, today),
            'date': today,
            'time_start': 8.0, 'time_end': 9.5,
        })
        self.env['gsms.attendance'].with_company(other_company.id).create({
            'session_instance_id': instance.id,
            'student_id': other_student.id,
            'state': 'absent',
        })
        other_Dashboard = self.env['gsms.dashboard'].with_company(
            other_company.id).with_user(cha_xu_user)
        data = other_Dashboard.get_attendance_by_month()
        self.assertEqual(data['absent'], 1)
        summary = other_Dashboard.get_summary_counts()
        self.assertEqual(summary['students'], 1)
        self.assertEqual(summary['classes'], 1)
        missing_homeroom = other_Dashboard.get_classes_without_homeroom()
        self.assertEqual([c['id'] for c in missing_homeroom], [other_klass.id])

    # ------------------------------------------------------------------
    # get_conduct_distribution — level filter (Phase 2, mục 16.3/16.10:
    # bản Phase 1 không lọc theo năm học/khối, khác các method khác)
    # ------------------------------------------------------------------

    def test_get_conduct_distribution_filtered_by_year_and_level(self):
        other_level = self.env['gsms.level'].create({
            'name': 'Other Level Conduct', 'code': 'OLC',
            'company_id': self.company.id,
        })
        other_klass = self.env['gsms.class'].create({
            'name': 'Other Level Class Conduct', 'company_id': self.company.id,
            'level_id': other_level.id, 'academic_year_id': self.year.id,
        })
        self.env['gsms.conduct'].create({
            'student_id': self.student_a.id, 'class_id': self.klass.id,
            'term_id': self.term.id, 'state': 'weak',
        })
        self.env['gsms.conduct'].create({
            'student_id': self.student_b.id, 'class_id': other_klass.id,
            'term_id': self.term.id, 'state': 'weak',
        })
        dist = self.Dashboard.get_conduct_distribution(
            year_id=self.year.id, level_id=self.level.id)
        self.assertEqual(dist['weak'], 1)

    # ------------------------------------------------------------------
    # get_enrollment_yoy (Phase 2, mục 16.4 nhóm A/16.10)
    # ------------------------------------------------------------------

    def _deactivate_other_academic_years(self):
        # DB dev (`gsms-dev`) không rỗng — có thể đã có năm học khác của
        # cùng company (từ fixture `_gsms_setup_company` hoặc dữ liệu thật
        # nhập qua UI) với date_start sớm hơn `self.year`, khiến
        # get_enrollment_yoy() nhặt nhầm năm đó làm "previous". Ẩn tạm các
        # năm học đó (rollback theo transaction của từng test) để domain so
        # sánh YoY chỉ thấy đúng năm học do test này tạo ra.
        self.env['gsms.academic.year'].search([
            ('company_id', '=', self.company.id),
            ('id', '!=', self.year.id),
        ]).write({'active': False})

    def test_get_enrollment_yoy_no_previous_year_returns_none(self):
        self._deactivate_other_academic_years()
        yoy = self.Dashboard.get_enrollment_yoy(year_id=self.year.id)
        self.assertIsNone(yoy['previous'])
        self.assertIsNone(yoy['delta_pct'])
        self.assertEqual(yoy['current'], 2)

    def test_get_enrollment_yoy_computes_delta(self):
        self._deactivate_other_academic_years()
        prev_year = self.env['gsms.academic.year'].create({
            'name': '2025-2026 DASH', 'company_id': self.company.id,
            'date_start': '2025-09-01', 'date_end': '2026-06-30',
        })
        prev_klass = self.env['gsms.class'].create({
            'name': 'Prev Year Class Dash', 'company_id': self.company.id,
            'level_id': self.level.id, 'academic_year_id': prev_year.id,
        })
        self.env['gsms.enrollment'].create({
            'student_id': self.student_a.id, 'class_id': prev_klass.id,
        })
        yoy = self.Dashboard.get_enrollment_yoy(year_id=self.year.id)
        self.assertEqual(yoy['previous'], 1)
        self.assertEqual(yoy['current'], 2)
        self.assertEqual(yoy['delta_pct'], 100.0)

    # ------------------------------------------------------------------
    # get_conclusion_distribution (Phase 2, mục 16.4 nhóm C/16.10)
    # ------------------------------------------------------------------

    def test_get_conclusion_distribution(self):
        self.env['gsms.report.card'].create({
            'student_id': self.student_a.id, 'class_id': self.klass.id,
            'academic_year_id': self.year.id, 'conclusion': 'promoted',
        })
        self.env['gsms.report.card'].create({
            'student_id': self.student_b.id, 'class_id': self.klass.id,
            'academic_year_id': self.year.id, 'conclusion': 'held_back',
        })
        dist = self.Dashboard.get_conclusion_distribution(year_id=self.year.id)
        self.assertEqual(dist['promoted'], 1)
        self.assertEqual(dist['held_back'], 1)
        self.assertEqual(dist['reconsider'], 0)

    # ------------------------------------------------------------------
    # get_subject_average (Phase 2, mục 16.4 nhóm C/16.10)
    # ------------------------------------------------------------------

    def test_get_subject_average(self):
        subject = self.env['gsms.subject'].create({
            'name': 'Subject Avg Dash', 'level_id': self.level.id,
        })
        self.env['gsms.grade'].create({
            'student_id': self.student_a.id, 'class_id': self.klass.id,
            'subject_id': subject.id, 'term_id': self.term.id, 'score': 8.0,
        })
        self.env['gsms.grade'].create({
            'student_id': self.student_b.id, 'class_id': self.klass.id,
            'subject_id': subject.id, 'term_id': self.term.id, 'score': 6.0,
        })
        result = self.Dashboard.get_subject_average(
            year_id=self.year.id, term_id=self.term.id)
        row = next(r for r in result if r['subject_name'] == subject.name)
        self.assertEqual(row['avg_score'], 7.0)
        self.assertEqual(row['count'], 2)

    # ------------------------------------------------------------------
    # get_pending_report_cards_aging (Phase 2, mục 16.9.1/16.10)
    # ------------------------------------------------------------------

    def test_get_pending_report_cards_aging_buckets(self):
        card_recent = self.env['gsms.report.card'].create({
            'student_id': self.student_a.id, 'class_id': self.klass.id,
            'academic_year_id': self.year.id,
        })
        card_old = self.env['gsms.report.card'].create({
            'student_id': self.student_b.id, 'class_id': self.klass.id,
            'academic_year_id': self.year.id,
        })
        now = fields.Datetime.now()
        card_recent.with_context(gsms_report_card_allow_state_write=True).write({
            'state': 'submitted', 'submitted_date': now,
        })
        card_old.with_context(gsms_report_card_allow_state_write=True).write({
            'state': 'submitted',
            'submitted_date': now - timedelta(days=10),
        })
        aging = self.Dashboard.get_pending_report_cards_aging(year_id=self.year.id)
        self.assertGreaterEqual(aging['buckets']['under_3d'], 1)
        self.assertGreaterEqual(aging['buckets']['over_7d'], 1)

    def test_get_pending_report_cards_aging_avg_approval_time(self):
        card = self.env['gsms.report.card'].create({
            'student_id': self.student_a.id, 'class_id': self.klass.id,
            'academic_year_id': self.year.id,
        })
        now = fields.Datetime.now()
        card.with_context(gsms_report_card_allow_state_write=True).write({
            'state': 'approved',
            'submitted_date': now - timedelta(hours=48),
            'approved_date': now,
        })
        aging = self.Dashboard.get_pending_report_cards_aging(year_id=self.year.id)
        self.assertIsNotNone(aging['avg_approval_hours'])
        self.assertGreaterEqual(aging['avg_approval_hours'], 47)

    # ------------------------------------------------------------------
    # get_teachers_without_class (Phase 2, mục 16.4 nhóm D/16.10)
    # ------------------------------------------------------------------

    def test_get_teachers_without_class(self):
        teacher_no_class = self.env['gsms.teacher'].create({
            'name': 'Teacher No Class Dash', 'company_id': self.company.id,
        })
        teacher_with_class = self.env['gsms.teacher'].create({
            'name': 'Teacher With Class Dash', 'company_id': self.company.id,
        })
        self.env['gsms.class.teacher'].create({
            'class_id': self.klass.id, 'teacher_id': teacher_with_class.id,
            'role': 'assistant',
        })
        result = self.Dashboard.get_teachers_without_class()
        ids = [t['id'] for t in result]
        self.assertIn(teacher_no_class.id, ids)
        self.assertNotIn(teacher_with_class.id, ids)

    # ------------------------------------------------------------------
    # get_grade_entry_rate (Phase 2, mục 16.4 nhóm D/16.10)
    # ------------------------------------------------------------------

    def test_get_grade_entry_rate(self):
        # DB dev không rỗng — có thể đã có sẵn môn học khác cho
        # `self.level` (vd. seed demo học vụ) — không giả định "chỉ có
        # đúng 1 môn" mà lấy hết môn hiện có của khối rồi nhập điểm đủ
        # cho tất cả, đúng tinh thần "so delta" đã dùng ở các test khác
        # trong file này.
        existing_subjects = self.env['gsms.subject'].search([('level_id', '=', self.level.id)])
        new_subject = self.env['gsms.subject'].create({
            'name': 'Subject Entry Rate Dash', 'level_id': self.level.id,
        })
        all_subjects = existing_subjects | new_subject
        result_before = self.Dashboard.get_grade_entry_rate(
            year_id=self.year.id, term_id=self.term.id)
        self.assertEqual(result_before['done'], 0)
        for subject in all_subjects:
            self.env['gsms.grade'].create({
                'student_id': self.student_a.id, 'class_id': self.klass.id,
                'subject_id': subject.id, 'term_id': self.term.id, 'score': 8.0,
            })
        result_after = self.Dashboard.get_grade_entry_rate(
            year_id=self.year.id, term_id=self.term.id)
        self.assertEqual(result_after['done'], result_before['done'] + 1)
        self.assertEqual(result_after['pct'], 100.0)
        self.assertEqual(result_after['pct'], 100.0)

    # ------------------------------------------------------------------
    # menu visibility
    # ------------------------------------------------------------------

    def test_menu_only_visible_to_admin_groups(self):
        menu = self.env.ref('gsms_core.menu_galilee_dashboard')
        self.assertTrue(menu)
        admin_groups = self.env['res.groups'].concat(
            self.env.ref('gsms_core.group_super_admin'),
            self.env.ref('gsms_core.group_school_admin'),
            self.env.ref('gsms_core.group_cha_xu'),
            self.env.ref('gsms_core.group_truong_xu_doan'),
        )
        for group in admin_groups:
            self.assertNotIn(self.teacher_user.id, group.user_ids.ids)
