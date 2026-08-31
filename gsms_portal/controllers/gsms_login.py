# -*- coding: utf-8 -*-
from odoo import http
from odoo.addons.web.controllers.home import Home
from odoo.http import request


# Map vai trò người dùng chọn ở /web/login -> nhóm Odoo tương ứng. Vai trò
# chỉ là UX để rẽ lối vào (xem docs/giai-doan-10-portal-hoc-sinh-phu-huynh.
# md mục 1/4), KHÔNG dùng để cấp quyền — xác thực vẫn hoàn toàn bằng tài
# khoản Odoo chuẩn qua super().web_login().
_ADMIN_TEACHER_GROUPS = (
    'gsms_core.group_super_admin', 'gsms_core.group_school_admin',
    'gsms_core.group_cha_xu', 'gsms_core.group_truong_xu_doan',
    'gsms_core.group_teacher',
)

# Map vai trò người dùng chọn ở /web/login -> nhóm Odoo tương ứng. Gom 3
# option (2026-08-31): Website = Admin + Teacher vào backend; Mobile = Admin
# + Teacher vào Portal; Parent / Student gom Student + Parent.
_ROLE_GROUPS = {
    'website': _ADMIN_TEACHER_GROUPS,
    'mobile': _ADMIN_TEACHER_GROUPS,
    'parent_student': ('gsms_core.group_student', 'gsms_core.group_parent'),
}

# Đích redirect sau khi login thành công và đúng vai trò. Website giữ hành vi
# mặc định của Odoo (Internal User vào thẳng backend /odoo) — cố ý không có
# trong map này.
_ROLE_REDIRECT = {'mobile': '/gsms', 'parent_student': '/student'}


class GsmsLogin(Home):

    @http.route()
    def web_login(self, redirect=None, **kw):
        # Override route có sẵn web_login (pattern chuẩn Odoo khi 1 module
        # khác chèn logic vào route khai báo ở module khác, không khai route
        # mới — xem docs/giai-doan-10-portal-hoc-sinh-phu-huynh.md mục 4.2).
        #
        # `role` nằm trong hidden input của form POST -> lấy từ
        # request.params (không phải chỉ kw, vì MultiDict bind chỉ lấy giá
        # trị đầu) để giữ đúng với value submit lên.
        role = request.params.get('role')
        response = super().web_login(redirect=redirect, **kw)
        if request.httprequest.method == 'POST' and role and request.session.uid:
            user = request.env.user
            groups = _ROLE_GROUPS.get(role, ())
            if groups and not any(user.has_group(g) for g in groups):
                # Tài khoản đăng nhập thành công nhưng không thuộc vai trò
                # đã chọn -> đăng xuất rồi quay lại bước chọn vai trò kèm
                # thông báo lỗi, KHÔNG tự chuyển sang vai trò thật (đúng
                # quyết định docs/giai-doan-10-*.md mục 2.4).
                request.session.logout(keep_db=True)
                return request.redirect('/web/login?role=%s&error=role_mismatch' % role)
            target = _ROLE_REDIRECT.get(role)
            if target:
                return request.redirect(target)
        return response
