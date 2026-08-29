# -*- coding: utf-8 -*-
from odoo import fields
from odoo.http import request


class GsmsPortalTermMixin:
    """Helper học kỳ dùng chung giữa Portal Teacher (`gsms.website`) và
    Portal Học sinh/Phụ huynh (`gsms.student.portal`).

    Factor từ `gsms_website.py` sau khi Giai đoạn 10 cần tái dùng
    `_get_class_term`/`_get_current_term` (xem
    `docs/giai-doan-10-portal-hoc-sinh-phu-huynh.md` mục 5.3). Hai method
    này chỉ phụ thuộc `self.env` nên đặt làm mixin để cả 2 controller kế
    thừa mà không trùng lặp code.
    """

    def _get_current_term(self, classes):
        """Term chứa ngày hôm nay của các lớp này, fallback term mới nhất."""
        today = fields.Date.context_today(self.env.user)
        terms = classes.mapped('academic_year_id.term_ids')
        current = terms.filtered(
            lambda t: t.date_start and t.date_end and t.date_start <= today <= t.date_end,
        )
        return current[:1] or terms[:1]

    def _get_class_term(self, klass, term_id=None):
        terms = klass.academic_year_id.term_ids
        if term_id:
            try:
                term_id = int(term_id)
            except (TypeError, ValueError):
                term_id = None
        if term_id:
            requested = terms.filtered(lambda t: t.id == term_id)
            if requested:
                return requested
        today = fields.Date.context_today(self.env.user)
        current = terms.filtered(
            lambda t: t.date_start and t.date_end and t.date_start <= today <= t.date_end,
        )
        return current[:1] or terms[:1]

    def _lang_prefixed_url(self, path, lang_code):
        """Chuẩn hoá `path` theo tiền tố ngôn ngữ URL chuẩn Odoo:
        `/vi/...` cho `vi_VN`, không tiền tố cho `en_US` (mặc định site).
        Tự bỏ tiền tố `/vi` cũ trong `path` trước (nếu có) để không nhân
        đôi khi gọi lặp (vd. bấm nút switcher nhiều lần liên tiếp)."""
        if path == '/vi' or path.startswith('/vi/'):
            path = path[3:] or '/'
        return ('/vi' + path) if lang_code == 'vi_VN' else path

    def _apply_portal_lang(self, lang_code):
        """Set cookie `frontend_lang` (đồng bộ cách core Odoo tự làm
        trong `_frontend_pre_dispatch`) + context cho response hiện tại,
        khi user đổi dropdown Language ở trang Account.

        QUAN TRỌNG: cookie/session KHÔNG đủ tin cậy để đảm bảo các
        request bare-URL (không tiền tố `/vi`) SAU ĐÓ tự hiển thị đúng
        ngôn ngữ mới — đã verify bằng nhiều request cURL liên tiếp thấy
        hành vi không nhất quán (nhiều tầng override lang trong
        `website`/`http_routing` tương tác phức tạp, chưa xác định rõ
        nguyên nhân). Nguồn chân lý DUY NHẤT đáng tin cậy là tiền tố URL
        — nơi gọi hàm này (account save, nút switcher) BẮT BUỘC phải tự
        `request.redirect(self._lang_prefixed_url(path, lang_code))`
        ngay sau đó, không được dựa vào cookie để "nhớ" cho lần sau.
        """
        request.future_response.set_cookie('frontend_lang', lang_code)
        request.update_context(lang=lang_code)

    def _get_class_terms(self, classes, term_id=None):
        """Tương tự `_get_class_term` nhưng nhận 1 recordset nhiều lớp —
        gom term của tất cả lớp (Học sinh/Phụ huynh có thể theo nhiều lớp),
        ưu tiên term chứa hôm nay, fallback term mới nhất."""
        terms = classes.mapped('academic_year_id.term_ids')
        if term_id:
            try:
                term_id = int(term_id)
            except (TypeError, ValueError):
                term_id = None
        if term_id:
            requested = terms.filtered(lambda t: t.id == term_id)
            if requested:
                return requested
        today = fields.Date.context_today(self.env.user)
        current = terms.filtered(
            lambda t: t.date_start and t.date_end and t.date_start <= today <= t.date_end,
        )
        return current[:1] or terms[:1]
