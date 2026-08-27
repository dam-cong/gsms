# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .gsms_session import WEEKDAY_CODE_BY_INDEX


class GsmsSessionInstance(models.Model):
    _name = 'gsms.session.instance'
    _description = 'Session Instance'
    _order = 'date desc'

    session_id = fields.Many2one(
        'gsms.session', string='Session', required=True, ondelete='cascade',
    )
    name = fields.Char(string='Title')
    date = fields.Date(required=True)
    time_start = fields.Float(string='Start Time')
    time_end = fields.Float(string='End Time')
    state = fields.Selection(
        [('planned', 'Planned'), ('done', 'Done'), ('cancelled', 'Cancelled')],
        default='planned', required=True,
    )
    company_id = fields.Many2one(
        related='session_id.company_id', store=True, readonly=True,
    )
    attendance_ids = fields.One2many(
        'gsms.attendance', 'session_instance_id', string='Attendance',
    )
    attendance_count = fields.Integer(
        string='Attendance Count', compute='_compute_attendance_count',
    )
    active = fields.Boolean(default=True)

    _session_date_uniq = models.Constraint(
        'unique(session_id, date)',
        'A session instance already exists for this session on this date.',
    )

    @api.depends('name', 'session_id.class_id.name', 'date')
    def _compute_display_name(self):
        # Title chỉ được đặt qua luồng đăng ký nhanh (mục 9 giai-doan-2)
        # — phần lớn buổi sinh từ action_generate_instances() để trống;
        # fallback "Lớp - Ngày" để breadcrumb/chatter/Many2one không
        # hiển thị rỗng.
        for instance in self:
            if instance.name:
                instance.display_name = instance.name
            else:
                parts = [instance.session_id.class_id.name, str(instance.date or '') or None]
                instance.display_name = ' - '.join(part for part in parts if part)

    @api.depends('attendance_ids')
    def _compute_attendance_count(self):
        for instance in self:
            instance.attendance_count = len(instance.attendance_ids)

    def write(self, vals):
        res = super().write(vals)
        if vals.get('state') == 'cancelled':
            self.attendance_ids.unlink()
        return res

    def get_or_create_for_class_today(self, class_id, name=False):
        """Tìm hoặc tạo buổi điểm danh hôm nay cho lớp — luồng "+" Quick
        attendance (docs/giai-doan-2-auth-portal-diem-danh.md mục 9):
        Teacher không chọn lịch buổi hằng tuần, chỉ chọn Lớp; nếu lớp
        chưa có `gsms.session` khớp thứ hôm nay thì tự tạo ngầm 1 session
        ad-hoc (chốt cùng người dùng 2026-08-11) — không đi qua
        `action_generate_instances()`.
        """
        today = fields.Date.context_today(self)
        Session = self.env['gsms.session']
        weekday_code = WEEKDAY_CODE_BY_INDEX[today.weekday()]
        session = Session.search([
            ('class_id', '=', class_id),
            ('weekday', '=', weekday_code),
        ], limit=1)
        if not session:
            klass = self.env['gsms.class'].browse(class_id)
            term = self.env['gsms.term'].search([
                ('academic_year_id', '=', klass.academic_year_id.id),
                ('date_start', '<=', today),
                ('date_end', '>=', today),
            ], limit=1) or self.env['gsms.term'].search([
                ('academic_year_id', '=', klass.academic_year_id.id),
            ], limit=1)
            if not term:
                raise UserError(_(
                    "Class %s has no academic term configured. Please contact your Admin."
                ) % klass.name)
            # Teacher chỉ có quyền read trên gsms.session (ma trận mục
            # 3.4 — chỉ Admin ghi được lịch buổi hằng tuần); dùng sudo()
            # cho riêng bước tạo session ad-hoc này vì class_id đã được
            # controller gọi phương thức này verify quyền truy cập qua
            # search() (ir.rule) trước đó, không phải input tự do.
            session = Session.sudo().create({
                'class_id': class_id,
                'weekday': weekday_code,
                'term_id': term.id,
                'date_start': today,
            })
        instance = self.search([
            ('session_id', '=', session.id), ('date', '=', today),
        ], limit=1)
        if instance:
            return instance
        # Teacher chỉ có read+write (không có create) trên
        # gsms.session.instance/gsms.attendance (ma trận mục 3.4 — vốn
        # chỉ Admin tạo qua action_generate_instances()); sudo() ở đây
        # để cho phép đúng luồng "+" tự tạo buổi mới, class_id đã được
        # verify quyền truy cập ở controller trước khi gọi vào đây.
        instance = self.sudo().create({
            'session_id': session.id,
            'date': today,
            'time_start': session.time_start,
            'time_end': session.time_end,
            'name': name,
        })
        student_ids = self.env['gsms.enrollment'].search([
            ('class_id', '=', class_id),
        ]).student_id.ids
        self.env['gsms.attendance'].sudo().create([
            {'session_instance_id': instance.id, 'student_id': student_id}
            for student_id in student_ids
        ])
        return instance

    def action_view_attendance(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Attendance'),
            'res_model': 'gsms.attendance',
            'view_mode': 'list,form',
            'domain': [('session_instance_id', '=', self.id)],
            'context': {'default_session_instance_id': self.id},
        }
