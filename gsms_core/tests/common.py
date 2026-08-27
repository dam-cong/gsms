# -*- coding: utf-8 -*-
"""Helper dùng chung cho test GSMS.

Từ khi đổi MSHS sang format <Mã công ty><Năm bắt đầu năm học><STT 4 số>
(docs/giai-doan-1-core-admin.md mục 12), mọi test tạo gsms.student cần:
1. Công ty có `code` (res.company).
2. Có đúng 1 năm học `is_current` của công ty đó.
"""


class GsmsTestMixin:
    """Mixin thiết lập company (code) + năm học hiện tại cho test."""

    @classmethod
    def _gsms_setup_company(
        cls, company=None, year_name='2024-2025',
        year_start='2024-09-01', year_end='2025-06-30',
    ):
        company = company or cls.env.ref('base.main_company')
        if not company.code:
            company.code = 'GX01'
        year = cls.env['gsms.academic.year'].with_company(company.id).search([
            ('company_id', '=', company.id),
            ('is_current', '=', True),
        ], limit=1)
        if not year:
            year = cls.env['gsms.academic.year'].with_company(company.id).create({
                'name': year_name,
                'company_id': company.id,
                'date_start': year_start,
                'date_end': year_end,
                'is_current': True,
            })
        return company, year
