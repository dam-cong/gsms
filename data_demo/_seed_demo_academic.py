# -*- coding: utf-8 -*-
"""Seed dữ liệu học vụ đầy đủ (điểm danh/điểm/hạnh kiểm/học bạ/bí tích)
cho năm học hiện tại, để Dashboard Admin + Portal có số liệu thật thay vì
trống/placeholder. Chạy sau `_seed_demo.py` (cần sẵn năm học/lớp/học
sinh/giáo lý viên). Idempotent một phần: bỏ qua nếu subject/session đã
tồn tại cho lớp, nhưng KHÔNG kiểm tra lại toàn bộ - chỉ chạy 1 lần trên
DB dev vừa seed cơ bản.
"""
import random
from datetime import timedelta

from odoo import fields

random.seed(42)

company = env['res.company'].browse(1)
year = env['gsms.academic.year'].search([('company_id', '=', company.id)], limit=1)
term1, term2 = year.term_ids[0], year.term_ids[1]
term1.write({'date_start': '2026-09-01', 'date_end': '2027-01-31'})
term2.write({'date_start': '2027-02-01', 'date_end': '2027-05-31'})

Level = env['gsms.level']
Subject = env['gsms.subject']
Class = env['gsms.class']
Teacher = env['gsms.teacher']
ClassTeacher = env['gsms.class.teacher']
Student = env['gsms.student']
Enrollment = env['gsms.enrollment']
Session = env['gsms.session']
Grade = env['gsms.grade']
Conduct = env['gsms.conduct']
ReportCard = env['gsms.report.card']

# === 1. Subjects (2 môn / khối) ===
subject_defs = {
    'Khai Tâm': ['Giáo lý Khai Tâm', 'Kinh nguyện căn bản'],
    'Rước Lễ': ['Giáo lý Rước Lễ', 'Kinh Thánh Cựu Ước'],
    'Bao Đồng': ['Giáo lý Bao Đồng', 'Kinh Thánh Tân Ước'],
    'Thêm Sức': ['Giáo lý Thêm Sức', 'Đời sống Đức Tin'],
    'Vào Đời': ['Giáo lý Vào Đời', 'Kỹ năng sống Đức Tin'],
}
subjects_by_level = {}
for level_name, names in subject_defs.items():
    level = Level.search([('name', '=', level_name)], limit=1)
    subjects_by_level[level.id] = []
    for name in names:
        subj = Subject.search([('name', '=', name), ('level_id', '=', level.id)], limit=1)
        if not subj:
            subj = Subject.create({'name': name, 'level_id': level.id})
        subjects_by_level[level.id].append(subj)

# === 2. Thêm 1 lớp thiếu GLV chủ nhiệm + 1 GLV chưa được phân lớp
#         (demo cảnh báo vận hành trên Dashboard) ===
level_khai_tam = Level.search([('name', '=', 'Khai Tâm')], limit=1)
extra_class = Class.search([('name', '=', 'Khai Tâm 2')], limit=1)
if not extra_class:
    extra_class = Class.create({
        'name': 'Khai Tâm 2', 'company_id': company.id,
        'level_id': level_khai_tam.id, 'academic_year_id': year.id,
    })
extra_students = Student.search([('name', 'like', 'Demo KT2%')])
if not extra_students:
    extra_students = Student.create([{
        'name': 'Demo KT2 Học sinh %d' % i, 'company_id': company.id,
        'gender': 'male', 'date_of_birth': '2019-06-01', 'state': 'active',
    } for i in range(1, 4)])
    Enrollment.create([{
        'class_id': extra_class.id, 'student_id': s.id,
    } for s in extra_students])

idle_teacher = Teacher.search([('name', '=', 'Demo GLV Chưa Phân Lớp')], limit=1)
if not idle_teacher:
    idle_teacher = Teacher.create({
        'name': 'Demo GLV Chưa Phân Lớp', 'company_id': company.id,
    })

# === 3. Sessions (Chủ nhật 08:00-09:30) + sinh session instance/điểm danh ===
classes = Class.search([('academic_year_id', '=', year.id)])
for klass in classes:
    for term in (term1, term2):
        existing = Session.search([
            ('class_id', '=', klass.id), ('term_id', '=', term.id),
        ], limit=1)
        if existing:
            session = existing
        else:
            session = Session.create({
                'class_id': klass.id, 'term_id': term.id,
                'weekday': 'sun', 'time_start': 8.0, 'time_end': 9.5,
                'date_start': term.date_start,
            })
        session.action_generate_instances()

# === 4. Ngẫu nhiên hoá trạng thái điểm danh (mặc định toàn bộ 'present') ===
STATE_WEIGHTS = [('present', 78), ('absent', 12), ('late', 6), ('excused', 4)]
states, weights = zip(*STATE_WEIGHTS)
all_attendance = env['gsms.attendance'].search([('class_id', 'in', classes.ids)])
for att in all_attendance:
    att.state = random.choices(states, weights=weights, k=1)[0]

# === 5. Điểm (grade) — mỗi học sinh x môn của khối x kỳ ===
for klass in classes:
    subjects = subjects_by_level.get(klass.level_id.id, [])
    for enrollment in klass.enrollment_ids:
        student = enrollment.student_id
        for term in (term1, term2):
            for subject in subjects:
                if Grade.search([
                    ('student_id', '=', student.id), ('class_id', '=', klass.id),
                    ('subject_id', '=', subject.id), ('term_id', '=', term.id),
                ], limit=1):
                    continue
                score = round(min(10, max(2, random.gauss(7.2, 1.6))), 1)
                Grade.create({
                    'student_id': student.id, 'class_id': klass.id,
                    'subject_id': subject.id, 'term_id': term.id, 'score': score,
                })

# === 6. Hạnh kiểm (conduct) — mỗi học sinh x kỳ ===
CONDUCT_WEIGHTS = [('good', 70), ('fair', 18), ('average', 8), ('weak', 4)]
c_states, c_weights = zip(*CONDUCT_WEIGHTS)
for klass in classes:
    for enrollment in klass.enrollment_ids:
        student = enrollment.student_id
        for term in (term1, term2):
            if Conduct.search([
                ('student_id', '=', student.id), ('class_id', '=', klass.id),
                ('term_id', '=', term.id),
            ], limit=1):
                continue
            Conduct.create({
                'student_id': student.id, 'class_id': klass.id, 'term_id': term.id,
                'state': random.choices(c_states, weights=c_weights, k=1)[0],
            })

# === 7. Học bạ — get_or_create rồi rải trạng thái draft/submitted/approved ===
now = fields.Datetime.now()
CONCLUSION_WEIGHTS = [('promoted', 82), ('reconsider', 12), ('held_back', 6)]
concl_states, concl_weights = zip(*CONCLUSION_WEIGHTS)
ALLOW_KEY = 'gsms_report_card_allow_state_write'
i = 0
for klass in classes:
    for enrollment in klass.enrollment_ids:
        student = enrollment.student_id
        card = ReportCard.get_or_create(student.id, klass.id, year.id)
        if card.state != 'draft':
            # Idempotent: card đã xử lý ở lần chạy trước thì giữ nguyên
            # (approved/submitted là trạng thái khoá không được ghi đè).
            card._recompute_academic_rank()
            i += 1
            continue
        bucket = i % 5  # 0-1 approved, 2 submitted gần đây, 3 submitted lâu, 4 draft
        if bucket in (0, 1):
            submitted = now - timedelta(days=random.randint(8, 20))
            approved = submitted + timedelta(hours=random.randint(4, 72))
            card.with_context(**{ALLOW_KEY: True}).write({
                'state': 'approved',
                'submitted_date': submitted, 'approved_date': approved,
                'conclusion': random.choices(concl_states, weights=concl_weights, k=1)[0],
            })
        elif bucket == 2:
            card.with_context(**{ALLOW_KEY: True}).write({
                'state': 'submitted',
                'submitted_date': now - timedelta(days=random.randint(0, 2)),
            })
        elif bucket == 3:
            card.with_context(**{ALLOW_KEY: True}).write({
                'state': 'submitted',
                'submitted_date': now - timedelta(days=random.randint(9, 15)),
            })
        # bucket == 4: giữ nguyên 'draft'
        card._recompute_academic_rank()
        i += 1

# === 8. Bí tích — thay vài bản ghi 'unknown' mặc định thành done/not_done,
#         tỷ lệ tăng dần theo khối (khối lớn hơn thì đã làm bí tích nhiều hơn) ===
LEVEL_ORDER = ['Khai Tâm', 'Rước Lễ', 'Bao Đồng', 'Thêm Sức', 'Vào Đời']
for klass in classes:
    try:
        level_index = LEVEL_ORDER.index(klass.level_id.name)
    except ValueError:
        level_index = 0
    done_pct = 30 + level_index * 15  # 30..90
    for enrollment in klass.enrollment_ids:
        student = enrollment.student_id
        for sac in student.sacrament_ids:
            roll = random.randint(1, 100)
            if roll <= done_pct:
                sac.state = 'done'
            elif roll <= done_pct + 20:
                sac.state = 'not_done'
            # còn lại giữ 'unknown'

env.cr.commit()

print('=== ACADEMIC DATA SEEDED ===')
print('Subjects:', Subject.search_count([]))
print('Sessions:', Session.search_count([]))
print('Session instances:', env['gsms.session.instance'].search_count([]))
print('Attendance:', env['gsms.attendance'].search_count([]))
print('Grades:', Grade.search_count([]))
print('Conduct:', Conduct.search_count([]))
print('Report cards by state:',
      {s: ReportCard.search_count([('state', '=', s)])
       for s in ('draft', 'submitted', 'approved', 'rejected')})
