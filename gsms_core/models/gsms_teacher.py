from odoo import _, api, fields, models


class GsmsTeacher(models.Model):
    _name = 'gsms.teacher'
    _inherit = ['mail.thread']
    _description = 'Teacher'

    name = fields.Char(required=True, tracking=True)
    company_id = fields.Many2one(
        'res.company',
        string='School',
        required=True,
        default=lambda self: self.env.company,
        tracking=True,
    )
    user_id = fields.Many2one('res.users', string='User Account', tracking=True)
    ms_gv = fields.Char(
        string='Teacher ID No.', readonly=True, copy=False, tracking=True,
    )
    phone = fields.Char()
    email = fields.Char()
    state = fields.Selection(
        [('active', 'Active'), ('inactive', 'Inactive')],
        default='active', required=True, tracking=True,
    )
    class_teacher_ids = fields.One2many(
        'gsms.class.teacher', 'teacher_id', string='Class Assignments',
    )
    class_count = fields.Integer(
        string='Class Count', compute='_compute_class_count',
    )
    active = fields.Boolean(default=True)

    @api.depends('class_teacher_ids')
    def _compute_class_count(self):
        for teacher in self:
            teacher.class_count = len(teacher.class_teacher_ids.class_id)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('ms_gv'):
                company_id = vals.get('company_id') or self.env.company.id
                vals['ms_gv'] = self.env['ir.sequence'].with_company(
                    company_id,
                ).next_by_code('gsms.teacher')
        teachers = super().create(vals_list)
        teachers._sync_user_teacher_id()
        return teachers

    def write(self, vals):
        old_user_by_teacher = {teacher.id: teacher.user_id for teacher in self} if 'user_id' in vals else {}
        res = super().write(vals)
        if 'user_id' in vals:
            for teacher in self:
                old_user = old_user_by_teacher.get(teacher.id)
                if old_user and old_user != teacher.user_id and old_user.teacher_id == teacher:
                    old_user.teacher_id = False
            self._sync_user_teacher_id()
        return res

    def _sync_user_teacher_id(self):
        # gsms.teacher.user_id và res.users.teacher_id là 2 field Many2one
        # độc lập (không phải related/inverse) — phải đồng bộ tay để
        # tránh lệch dữ liệu (vd. Admin gán "User Account" trên form
        # Teacher nhưng res.users.teacher_id không tự cập nhật theo).
        for teacher in self:
            if teacher.user_id and teacher.user_id.teacher_id != teacher:
                teacher.user_id.teacher_id = teacher.id

    def action_view_classes(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Classes'),
            'res_model': 'gsms.class',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.class_teacher_ids.class_id.ids)],
        }
