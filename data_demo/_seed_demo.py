# -*- coding: utf-8 -*-
"""Seed dữ liệu demo cơ bản (năm học/lớp/giáo lý viên/học sinh/ghi danh).

Chạy qua `odoo shell` (dùng `env` có sẵn). Idempotent: mọi bản ghi tạo theo
kiểu get-or-create (tìm theo tên/company), chạy lại nhiều lần được.
"""
company = env['res.company'].browse(1)

year = env['gsms.academic.year'].search([('company_id', '=', company.id)], limit=1)
if not year:
    # Seed chạy được trên DB trống: tự tạo năm học nếu chưa có
    year = env['gsms.academic.year'].create({
        'name': '2026-2027',
        'company_id': company.id,
        'date_start': '2026-09-01',
        'date_end': '2027-05-31',
        'is_current': True,
    })

levels = {lvl.name: lvl for lvl in env['gsms.level'].search([])}

Teacher = env['gsms.teacher']
Class = env['gsms.class']
ClassTeacher = env['gsms.class.teacher']
Student = env['gsms.student']
Enrollment = env['gsms.enrollment']

teacher_names = [
    'Đàm Công Hiến',
    'Trần Thị Lan',
    'Nguyễn Văn Hùng',
    'Lê Thị Hồng',
    'Phạm Văn Khánh',
]
teachers = []
for name in teacher_names:
    teacher = Teacher.search([('name', '=', name), ('company_id', '=', company.id)], limit=1)
    if not teacher:
        teacher = Teacher.create({
            'name': name,
            'company_id': company.id,
        })
    teachers.append(teacher)

teacher_by_name = {t.name: t for t in teachers}

class_defs = [
    ('Khai Tâm 1', 'Khai Tâm', 'Trần Thị Lan'),
    ('Rước Lễ 1', 'Rước Lễ', 'Nguyễn Văn Hùng'),
    ('Bao Đồng 1', 'Bao Đồng', 'Lê Thị Hồng'),
    ('Thêm Sức 1', 'Thêm Sức', 'Đàm Công Hiến'),
    ('Vào Đời 1', 'Vào Đời', 'Phạm Văn Khánh'),
]

classes = {}
for name, level_name, homeroom_name in class_defs:
    klass = Class.search([
        ('name', '=', name), ('academic_year_id', '=', year.id),
    ], limit=1)
    if not klass:
        klass = Class.create({
            'name': name,
            'company_id': company.id,
            'level_id': levels[level_name].id,
            'academic_year_id': year.id,
        })
    homeroom = ClassTeacher.search([
        ('class_id', '=', klass.id),
        ('teacher_id', '=', teacher_by_name[homeroom_name].id),
        ('role', '=', 'homeroom'),
    ], limit=1)
    if not homeroom:
        ClassTeacher.create({
            'class_id': klass.id,
            'teacher_id': teacher_by_name[homeroom_name].id,
            'role': 'homeroom',
        })
    classes[name] = klass

student_defs = [
    # (name, gender, dob) - Khai Tâm 1 (5 hoc sinh)
    ('Nguyễn Văn An', 'male', '2019-03-12'),
    ('Trần Minh Quân', 'male', '2019-07-25'),
    ('Lê Hoàng Nam', 'male', '2019-11-02'),
    ('Phạm Đức Tài', 'male', '2020-01-18'),
    ('Vũ Quốc Bảo', 'male', '2020-04-09'),
    # Rước Lễ 1 (5 hoc sinh)
    ('Nguyễn Thị Mai', 'female', '2017-05-14'),
    ('Trần Ngọc Ánh', 'female', '2017-09-30'),
    ('Lê Thu Hà', 'female', '2018-02-21'),
    ('Phạm Bích Ngọc', 'female', '2018-06-11'),
    ('Vũ Thanh Thảo', 'female', '2018-10-03'),
    # Bao Đồng 1 (5 hoc sinh)
    ('Hoàng Mỹ Linh', 'female', '2016-03-08'),
    ('Đỗ Khánh Vy', 'female', '2016-08-19'),
    ('Ngô Hồng Nhung', 'female', '2016-12-25'),
    ('Đặng Minh Anh', 'female', '2017-01-27'),
    ('Bùi Phương Anh', 'female', '2017-04-16'),
    # Thêm Sức 1 (5 hoc sinh)
    ('Hoàng Trung Hiếu', 'male', '2013-04-06'),
    ('Đỗ Ngọc Sơn', 'male', '2013-09-15'),
    ('Ngô Đình Phúc', 'male', '2014-01-29'),
    ('Đặng Hữu Thịnh', 'male', '2014-06-22'),
    ('Bùi Gia Huy', 'male', '2014-11-08'),
    # Vào Đời 1 (5 hoc sinh)
    ('Phan Bảo Long', 'male', '2011-03-19'),
    ('Trịnh Công Minh', 'male', '2011-08-12'),
    ('Đoàn Quang Vinh', 'male', '2012-01-07'),
    ('Lý Thành Đạt', 'male', '2012-05-30'),
    ('Hồ Quốc Khánh', 'male', '2012-10-21'),
]

students_by_name = {}
for name, gender, dob in student_defs:
    student = Student.search([('name', '=', name), ('company_id', '=', company.id)], limit=1)
    if not student:
        student = Student.create({
            'name': name,
            'company_id': company.id,
            'gender': gender,
            'date_of_birth': dob,
            'state': 'active',
        })
    students_by_name[name] = student

class_student_map = [
    ('Khai Tâm 1', student_defs[0:5]),
    ('Rước Lễ 1', student_defs[5:10]),
    ('Bao Đồng 1', student_defs[10:15]),
    ('Thêm Sức 1', student_defs[15:20]),
    ('Vào Đời 1', student_defs[20:25]),
]

for class_name, names in class_student_map:
    klass = classes[class_name]
    for name in [n[0] for n in names]:
        student = students_by_name[name]
        existing = Enrollment.search([
            ('class_id', '=', klass.id), ('student_id', '=', student.id),
        ], limit=1)
        if existing:
            continue
        Enrollment.create({
            'class_id': klass.id,
            'student_id': student.id,
        })

env.cr.commit()

print('=== DEMO DATA CREATED ===')
print('Companies: %d' % len(env['res.company'].search([])))
print('Teachers: %d' % len(Teacher.search([])))
print('Classes: %d' % len(Class.search([])))
for klass in Class.search([]):
    print('  - %s (level=%s) homeroom=%s students=%d' % (
        klass.name, klass.level_id.name,
        klass.class_teacher_ids.filtered(lambda t: t.role == 'homeroom').teacher_id.name or '-',
        len(klass.enrollment_ids),
    ))
print('Students: %d' % len(Student.search([])))
print('Enrollments: %d' % len(Enrollment.search([])))