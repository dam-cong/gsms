# -*- coding: utf-8 -*-
"""Seed tài khoản demo theo role cho GSMS (chạy qua `odoo shell`).

Dữ liệu nghiệp vụ (giáo xứ/lớp/học sinh...) đã có sẵn từ `_seed_demo.py`
hoặc seed tay; script này chỉ bổ sung phần còn thiếu của bộ demo:

- Guardian (res.partner type=parent) cho các học sinh dùng demo Parent.
- Tài khoản `res.users` cho đủ 7 role:
  Admin (Odoo Web Client): admin (Super Admin), admin_school,
  cha_xu, truong_xu_doan.
  Portal (Website): 5 giáo lý viên chủ nhiệm, 2 học sinh, 2 phụ huynh.

Mật khẩu demo dùng chung: demo12345 (admin giữ mặc định: admin).
Thông tin tài khoản đầy đủ ghi ở docs/account-demo.md.

Idempotent: chạy lại được nhiều lần (tìm theo login, tạo mới nếu chưa có,
set lại mật khẩu cho đồng bộ nếu đã có).
"""
company = env['res.company'].browse(1)

DEMO_PASSWORD = 'demo12345'


def get_group(xml_id):
    return env.ref('gsms_core.%s' % xml_id).id


def get_or_create_user(login, name, groups, **extra):
    user = env['res.users'].search([('login', '=', login)], limit=1)
    vals = {
        'name': name,
        'login': login,
        'password': DEMO_PASSWORD,
        'group_ids': [(6, 0, groups)],
    }
    vals.update(extra)
    if user:
        user.write({key: value for key, value in vals.items()
                    if key not in ('login', 'password')})
        user.password = DEMO_PASSWORD
        return user
    return env['res.users'].create(vals)


# === Admin roles (internal user, vào thẳng Odoo Web Client) ===
get_or_create_user('admin_school', 'Admin Trường (School Admin)',
                   [get_group('group_school_admin')])
get_or_create_user('cha_xu', 'Cha Xứ (Parish Priest)',
                   [get_group('group_cha_xu')])
get_or_create_user('truong_xu_doan', 'Trưởng Xứ Đoàn (Youth Group Leader)',
                   [get_group('group_truong_xu_doan')])

# === Teacher roles (portal) — mỗi lớp có 1 giáo lý viên chủ nhiệm ===
teacher_accounts = [
    ('giaovien', 'Đàm Công Hiến'),          # Thêm Sức 1 (đã tồn tại, set lại mật khẩu)
    ('giaovien_khaitam', 'Trần Thị Lan'),   # Khai Tâm 1
    ('giaovien_ruocle', 'Nguyễn Văn Hùng'),  # Rước Lễ 1
    ('giaovien_baodong', 'Lê Thị Hồng'),    # Bao Đồng 1
    ('giaovien_vaodoi', 'Phạm Văn Khánh'),  # Vào Đời 1
]
for login, teacher_name in teacher_accounts:
    teacher = env['gsms.teacher'].search([('name', '=', teacher_name)], limit=1)
    if not teacher:
        print('SKIP: teacher %s not found' % teacher_name)
        continue
    user = get_or_create_user(login, teacher_name, [get_group('group_teacher')])
    teacher.user_id = user.id

# === Student roles (portal) ===
student_accounts = [
    ('hocsinh_an', 'Nguyễn Văn An'),    # Khai Tâm 1
    ('hocsinh_mai', 'Nguyễn Thị Mai'),  # Rước Lễ 1
]
for login, student_name in student_accounts:
    student = env['gsms.student'].search([('name', '=', student_name)], limit=1)
    if not student:
        print('SKIP: student %s not found' % student_name)
        continue
    user = get_or_create_user(login, student_name, [get_group('group_student')])
    user.student_id = student.id

# === Parent roles (portal) — tạo guardian rồi gán làm người giám hộ ===
# student_names là list để hỗ trợ phụ huynh có nhiều con (child switcher
# Giai đoạn 10) — phuhuynh_2con dùng 2 con khác lớp để verify đổi lớp/
# lịch/điểm đúng khi switch.
parent_accounts = [
    ('phuhuynh_an', 'Nguyễn Văn Hòa', ['Nguyễn Văn An'], 'father'),
    ('phuhuynh_mai', 'Nguyễn Thị Hà', ['Nguyễn Thị Mai'], 'mother'),
    ('phuhuynh_2con', 'Trần Văn Bình', ['Trần Minh Quân', 'Trần Ngọc Ánh'], 'father'),
]
for login, parent_name, student_names, relationship in parent_accounts:
    students = env['gsms.student'].search([('name', 'in', student_names)])
    if len(students) != len(student_names):
        print('SKIP: parent %s - some students not found among %s' % (login, student_names))
        continue
    guardian = env['res.partner'].search([
        ('name', '=', parent_name), ('type', '=', 'parent'),
    ], limit=1)
    if not guardian:
        guardian = env['res.partner'].create({
            'name': parent_name,
            'type': 'parent',
            'relationship': relationship,
            'is_emergency_contact': True,
        })
    guardian.gsms_student_ids = [(4, student.id) for student in students]
    for student in students:
        if guardian.id not in student.guardian_ids.ids:
            student.guardian_ids = [(4, guardian.id)]
    get_or_create_user(login, parent_name, [get_group('group_parent')],
                       partner_id=guardian.id)

# Reset mật khẩu admin về mặc định để trùng với docs/account-demo.md
admin = env['res.users'].search([('login', '=', 'admin')], limit=1)
if admin:
    admin.password = 'admin'

env.cr.commit()

print('=== DEMO ACCOUNTS READY ===')
for user in env['res.users'].search([
    ('login', 'in', [
        'admin', 'admin_school', 'cha_xu', 'truong_xu_doan',
        'giaovien', 'giaovien_khaitam', 'giaovien_ruocle',
        'giaovien_baodong', 'giaovien_vaodoi',
        'hocsinh_an', 'hocsinh_mai', 'phuhuynh_an', 'phuhuynh_mai', 'phuhuynh_2con',
    ]),
], order='login'):
    print('%s | %s | student=%s | teacher=%s' % (
        user.login, user.name, user.student_id.name or '-',
        user.teacher_id.name or '-'))
