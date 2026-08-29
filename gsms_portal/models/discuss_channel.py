# -*- coding: utf-8 -*-
from odoo import models


class DiscussChannel(models.Model):
    _inherit = 'discuss.channel'

    def _message_post_after_hook(self, message, msg_vals):
        # Bắn bus event tối giản riêng cho Portal JS (gsms.chat/new_message,
        # xem docs/giai-doan-8-nhan-tin.md mục 6) ở TẦNG MODEL thay vì chỉ
        # ở route /gsms/messages/<id>/send — bug thật phát hiện qua test tay
        # 2026-08-28: Management (Cha xứ/Trưởng xứ đoàn/School Admin) trả
        # lời từ Discuss backend gốc (/odoo/discuss) đi qua message_post()
        # thẳng, không qua route GSMS nào cả, nên nếu chỉ bắn event ở route
        # thì phía Portal không nhận được tin nhắn realtime, phải tải lại
        # trang mới thấy. Đặt ở hook này để bắt được MỌI đường gửi tin.
        result = super()._message_post_after_hook(message, msg_vals)
        if message.message_type == 'comment':
            recipient_users = self.env['res.users'].sudo().search([
                ('partner_id', 'in', self.channel_member_ids.partner_id.ids),
                ('id', '!=', self.env.user.id),
            ])
            recipient_users._bus_send('gsms.chat/new_message', {
                'channel_id': self.id, 'message_id': message.id,
                'body': str(message.body), 'author': message.author_id.name,
                'author_avatar_url': '/gsms/messages/%s/avatar/%s' % (self.id, message.author_id.id),
            })
        return result
