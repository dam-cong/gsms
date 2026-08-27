from odoo.tests import TransactionCase

from .common import GsmsTestMixin


class TestGsmsStudent(TransactionCase, GsmsTestMixin):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._gsms_setup_company()

    def test_create_read_student(self):
        student = self.env['gsms.student'].create({'name': 'Test Student'})
        self.assertTrue(student.name)
        self.assertTrue(student.company_id)
        self.assertIn(student, self.env['gsms.student'].search([]))

    def test_unlink_student(self):
        student = self.env['gsms.student'].create({'name': 'To Delete'})
        student.unlink()
        self.assertFalse(self.env['gsms.student'].search([('id', '=', student.id)]))


class TestGsmsTeacher(TransactionCase):
    """gsms.teacher.user_id <-> res.users.teacher_id không phải related/
    inverse — phải đồng bộ tay, xem gsms_teacher.py._sync_user_teacher_id."""

    def test_create_with_user_id_syncs_reverse_link(self):
        user = self.env['res.users'].create({'name': 'U1', 'login': 'sync_u1'})
        teacher = self.env['gsms.teacher'].create({'name': 'T1', 'user_id': user.id})
        self.assertEqual(user.teacher_id, teacher)

    def test_write_user_id_syncs_reverse_link(self):
        user = self.env['res.users'].create({'name': 'U2', 'login': 'sync_u2'})
        teacher = self.env['gsms.teacher'].create({'name': 'T2'})
        teacher.write({'user_id': user.id})
        self.assertEqual(user.teacher_id, teacher)

    def test_reassigning_user_id_clears_old_users_reverse_link(self):
        user_a = self.env['res.users'].create({'name': 'U3', 'login': 'sync_u3'})
        user_b = self.env['res.users'].create({'name': 'U4', 'login': 'sync_u4'})
        teacher = self.env['gsms.teacher'].create({'name': 'T3', 'user_id': user_a.id})
        self.assertEqual(user_a.teacher_id, teacher)
        teacher.write({'user_id': user_b.id})
        self.assertEqual(user_b.teacher_id, teacher)
        self.assertFalse(user_a.teacher_id)
