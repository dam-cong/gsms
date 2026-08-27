# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

# Field nghiệp vụ bị khoá sau khi thông báo đã gửi (sent) — chỉ 'state'
# (qua action_send) mới được phép đổi sau mốc này. Tái dùng đúng pattern
# của gsms.report.card (PROTECTED_FIELDS + context key nội bộ).
PROTECTED_FIELDS = {
    'title', 'body', 'notification_type', 'scope', 'level_id', 'class_id',
    'partner_ids',
}

# Context key đánh dấu write() đang được gọi từ chính action_send — chặn
# mọi nơi khác (kể cả group có quyền write theo ir.model.access.csv) ghi
# thẳng field 'state' để bypass luồng gửi thông báo thật (theo CLAUDE.md
# mục 3.2: permission hành động đặc biệt phải code tay).
ALLOW_STATE_WRITE_KEY = 'gsms_notification_allow_state_write'

# Context key đánh dấu write() nội bộ đang ghi lại partner_ids dưới sudo —
# chặn đệ quy. Lý do cần sudo: user Portal (Teacher) bị base rule
# res_partner_portal_public_rule chặn đọc res.partner ngoài nhánh
# commercial_partner của chính họ, nên ghi m2m partner_ids ngay trong env
# Portal (create/write) làm write_real raise AccessError khi check_access
# 'read' trên comodel res.partner (xác minh Odoo 19:
# odoo/orm/fields_relational.py write_real). Ghi lại dưới sudo là an toàn
# vì phạm vi vẫn bị _check_teacher_scope chặn riêng (chạy theo create_uid
# chứ không theo quyền ORM).
REAPPLY_PARTNER_KEY = 'gsms_notification_reapply_partner'

# Context key đánh dấu create() đang tách partner_ids ra để ghi lại dưới
# sudo (xem create()) — bỏ qua tạm thời check "scope custom phải có
# partner_ids" trong _check_scope_fields, vì partner_ids sẽ được ghi lại
# ngay sau create và constraint chạy lại trên write đó (an toàn: không
# áp dụng khi create không hề truyền partner_ids).
SKIP_CUSTOM_PARTNER_CHECK_KEY = 'gsms_notification_skip_custom_partner_check'

# 4 group Admin — dùng để phân biệt "người soạn là Admin" với "người
# soạn là Teacher" trong _get_recipient_partners (Admin gửi được tới cả
# giáo lý viên đồng nghiệp, Teacher chỉ tới học sinh + phụ huynh).
ADMIN_GROUPS = (
    'gsms_core.group_super_admin',
    'gsms_core.group_school_admin',
    'gsms_core.group_cha_xu',
    'gsms_core.group_truong_xu_doan',
)


class GsmsNotification(models.Model):
    _name = 'gsms.notification'
    _inherit = ['mail.thread']
    _description = 'Notification'
    # Model không có field 'name' — bắt buộc khai _rec_name rõ ràng, nếu
    # không Odoo 19 fallback về None và display_name hiển thị
    # "gsms.notification,<id>" (orm/models.py _compute_display_name).
    _rec_name = 'title'
    _order = 'sent_date desc, create_date desc'

    title = fields.Char(required=True, tracking=True)
    body = fields.Html(required=True)
    notification_type = fields.Selection(
        [
            ('normal', 'Normal'),
            ('important', 'Important'),
        ],
        required=True, default='normal', tracking=True,
    )
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('sent', 'Sent'),
        ],
        default='draft', required=True, tracking=True,
    )
    scope = fields.Selection(
        [
            ('company', 'Whole School'),
            ('level', 'Level'),
            ('class', 'Class'),
            ('custom', 'Specific Group'),
        ],
        required=True, default='company', tracking=True,
    )
    level_id = fields.Many2one('gsms.level', string='Level', tracking=True)
    class_id = fields.Many2one('gsms.class', string='Class', tracking=True)
    partner_ids = fields.Many2many(
        'res.partner', string='Recipients', tracking=True,
    )
    company_id = fields.Many2one(
        'res.company', string='School', required=True,
        default=lambda self: self.env.company, tracking=True,
    )
    sent_date = fields.Datetime(readonly=True)
    recipient_count = fields.Integer(
        string='Recipient Count', compute='_compute_recipient_count',
    )
    read_count = fields.Integer(
        string='Read Count', compute='_compute_recipient_count',
    )

    @api.depends('message_ids')
    def _compute_recipient_count(self):
        for notif in self:
            message = notif._get_sent_message()
            if not message:
                notif.recipient_count = 0
                notif.read_count = 0
                continue
            notif.recipient_count = len(message.notification_ids)
            notif.read_count = len(
                message.notification_ids.filtered(lambda n: n.is_read)
            )

    def _get_sent_message(self):
        """Message thật được tạo lúc action_send (message_post) — message
        duy nhất có notification_ids. KHÔNG dùng message_ids[:1] vì field
        state/sent_date có tracking=True nên write lúc gửi tự tạo thêm 1
        tracking message (body rỗng, 0 notification) và mail.message._order
        = 'id desc' khiến [:1] lấy nhầm tracking message."""
        self.ensure_one()
        return self.message_ids.filtered(lambda m: m.notification_ids)[:1]

    @api.constrains('scope', 'level_id', 'class_id', 'partner_ids')
    def _check_scope_fields(self):
        for notif in self:
            if notif.scope == 'level' and not notif.level_id:
                raise ValidationError(_(
                    'Level is required when the scope is Level.'
                ))
            if notif.scope == 'class' and not notif.class_id:
                raise ValidationError(_(
                    'Class is required when the scope is Class.'
                ))
            if notif.scope == 'custom' and not notif.partner_ids \
                    and not self.env.context.get(SKIP_CUSTOM_PARTNER_CHECK_KEY):
                raise ValidationError(_(
                    'Recipients are required when the scope is Specific Group.'
                ))

    def write(self, vals):
        if 'state' in vals and not self.env.context.get(ALLOW_STATE_WRITE_KEY):
            raise UserError(_(
                "Use the Send button to send the notification."
            ))
        if PROTECTED_FIELDS & set(vals) and self.filtered(lambda r: r.state == 'sent'):
            raise UserError(_(
                "This notification has been sent and can no longer be edited."
            ))
        reapply_partner = False
        if 'partner_ids' in vals and not self.env.context.get(REAPPLY_PARTNER_KEY):
            # Ghi m2m partner_ids trong env Portal (không su) làm write_real
            # raise AccessError (xem comment REAPPLY_PARTNER_KEY) — tách ra
            # khỏi vals rồi ghi lại dưới sudo. REAPPLY_PARTNER_KEY chặn đệ
            # quy ở lượt ghi lại (lượt đó partner_ids nằm trong vals, ghi
            # dưới sudo nên không raise). An toàn vì phạm vi người nhận vẫn
            # bị _check_teacher_scope chặn theo create_uid, không dựa vào
            # quyền ORM.
            vals = dict(vals)
            partner_cmd = vals.pop('partner_ids')
            reapply_partner = True
        result = super().write(vals)
        if reapply_partner:
            self.with_context(**{REAPPLY_PARTNER_KEY: True}).sudo().write({
                'partner_ids': partner_cmd,
            })
        return result

    def create(self, vals_list):
        # M2m partner_ids ghi trong env Portal (không su) làm write_real
        # raise AccessError (check_access 'read' trên comodel res.partner —
        # xác minh Odoo 19: odoo/orm/fields_relational.py write_real, code
        # 1489-1503) nên phải tách ra khỏi create rồi ghi lại dưới sudo
        # (xem comment REAPPLY_PARTNER_KEY). Đồng thời set mail_create_nolog
        # + mail_notrack để thông báo draft KHÔNG có message chatter:
        # message thật chỉ được tạo khi action_send message_post. Cả 2 key
        # chỉ ảnh hưởng auto-message/tracking trong mail.thread.create, KHÔNG
        # ảnh hưởng message_post tường minh.
        if isinstance(vals_list, dict):
            vals_list = [vals_list]
        intended = [vals.get('partner_ids') for vals in vals_list]
        stripped = [
            {k: v for k, v in vals.items() if k != 'partner_ids'}
            for vals in vals_list
        ]
        ctx = {'mail_create_nolog': True, 'mail_notrack': True}
        if any(vals.get('partner_ids') for vals in vals_list):
            # scope='custom' kèm partner_ids: constraint _check_scope_fields
            # chạy trên create (đã strip) sẽ báo thiếu người nhận — bỏ qua
            # tạm thời; reapply write dưới sudo chạy lại constraint với
            # partner_ids đầy đủ (reapply đặt SKIP=False) nên create custom
            # không có người nhận thật vẫn bị chặn. Không set key khi vals
            # không hề truyền partner_ids → custom scope thiếu người nhận
            # vẫn bị constraint chặn ở chính create.
            ctx[SKIP_CUSTOM_PARTNER_CHECK_KEY] = True
        self = self.with_context(**ctx)
        records = super().create(stripped)
        for record, partner_cmd in zip(records, intended):
            if partner_cmd:
                record.with_context(
                    SKIP_CUSTOM_PARTNER_CHECK_KEY=False,
                    **{REAPPLY_PARTNER_KEY: True},
                ).sudo().write({'partner_ids': partner_cmd})
        return records

    def _is_teacher_composer(self):
        """Người soạn là Teacher (có group_teacher) và KHÔNG thuộc 4 group
        Admin. 1 user về lý thuyết chỉ thuộc đúng 1 trong 7 group nên
        không xung đột."""
        user = self.create_uid
        return (
            user.has_group('gsms_core.group_teacher')
            and not any(user.has_group(group) for group in ADMIN_GROUPS)
        )

    def _is_teacher_user(self, user):
        """User hiện tại đang thao tác có phải Teacher (không phải Admin)
        hay không — dùng cho việc chặn phạm vi ngay cả khi thao tác trực
        tiếp qua ORM/Web Client, không chỉ ẩn UI."""
        return (
            user.has_group('gsms_core.group_teacher')
            and not any(user.has_group(group) for group in ADMIN_GROUPS)
        )

    def _get_recipient_partners(self):
        """Tính res.partner cần nhận theo scope tại thời điểm gửi (không
        lưu cứng). Teacher chỉ nhận học sinh + phụ huynh lớp mình; Admin
        thêm giáo lý viên của (các) lớp phạm vi."""
        self.ensure_one()
        if self.scope == 'custom':
            return self.partner_ids
        if self.scope == 'company':
            classes = self.env['gsms.class'].search([
                ('company_id', '=', self.company_id.id),
            ])
        elif self.scope == 'level':
            classes = self.env['gsms.class'].search([
                ('level_id', '=', self.level_id.id),
            ])
        else:  # scope == 'class'
            classes = self.class_id
        students = classes.enrollment_ids.filtered('active').student_id
        partners = self.env['res.partner']
        # Thiếu nhi: res.users có student_id thuộc lớp (search ngược, gsms.
        # student không có field xuôi tới user), lấy partner_id. Dùng sudo
        # vì res_users_rule_portal (base) chặn user Portal (Teacher) search
        # res.users khác commercial_partner_id → không thấy học sinh.
        # Scope đã được chặn riêng bằng _check_teacher_scope nên sudo search
        # dữ liệu này không tạo lỗ hổng (chỉ dùng để liệt kê người nhận).
        student_users = self.env['res.users'].sudo().search([
            ('student_id', 'in', students.ids),
        ])
        partners |= student_users.partner_id
        # Phụ huynh: guardian_ids đã là res.partner trực tiếp.
        partners |= students.guardian_ids
        # Giáo lý viên: chỉ khi người soạn là Admin (không phải chính
        # Teacher đang gửi — Teacher không gửi cho đồng nghiệp).
        if not self._is_teacher_composer():
            partners |= classes.class_teacher_ids.teacher_id.user_id.partner_id
        return partners

    def _check_teacher_scope(self):
        """Chặn Teacher gửi ngoài phạm vi: scope='class' giới hạn trong
        lớp mình được giao, hoặc scope='custom' với partner_ids thuộc tập
        học sinh/phụ huynh của lớp mình. Check bằng code (cùng tinh thần
        _check_is_approver của gsms.report.card), không chỉ ẩn UI."""
        # Móc theo create_uid (người soạn), không phải env.user — vì
        # action_send chạy dưới sudo (env.user khi đó là superuser) nhưng
        # phạm vi phải tính theo Teacher đã soạn thông báo.
        user = self.create_uid
        if not self._is_teacher_user(user):
            return
        my_classes = self.env['gsms.class'].search([
            ('class_teacher_ids.teacher_id.user_id', '=', user.id),
        ])
        for notif in self:
            if notif.scope not in ('class', 'custom'):
                raise AccessError(_(
                    "Teachers can only send notifications to their own class."
                ))
            if notif.scope == 'class':
                if notif.class_id not in my_classes:
                    raise AccessError(_(
                        "Teachers can only send notifications to classes they are assigned to."
                    ))
            else:  # scope == 'custom'
                allowed_students = my_classes.enrollment_ids.filtered('active').student_id
                # sudo search giống lý do ở _get_recipient_partners (portal
                # rule trên res.users); tập allowed chỉ rộng hơn -> check
                # càng chặt, không phải lỗ hổng.
                allowed_partners = self.env['res.users'].sudo().search([
                    ('student_id', 'in', allowed_students.ids),
                ]).partner_id | allowed_students.guardian_ids
                if not (notif.partner_ids <= allowed_partners):
                    raise AccessError(_(
                        "Teachers can only send to students and parents of their own classes."
                    ))

    def _notify_get_recipients(self, message, msg_vals=False, **kwargs):
        """Override mấu chốt của Giai đoạn 4' (xác minh 2026-08-15, xem
        docs/giai-doan-4-thong-bao.md mục 1/2): ép mọi recipient có
        res.partner sang notif='inbox'. Mặc định mọi user Portal bị DB
        constraint ép notification_type='email' (res_users.py), khiến
        (a) _notify_thread_by_email gửi email spam, (b) web push
        (message_type='notification' mặc định) chỉ tới recipient
        notif='inbox' nên Portal không nhận push. Ép 'inbox' giải quyết
        cả 3: web push tới tất cả, không gửi email, và mail.notification
        type 'inbox' được tạo cho cả Portal → needaction/đọc-chưa đọc
        hoạt động qua set_message_done."""
        recipients_data = super()._notify_get_recipients(
            message, msg_vals=msg_vals, **kwargs,
        )
        for recipient in recipients_data:
            if recipient.get('id'):
                recipient['notif'] = 'inbox'
        return recipients_data

    def action_send(self):
        self.ensure_one()
        if self.state != 'draft':
            raise UserError(_("This notification has already been sent."))
        # Gửi dưới sudo vì env Portal (Teacher) bị base rule chặn đọc
        # res.partner ngoài nhánh commercial partner (vd. guardian_ids —
        # phụ huynh lớp mình — không đọc được) → recipients thiếu phụ
        # huynh, hoặc message_post/notification tạo trong env Portal gây
        # AccessError. Phạm vi không dựa vào quyền ORM mà bị chặn riêng
        # bởi _check_teacher_scope (móc theo create_uid = người soạn),
        # nên sudo tại đây không mở lỗ hổng.
        notif = self.sudo()
        notif._check_teacher_scope()
        partners = notif._get_recipient_partners()
        if not partners:
            raise UserError(_("No recipients found for this notification."))
        message = notif.message_post(
            body=notif.body, subject=notif.title, partner_ids=partners.ids,
        )
        notif.with_context(**{ALLOW_STATE_WRITE_KEY: True}).write({
            'state': 'sent',
            'sent_date': fields.Datetime.now(),
        })
        # Bus realtime cho Portal (đã chốt với người dùng 2026-08-15):
        # event riêng 'gsms.notification/new' vì event chuẩn
        # 'mail.message/inbox' (kèm store_data) có format dành cho Discuss
        # client, Portal không parse được. user._bus_send gửi tới kênh
        # partner (res.users._bus_channel -> partner_id).
        users = notif.env['res.users'].search([
            ('partner_id', 'in', partners.ids),
        ])
        users._bus_send('gsms.notification/new', {
            'notification_id': notif.id,
            'title': notif.title,
        })
        return message

    def action_view_recipients(self):
        """Smart button Admin: mở danh sách res.partner đã đọc (context
        {'read': True}) hoặc chưa đọc (mặc định) — dựa trên
        mail.notification của mail.message được tạo lúc gửi
        (notification_ids)."""
        self.ensure_one()
        is_read = self.env.context.get('read', False)
        message = self._get_sent_message()
        notifications = message.notification_ids.filtered(
            lambda n: n.is_read == is_read
        ) if message else self.env['mail.notification']
        return {
            'type': 'ir.actions.act_window',
            'name': _('Read') if is_read else _('Unread'),
            'res_model': 'res.partner',
            'view_mode': 'list',
            'domain': [('id', 'in', notifications.res_partner_id.ids)],
        }
