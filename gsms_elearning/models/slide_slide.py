# -*- coding: utf-8 -*-
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from odoo import api, models


class SlideSlide(models.Model):
    _inherit = 'slide.slide'

    # Odoo gốc đã tự nhúng video YouTube qua domain youtube-nocookie.com
    # (xem _compute_embed_code trong website_slides/models/slide_slide.py)
    # nhưng KHÔNG tự thêm rel=0 (tắt gợi ý video liên quan) — bắt buộc
    # theo checklist an toàn trẻ em
    # (docs/giai-doan-11-elearning-gamification.md mục 6.4). Thêm rel=0
    # vào chính URL lưu trữ vì embed_code chỉ forward nguyên query string
    # của url/video_url.
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._ensure_youtube_no_related(vals)
        return super().create(vals_list)

    def write(self, vals):
        self._ensure_youtube_no_related(vals)
        return super().write(vals)

    @api.model
    def _ensure_youtube_no_related(self, vals):
        url = vals.get('url')
        if not url or 'youtu' not in url:
            return
        parsed = urlparse(url)
        query = dict(parse_qsl(parsed.query))
        if query.get('rel') == '0':
            return
        query['rel'] = '0'
        vals['url'] = urlunparse(parsed._replace(query=urlencode(query)))
