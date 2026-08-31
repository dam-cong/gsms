from psycopg2 import IntegrityError

from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import TransactionCase

from .common import GsmsTestMixin


class TestGiaiDoan1Models(TransactionCase, GsmsTestMixin):
    """Giai đoạn 1' — model nghiệp vụ core + RBAC (docs/giai-doan-1-core-admin.md)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._gsms_setup_company()

    def test_level_default_data_shared_across_companies(self):
        level = self.env.ref('gsms_core.level_khai_tam')
        self.assertFalse(level.company_id)

    def test_academic_year_auto_creates_two_terms(self):
        year = self.env['gsms.academic.year'].create({
            'name': '2026-2027 MOD',
            'date_start': '2026-09-01',
            'date_end': '2027-06-30',
        })
        self.assertEqual(len(year.term_ids), 2)
        self.assertEqual(
            sorted(year.term_ids.mapped('name')),
            ['Học kỳ 1', 'Học kỳ 2'],
        )

    def test_academic_year_is_current_unique_per_company(self):
        company = self.env.ref('base.main_company')
        year1 = self.env['gsms.academic.year'].create({
            'name': '2025-2026', 'company_id': company.id,
            'date_start': '2025-09-01', 'date_end': '2026-06-30',
            'is_current': True,
        })
        year2 = self.env['gsms.academic.year'].create({
            'name': '2026-2027 MOD', 'company_id': company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
            'is_current': True,
        })
        self.assertFalse(year1.is_current)
        self.assertTrue(year2.is_current)

    def test_student_auto_generates_mshs_and_sacraments(self):
        student = self.env['gsms.student'].create({'name': 'Nguyen Van A'})
        self.assertTrue(student.mshs)
        self.assertEqual(len(student.sacrament_ids), 3)
        self.assertEqual(
            sorted(student.sacrament_ids.mapped('sacrament_type')),
            ['baptism', 'communion', 'confirmation'],
        )
        self.assertTrue(all(s.state == 'unknown' for s in student.sacrament_ids))

    def test_student_sacrament_unique_per_type(self):
        student = self.env['gsms.student'].create({'name': 'Nguyen Van B'})
        with self.assertRaises(IntegrityError):
            with self.cr.savepoint():
                self.env['gsms.student.sacrament'].create({
                    'student_id': student.id,
                    'sacrament_type': 'baptism',
                })

    def test_class_teacher_role_and_uniqueness(self):
        level = self.env.ref('gsms_core.level_khai_tam')
        year = self.env['gsms.academic.year'].create({
            'name': '2026-2027 MOD',
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        klass = self.env['gsms.class'].create({
            'name': 'Khai Tâm 1', 'level_id': level.id, 'academic_year_id': year.id,
        })
        teacher = self.env['gsms.teacher'].create({'name': 'Cô Lan'})
        self.env['gsms.class.teacher'].create({
            'class_id': klass.id, 'teacher_id': teacher.id, 'role': 'homeroom',
        })
        with self.assertRaises(IntegrityError):
            with self.cr.savepoint():
                self.env['gsms.class.teacher'].create({
                    'class_id': klass.id, 'teacher_id': teacher.id, 'role': 'assistant',
                })

    def test_enrollment_unique_student_class(self):
        level = self.env.ref('gsms_core.level_khai_tam')
        year = self.env['gsms.academic.year'].create({
            'name': '2026-2027 MOD',
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        klass = self.env['gsms.class'].create({
            'name': 'Khai Tâm 1', 'level_id': level.id, 'academic_year_id': year.id,
        })
        student = self.env['gsms.student'].create({'name': 'Nguyen Van C'})
        self.env['gsms.enrollment'].create({
            'student_id': student.id, 'class_id': klass.id,
        })
        with self.assertRaises(IntegrityError):
            with self.cr.savepoint():
                self.env['gsms.enrollment'].create({
                    'student_id': student.id, 'class_id': klass.id,
                })

    def test_user_cannot_be_both_student_and_teacher(self):
        student = self.env['gsms.student'].create({'name': 'Nguyen Van D'})
        teacher = self.env['gsms.teacher'].create({'name': 'Thầy Nam'})
        with self.assertRaises(ValidationError):
            self.env['res.users'].create({
                'name': 'dual_role', 'login': 'dual_role',
                'student_id': student.id, 'teacher_id': teacher.id,
            })

    def test_student_default_state_is_new(self):
        student = self.env['gsms.student'].create({'name': 'Nguyen Van E'})
        self.assertEqual(student.state, 'new')

    def test_student_state_can_be_set_to_any_value(self):
        """Statusbar phải cho phép chuyển tới cả 'dropped'/'transferred_out'
        (không bị statusbar_visible ẩn nút bấm) — xem yêu cầu bổ sung
        2026-08-11."""
        student = self.env['gsms.student'].create({'name': 'Nguyen Van G'})
        for state in ('active', 'graduated', 'dropped', 'transferred_out', 'new'):
            student.state = state
            self.assertEqual(student.state, state)

    def test_student_state_change_is_tracked(self):
        """tracking=True trên state phải ghi lại vào chatter kèm người
        thay đổi — yêu cầu bổ sung 2026-08-11 (biết ai đổi trạng thái)."""
        student = self.env['gsms.student'].create({'name': 'Nguyen Van H'})
        # _track_prepare() đánh dấu "bỏ qua tracking" cho lần ghi đầu tiên
        # sau create() (tránh log noise "None -> giá trị khởi tạo") — phải
        # flush cờ đó trước khi test 1 thay đổi thật sự, đúng hành vi thật
        # của mail.thread (xem odoo/addons/mail/models/mail_thread.py
        # _track_discard()/_track_finalize()).
        self.env.cr.precommit.run()
        message_count_before = len(student.message_ids)
        student.state = 'active'
        # Tracking message được tạo lúc precommit (_track_finalize), không
        # phải ngay trong write() — phải trigger tay trong test transaction.
        self.env.cr.precommit.run()
        tracked_messages = student.message_ids.filtered(
            lambda m: m.tracking_value_ids,
        )
        self.assertTrue(tracked_messages, "State change should create a tracking message")
        tracking_values = tracked_messages[0].tracking_value_ids
        state_tracking = tracking_values.filtered(lambda t: t.field_id.name == 'state')
        self.assertTrue(state_tracking)
        self.assertEqual(tracked_messages[0].author_id, self.env.user.partner_id)
        self.assertGreater(len(student.message_ids), message_count_before)


class TestGiaiDoan1SmartButtons(TransactionCase, GsmsTestMixin):
    """Smart button action_view_* trả về đúng domain (mục 1-2 yêu cầu bổ sung)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._gsms_setup_company()
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 SB',
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        cls.klass = cls.env['gsms.class'].create({
            'name': 'Khai Tâm SB', 'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.teacher = cls.env['gsms.teacher'].create({'name': 'Cô Hoa'})
        cls.env['gsms.class.teacher'].create({
            'class_id': cls.klass.id, 'teacher_id': cls.teacher.id, 'role': 'homeroom',
        })
        cls.student = cls.env['gsms.student'].create({'name': 'Nguyen Van F'})
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student.id, 'class_id': cls.klass.id,
        })
        cls.partner = cls.env['res.partner'].create({
            'name': 'Mẹ của F', 'type': 'parent', 'relationship': 'mother',
        })
        cls.student.guardian_ids = [(4, cls.partner.id)]

    def test_student_smart_buttons(self):
        self.assertEqual(self.student.enrollment_count, 1)
        self.assertEqual(self.student.guardian_count, 1)
        action = self.student.action_view_enrollments()
        self.assertEqual(action['res_model'], 'gsms.enrollment')
        self.assertEqual(action['domain'], [('student_id', '=', self.student.id)])
        action = self.student.action_view_guardians()
        self.assertEqual(action['res_model'], 'res.partner')
        self.assertEqual(action['domain'], [('id', 'in', self.student.guardian_ids.ids)])

    def test_teacher_smart_button(self):
        self.assertEqual(self.teacher.class_count, 1)
        action = self.teacher.action_view_classes()
        self.assertEqual(action['res_model'], 'gsms.class')
        self.assertEqual(action['domain'], [('id', 'in', self.klass.ids)])

    def test_class_smart_buttons(self):
        self.assertEqual(self.klass.student_count, 1)
        self.assertEqual(self.klass.teacher_count, 1)
        action = self.klass.action_view_students()
        self.assertEqual(action['res_model'], 'gsms.student')
        self.assertEqual(action['domain'], [('id', 'in', self.student.ids)])
        action = self.klass.action_view_teachers()
        self.assertEqual(action['res_model'], 'gsms.teacher')
        self.assertEqual(action['domain'], [('id', 'in', self.teacher.ids)])

    def test_academic_year_smart_button(self):
        self.assertEqual(self.year.class_count, 1)
        action = self.year.action_view_classes()
        self.assertEqual(action['res_model'], 'gsms.class')
        self.assertEqual(action['domain'], [('academic_year_id', '=', self.year.id)])


class TestGiaiDoan1Rbac(TransactionCase, GsmsTestMixin):
    """Scope theo vai trò: teacher (lớp được giao), student (hồ sơ mình),
    parent (con em mình) — docs/giai-doan-1-core-admin.md mục 3."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref('base.main_company')
        cls._gsms_setup_company(cls.company)
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2026-2027 RB', 'company_id': cls.company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        cls.class_a = cls.env['gsms.class'].create({
            'name': 'Khai Tâm A', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })
        cls.class_b = cls.env['gsms.class'].create({
            'name': 'Khai Tâm B', 'company_id': cls.company.id,
            'level_id': cls.level.id, 'academic_year_id': cls.year.id,
        })

        group_teacher = cls.env.ref('gsms_core.group_teacher')
        group_student = cls.env.ref('gsms_core.group_student')
        group_parent = cls.env.ref('gsms_core.group_parent')

        cls.teacher_profile = cls.env['gsms.teacher'].create({
            'name': 'Cô Mai', 'company_id': cls.company.id,
        })
        cls.teacher_user = cls.env['res.users'].create({
            'name': 'teacher_a', 'login': 'teacher_a',
            # Không gán base.group_user trực tiếp: group_teacher tự thêm
            # qua implied_ids (từ 2026-08-29 là base.group_user, xem
            # docs/giai-doan-12-teacher-backend-access.md).
            'group_ids': [(6, 0, [group_teacher.id])],
            'teacher_id': cls.teacher_profile.id,
        })
        cls.teacher_profile.user_id = cls.teacher_user.id
        cls.env['gsms.class.teacher'].create({
            'class_id': cls.class_a.id, 'teacher_id': cls.teacher_profile.id,
            'role': 'homeroom',
        })

        cls.student_a = cls.env['gsms.student'].create({
            'name': 'Học sinh A', 'company_id': cls.company.id,
        })
        cls.student_b = cls.env['gsms.student'].create({
            'name': 'Học sinh B', 'company_id': cls.company.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_a.id, 'class_id': cls.class_a.id,
        })
        cls.env['gsms.enrollment'].create({
            'student_id': cls.student_b.id, 'class_id': cls.class_b.id,
        })

        cls.student_user = cls.env['res.users'].create({
            'name': 'student_a_user', 'login': 'student_a_user',
            'group_ids': [(6, 0, [group_student.id])],
            'student_id': cls.student_a.id,
        })

        cls.parent_partner = cls.env['res.partner'].create({
            'name': 'Bố của A', 'type': 'parent',
            'relationship': 'father', 'is_emergency_contact': True,
        })
        cls.student_a.guardian_ids = [(4, cls.parent_partner.id)]
        cls.parent_user = cls.env['res.users'].create({
            'name': 'parent_a_user', 'login': 'parent_a_user',
            'group_ids': [(6, 0, [group_parent.id])],
            'partner_id': cls.parent_partner.id,
        })

    def test_teacher_sees_only_students_of_assigned_class(self):
        found = self.env['gsms.student'].with_user(self.teacher_user).search([
            ('id', 'in', (self.student_a | self.student_b).ids),
        ])
        self.assertIn(self.student_a, found)
        self.assertNotIn(self.student_b, found)

    def test_teacher_sees_only_assigned_class(self):
        found = self.env['gsms.class'].with_user(self.teacher_user).search([
            ('id', 'in', (self.class_a | self.class_b).ids),
        ])
        self.assertIn(self.class_a, found)
        self.assertNotIn(self.class_b, found)

    def test_student_sees_only_own_profile(self):
        found = self.env['gsms.student'].with_user(self.student_user).search([])
        self.assertEqual(found, self.student_a)

    def test_student_cannot_read_other_student(self):
        with self.assertRaises(AccessError):
            self.student_b.with_user(self.student_user).read(['name'])

    def test_parent_sees_only_own_child(self):
        found = self.env['gsms.student'].with_user(self.parent_user).search([])
        self.assertEqual(found, self.student_a)

    def test_parent_cannot_read_other_student(self):
        with self.assertRaises(AccessError):
            self.student_b.with_user(self.parent_user).read(['name'])

    def test_student_parent_get_portal_not_internal_user(self):
        """Student/Parent chỉ dùng Portal (Website Odoo) — implied_ids của
        group_student/group_parent phải tự thêm base.group_portal, KHÔNG
        phải base.group_user (không được vào thẳng Odoo Web Client)."""
        portal = self.env.ref('base.group_portal')
        internal = self.env.ref('base.group_user')
        for user in (self.student_user, self.parent_user):
            self.assertIn(portal, user.all_group_ids)
            self.assertNotIn(internal, user.all_group_ids)

    def test_teacher_gets_internal_user_not_portal(self):
        """Teacher dùng song song Backend + Portal (từ 2026-08-29, xem
        docs/giai-doan-12-teacher-backend-access.md) — implied_ids của
        group_teacher phải tự thêm base.group_user, KHÔNG còn
        base.group_portal."""
        portal = self.env.ref('base.group_portal')
        internal = self.env.ref('base.group_user')
        self.assertIn(internal, self.teacher_user.all_group_ids)
        self.assertNotIn(portal, self.teacher_user.all_group_ids)

    # ---- docs/giai-doan-12-teacher-backend-access.md: quyền ghi mới ----

    def test_teacher_can_write_allowed_fields_on_own_student(self):
        self.student_a.with_user(self.teacher_user).write({
            'address': 'Số 1 Nguyễn Trãi',
            'health_note': 'Dị ứng phấn hoa',
            'special_circumstance_note': 'Hoàn cảnh khó khăn',
        })
        self.assertEqual(self.student_a.address, 'Số 1 Nguyễn Trãi')

    def test_teacher_cannot_write_other_field_on_own_student(self):
        with self.assertRaises(AccessError):
            self.student_a.with_user(self.teacher_user).write({'name': 'Đổi tên'})

    def test_teacher_cannot_write_student_of_other_class(self):
        with self.assertRaises(AccessError):
            self.student_b.with_user(self.teacher_user).write({
                'address': 'Không được phép',
            })

    def test_teacher_can_link_and_unlink_guardian(self):
        new_guardian = self.env['res.partner'].create({
            'name': 'Dì của A', 'type': 'parent', 'relationship': 'other',
        })
        self.student_a.with_user(self.teacher_user).write({
            'guardian_ids': [(4, new_guardian.id)],
        })
        self.assertIn(new_guardian, self.student_a.guardian_ids)
        self.student_a.with_user(self.teacher_user).write({
            'guardian_ids': [(3, new_guardian.id)],
        })
        self.assertNotIn(new_guardian, self.student_a.guardian_ids)

    def test_teacher_can_write_phone_email_of_own_class_guardian(self):
        self.parent_partner.with_user(self.teacher_user).write({
            'phone': '0900000000', 'email': 'guardian@example.com',
        })
        self.assertEqual(self.parent_partner.phone, '0900000000')

    def test_teacher_cannot_write_other_field_on_guardian(self):
        with self.assertRaises(AccessError):
            self.parent_partner.with_user(self.teacher_user).write({
                'name': 'Đổi tên phụ huynh',
            })

    def test_teacher_cannot_write_guardian_of_other_class_student(self):
        other_guardian = self.env['res.partner'].create({
            'name': 'Cha của B', 'type': 'parent', 'relationship': 'father',
        })
        self.student_b.guardian_ids = [(4, other_guardian.id)]
        with self.assertRaises(AccessError):
            other_guardian.with_user(self.teacher_user).write({'phone': '0911111111'})

    def test_teacher_can_read_own_partner(self):
        """ir.rule res.partner chỉ giới hạn WRITE (perm_read=0) — nếu lỡ
        giới hạn cả READ, backend Odoo Web Client sẽ báo AccessError khi
        mở bất kỳ record nào có chatter (cần đọc res.partner của người
        theo dõi/tác giả message, không chỉ chính Teacher)."""
        own_partner = self.teacher_user.partner_id
        own_partner.with_user(self.teacher_user).read(['name'])

    def test_teacher_can_read_unrelated_partner(self):
        """READ res.partner không bị giới hạn theo lớp — teacher là
        Internal User, cần đọc partner bất kỳ trong company để chatter/
        theo dõi/@mention hoạt động bình thường (giống các role quản lý
        khác vốn không bị giới hạn đọc trên model này)."""
        unrelated = self.env['res.partner'].create({'name': 'Người lạ'})
        unrelated.with_user(self.teacher_user).read(['name'])

    def test_teacher_cannot_write_unrelated_partner(self):
        unrelated = self.env['res.partner'].create({'name': 'Người lạ'})
        with self.assertRaises(AccessError):
            unrelated.with_user(self.teacher_user).write({'phone': '0922222222'})

    def test_teacher_facing_admin_menus_are_restricted(self):
        """Teachers/Configuration/Parents không dành cho Teacher (danh sách
        toàn trường/dữ liệu danh mục); Enrollments vẫn mở cho mọi internal
        user như trước."""
        teacher_group = self.env.ref('gsms_core.group_teacher')
        for menu_xmlid in (
            'gsms_core.menu_galilee_teachers',
            'gsms_core.menu_galilee_configuration',
            'gsms_core.menu_galilee_parents',
        ):
            menu = self.env.ref(menu_xmlid)
            self.assertNotIn(
                teacher_group, menu.group_ids,
                "%s should not be visible to Teacher" % menu_xmlid,
            )
        enrollments_menu = self.env.ref('gsms_core.menu_galilee_enrollments')
        self.assertFalse(enrollments_menu.group_ids)

    def test_management_role_keeps_full_write_on_student_and_partner(self):
        """Rule/view mới chỉ gắn group_teacher — không ảnh hưởng role quản lý."""
        self.student_b.write({'name': 'Đổi tên bởi Admin'})
        self.assertEqual(self.student_b.name, 'Đổi tên bởi Admin')
        self.parent_partner.write({'name': 'Đổi tên phụ huynh bởi Admin'})
        self.assertEqual(self.parent_partner.name, 'Đổi tên phụ huynh bởi Admin')


class TestGiaiDoan1MsCodeFormat(TransactionCase):
    """MSHS theo format <Mã công ty><Năm bắt đầu năm học><STT 4 số> —
    docs/giai-doan-1-core-admin.md mục 12."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env['res.company'].create({
            'name': 'School Code Test', 'code': 'gx99',
        })
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2024-2025', 'company_id': cls.company.id,
            'date_start': '2024-09-01', 'date_end': '2025-06-30',
            'is_current': True,
        })

    def _create_student(self, name):
        return self.env['gsms.student'].create({
            'name': name, 'company_id': self.company.id,
        })

    def test_mshs_format_company_year_seq(self):
        # code được chuẩn hóa uppercase khi create ('gx99' -> 'GX99').
        student = self._create_student('Nguyen Van K')
        self.assertEqual(student.mshs, 'GX9920240001')

    def test_mshs_increments(self):
        s1 = self._create_student('A')
        s2 = self._create_student('B')
        self.assertEqual(s1.mshs, 'GX9920240001')
        self.assertEqual(s2.mshs, 'GX9920240002')

    def test_mshs_sequence_resets_for_new_current_year(self):
        year_new = self.env['gsms.academic.year'].create({
            'name': '2025-2026', 'company_id': self.company.id,
            'date_start': '2025-09-01', 'date_end': '2026-06-30',
            'is_current': True,
        })
        s1 = self._create_student('A')
        s2 = self._create_student('B')
        self.assertTrue(year_new.is_current)
        self.assertFalse(self.year.is_current)
        self.assertEqual(s1.mshs, 'GX9920250001')
        self.assertEqual(s2.mshs, 'GX9920250002')

    def test_company_code_normalized_and_unique(self):
        # Mã công ty được chuẩn hóa strip + uppercase khi create.
        c1 = self.env['res.company'].create({
            'name': 'Normalized Co', 'code': '  gx42  ',
        })
        self.assertEqual(c1.code, 'GX42')
        # unique(res.company.code) — models.Constraint, vi phạm ở mức DB.
        with self.assertRaises(IntegrityError):
            with self.cr.savepoint():
                self.env['res.company'].create({'name': 'Dupe', 'code': 'GX42'})
                self.env.flush_all()


class TestGiaiDoan1TeacherClassCodes(TransactionCase):
    """Mã giáo viên (GLV) và lớp học (LOP) — docs/giai-doan-1-core-admin.md mục 13."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env['res.company'].create({
            'name': 'School Code Test 2', 'code': 'GX88',
        })
        cls.level = cls.env.ref('gsms_core.level_khai_tam')
        cls.year = cls.env['gsms.academic.year'].create({
            'name': '2024-2025', 'company_id': cls.company.id,
            'date_start': '2024-09-01', 'date_end': '2025-06-30',
        })

    def test_teacher_code_prefix_glv(self):
        teacher = self.env['gsms.teacher'].create({
            'name': 'Cô Ba', 'company_id': self.company.id,
        })
        self.assertTrue(teacher.ms_gv.startswith('GLV'))

    def test_class_code_format(self):
        klass = self.env['gsms.class'].create({
            'name': 'Khai Tâm K', 'company_id': self.company.id,
            'level_id': self.level.id, 'academic_year_id': self.year.id,
        })
        self.assertEqual(klass.ms_lop, 'GX88.KT.24.01')

    def test_class_code_increments_per_scope(self):
        year2 = self.env['gsms.academic.year'].create({
            'name': '2026-2027', 'company_id': self.company.id,
            'date_start': '2026-09-01', 'date_end': '2027-06-30',
        })
        klass1 = self.env['gsms.class'].create({
            'name': 'Khai Tâm K1', 'company_id': self.company.id,
            'level_id': self.level.id, 'academic_year_id': self.year.id,
        })
        klass2 = self.env['gsms.class'].create({
            'name': 'Khai Tâm K2', 'company_id': self.company.id,
            'level_id': self.level.id, 'academic_year_id': self.year.id,
        })
        klass3 = self.env['gsms.class'].create({
            'name': 'Khai Tâm K3', 'company_id': self.company.id,
            'level_id': self.level.id, 'academic_year_id': year2.id,
        })
        self.assertEqual(klass1.ms_lop, 'GX88.KT.24.01')
        self.assertEqual(klass2.ms_lop, 'GX88.KT.24.02')
        self.assertEqual(klass3.ms_lop, 'GX88.KT.26.01')

    def test_level_code_unique_per_company(self):
        self.env['gsms.level'].create({
            'name': 'Level A', 'code': 'LA', 'company_id': self.company.id,
        })
        with self.assertRaises(IntegrityError):
            with self.cr.savepoint():
                self.env['gsms.level'].create({
                    'name': 'Level B', 'code': 'LA',
                    'company_id': self.company.id,
                })
                self.env.flush_all()

    def test_level_code_reusable_across_companies(self):
        other = self.env['res.company'].create({
            'name': 'School Code Test 3', 'code': 'GX89',
        })
        self.env['gsms.level'].create({
            'name': 'Level X', 'code': 'LX', 'company_id': self.company.id,
        })
        self.env['gsms.level'].create({
            'name': 'Level X 2', 'code': 'LX', 'company_id': other.id,
        })

    def test_class_requires_level_code(self):
        level = self.env['gsms.level'].create({
            'name': 'No Code Level', 'code': 'NC',
            'company_id': self.company.id,
        })
        # Giả lập khối chưa đặt Mã khối (cột NOT NULL nên dùng '' thay NULL).
        self.env.cr.execute(
            "UPDATE gsms_level SET code = '' WHERE id = %s", (level.id,),
        )
        self.env.invalidate_all()
        with self.assertRaises(UserError):
            self.env['gsms.class'].create({
                'name': 'Khai Tâm N', 'company_id': self.company.id,
                'level_id': level.id, 'academic_year_id': self.year.id,
            })

    def test_class_requires_company_code(self):
        company = self.env['res.company'].create({
            'name': 'No Code Co Class', 'code': 'GX90',
        })
        self.env.cr.execute(
            "UPDATE res_company SET code = '' WHERE id = %s", (company.id,),
        )
        self.env.invalidate_all()
        with self.assertRaises(UserError):
            self.env['gsms.class'].create({
                'name': 'Khai Tâm N', 'company_id': company.id,
                'level_id': self.level.id, 'academic_year_id': self.year.id,
            })


class TestGiaiDoan1StudentCodeErrors(TransactionCase):
    """UserError khi thiếu Mã công ty / thiếu năm học hiện tại."""

    def test_student_requires_company_code(self):
        company = self.env['res.company'].create({
            'name': 'No Code Co', 'code': 'TMP',
        })
        # Giả lập công ty chưa nhập Mã công ty (cột NOT NULL nên dùng ''
        # thay NULL).
        self.env.cr.execute(
            "UPDATE res_company SET code = '' WHERE id = %s", (company.id,),
        )
        self.env.invalidate_all()
        with self.assertRaises(UserError):
            self.env['gsms.student'].create({
                'name': 'X', 'company_id': company.id,
            })

    def test_student_requires_current_academic_year(self):
        company = self.env['res.company'].create({
            'name': 'No Year Co', 'code': 'GX77',
        })
        with self.assertRaises(UserError):
            self.env['gsms.student'].create({
                'name': 'X', 'company_id': company.id,
            })
