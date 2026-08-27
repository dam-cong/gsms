from odoo.exceptions import AccessError
from odoo.tests import TransactionCase

from .common import GsmsTestMixin


class TestIrRuleMultiCompany(TransactionCase, GsmsTestMixin):
    """Item 0.5 (Giai đoạn 0) + mục 3 Giai đoạn 1': verify ir.rule multi-company
    isolation cơ bản trên gsms.student, dùng group_school_admin (rule "own
    company" đơn giản) — scope hẹp hơn của teacher/student/parent được test
    riêng ở test_giai_doan_1_core.py."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a = cls.env['res.company'].create({'name': 'Company A', 'code': 'CMPA'})
        cls.company_b = cls.env['res.company'].create({'name': 'Company B', 'code': 'CMPB'})
        cls._gsms_setup_company(cls.company_a, year_name='2024-2025 A')
        cls._gsms_setup_company(cls.company_b, year_name='2024-2025 B')

        group_school_admin = cls.env.ref('gsms_core.group_school_admin')
        group_super_admin = cls.env.ref('gsms_core.group_super_admin')

        cls.school_admin = cls._create_user('school_admin_a', group_school_admin, cls.company_a)
        cls.super_admin = cls._create_user('super_admin_all', group_super_admin, cls.company_a)
        cls.super_admin.write({
            'company_ids': [(6, 0, cls.company_a.ids + cls.company_b.ids)],
        })

    @classmethod
    def _create_user(cls, login, group, company):
        return cls.env['res.users'].create({
            'name': login,
            'login': login,
            'password': 'test',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id, group.id])],
            'company_id': company.id,
            'company_ids': [(6, 0, [company.id])],
        })

    def _create_student(self, company):
        return self.env['gsms.student'].create({
            'name': 'Student %s' % company.name,
            'company_id': company.id,
        })

    def _env_for(self, user, company):
        return self.env['gsms.student'].with_user(user).with_company(company.id).env

    def test_school_admin_only_sees_own_company(self):
        student_a = self._create_student(self.company_a)
        student_b = self._create_student(self.company_b)
        env = self._env_for(self.school_admin, self.company_a)
        found = env['gsms.student'].search([('id', 'in', (student_a | student_b).ids)])
        self.assertIn(student_a, found)
        self.assertNotIn(student_b, found)

    def test_super_admin_sees_all_companies(self):
        student_a = self._create_student(self.company_a)
        student_b = self._create_student(self.company_b)
        env = self._env_for(self.super_admin, self.company_a)
        found = env['gsms.student'].search([('id', 'in', (student_a | student_b).ids)])
        self.assertIn(student_a, found)
        self.assertIn(student_b, found)

    def test_school_admin_cannot_read_foreign_company_student(self):
        student_b = self._create_student(self.company_b)
        env = self._env_for(self.school_admin, self.company_a)
        with self.assertRaises(AccessError):
            student_b.with_env(env).read(['name'])

    def test_school_admin_cannot_write_foreign_company_student(self):
        student_b = self._create_student(self.company_b)
        env = self._env_for(self.school_admin, self.company_a)
        with self.assertRaises(AccessError):
            student_b.with_env(env).write({'name': 'hacked'})
