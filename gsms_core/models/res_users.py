from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ResUsers(models.Model):
    _inherit = 'res.users'

    student_id = fields.Many2one('gsms.student', string='Student Profile')
    teacher_id = fields.Many2one('gsms.teacher', string='Teacher Profile')

    @api.constrains('student_id', 'teacher_id')
    def _check_student_teacher_exclusive(self):
        for user in self:
            if user.student_id and user.teacher_id:
                raise ValidationError(
                    _("A user cannot be linked to both a Student and a Teacher profile.")
                )
