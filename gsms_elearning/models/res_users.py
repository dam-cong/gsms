# -*- coding: utf-8 -*-
from odoo import models


class ResUsers(models.Model):
    _inherit = 'res.users'

    @property
    def SELF_WRITEABLE_FIELDS(self):
        # An toàn trẻ em (docs/giai-doan-11-elearning-gamification.md,
        # mục "An toàn trẻ em"): website_slides bắt buộc kéo theo
        # website_profile, module này cho user tự bật
        # website_published=True qua /profile/user/save (self-service) —
        # loại field này khỏi danh sách tự sửa được để không ai tự làm
        # hồ sơ (tên+avatar+điểm) của mình public được nữa. Lớp phòng
        # thủ thứ 2 (chặn hẳn route /profile/*) nằm ở
        # controllers/website_profile_block.py.
        return [
            field for field in super().SELF_WRITEABLE_FIELDS
            if field != 'website_published'
        ]
