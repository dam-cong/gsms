# -*- coding: utf-8 -*-
from odoo import http
from odoo.addons.website_profile.controllers.main import WebsiteProfile
from odoo.exceptions import UserError
from odoo.http import request


class GsmsWebsiteProfileBlock(WebsiteProfile):
    """An toàn trẻ em (docs/giai-doan-11-elearning-gamification.md):
    website_slides bắt buộc kéo theo website_profile, module này có
    route PUBLIC (auth='public') hiển thị hồ sơ/avatar/danh sách user
    không cần đăng nhập. GSMS không dùng tính năng "hồ sơ website" này
    cho Thiếu nhi/Giáo lý viên — chặn cứng toàn bộ route thay vì chỉ ẩn
    UI, để không còn bề mặt public nào tồn tại dù không được liên kết
    tới từ đâu trong hệ thống. Lớp phòng thủ thứ 1 (chặn tự bật
    website_published) nằm ở models/res_users.py.
    """

    @http.route()
    def get_user_profile_avatar(self, user_id, field='avatar_256', width=0, height=0, crop=False, **post):
        return request.not_found()

    @http.route()
    def view_user_profile(self, user_id, **post):
        return request.not_found()

    @http.route()
    def save_edited_profile(self, **kwargs):
        raise UserError("Not available.")

    @http.route()
    def view_ranks_badges(self, **kwargs):
        return request.not_found()

    @http.route()
    def view_all_users_page(self, page=1, **kwargs):
        return request.not_found()

    @http.route()
    def send_validation_email(self, **kwargs):
        raise UserError("Not available.")

    @http.route()
    def validate_email(self, token, user_id, email, **kwargs):
        return request.not_found()

    @http.route()
    def validate_email_done(self, **kwargs):
        raise UserError("Not available.")
