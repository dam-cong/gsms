# -*- coding: utf-8 -*-

# Wizard cấu hình nội dung 2 trang Portal "Về chúng tôi" (/gsms/about) và
# "Bản quyền" (/gsms/legal) — Giai đoạn 6'. Lưu qua ir.config_parameter
# (toàn cục, đúng bản chất thông tin nhà phát triển vận hành hệ thống
# chung — không theo từng giáo xứ/res.company).
#
# Dùng TransientModel wizard riêng (KHÔNG phải res.config.settings) vì
# set_values() của mọi module kế thừa (web_window_title, home_theme...)
# đều chạy khi mở/save settings chuẩn — sẽ ghi đè param của họ bằng giá
# trị rỗng (đã xác minh bằng shell). Wizard này chỉ đọc/ghi đúng các key
# gsms.website.* của riêng mình.

from odoo import api, fields, models


class GsmsWebsiteConfig(models.TransientModel):
    _name = 'gsms.website.config'
    _description = 'Website About & Legal Configuration'

    about_intro = fields.Html(
        string='About Intro', translate=True,
        help='Introductory text of the system shown on the "About Us" '
             'portal page. HTML allowed.',
    )
    about_slogan = fields.Text(
        string='About Slogan', translate=True,
        help='Short slogan shown on the "About Us" portal page.',
    )
    about_developer = fields.Char(
        string='Developer', translate=True,
        help='Developer unit shown on the "About Us" portal page.',
    )
    legal_copyright_owner = fields.Char(
        string='Copyright Owner', translate=True,
        help='Name shown after the dynamic year on the "Copyright" portal '
             'page (e.g. "Galilee GSMS").',
    )
    legal_version = fields.Char(
        string='Version',
        help='Software version shown on the "Copyright" portal page. Leave '
             'empty to fall back to the installed gsms_core version.',
    )
    legal_support_email = fields.Char(
        string='Support Email',
        help='Technical support email shown on the "Copyright" portal page.',
    )
    legal_hotline = fields.Char(
        string='Hotline',
        help='Technical support hotline shown on the "Copyright" portal '
             'page.',
    )

    # Các key ir.config_parameter tương ứng từng field.
    PARAM_KEYS = {
        'about_intro': 'gsms.website.about_intro',
        'about_slogan': 'gsms.website.about_slogan',
        'about_developer': 'gsms.website.about_developer',
        'legal_copyright_owner': 'gsms.website.legal_copyright_owner',
        'legal_version': 'gsms.website.legal_version',
        'legal_support_email': 'gsms.website.legal_support_email',
        'legal_hotline': 'gsms.website.legal_hotline',
    }

    # Field nào hỗ trợ đa ngôn ngữ (lưu key theo lang_code).
    TRANSLATED_FIELDS = frozenset({
        'about_intro', 'about_slogan', 'about_developer',
        'legal_copyright_owner',
    })

    # ------------------------------------------------------------------
    # Helper
    # ------------------------------------------------------------------
    @api.model
    def _lang_code(self):
        """Trả về lang_code hiện tại (vd. 'vi_VN', 'en_US')."""
        return self.env.context.get('lang') or self.env.user.lang or 'en_US'

    @api.model
    def _lang_param_key(self, key, lang_code):
        """Trả về ir.config_parameter key có hậu tố ngôn ngữ.
        VD: ('gsms.website.about_intro', 'vi_VN')
            -> 'gsms.website.about_intro.vi_VN'
        """
        return f'{key}.{lang_code}'

    @api.model
    def _read_param(self, params, key, field_name, lang_code):
        """Đọc giá trị từ ir.config_parameter theo ngôn ngữ, fallback key gốc."""
        if field_name in self.TRANSLATED_FIELDS and lang_code != 'en_US':
            val = params.get_param(
                self._lang_param_key(key, lang_code), '')
            if val:
                return val
        return params.get_param(key, '')

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        params = self.env['ir.config_parameter'].sudo()
        lang_code = self._lang_code()
        for field_name, key in self.PARAM_KEYS.items():
            if field_name in fields_list:
                res[field_name] = self._read_param(
                    params, key, field_name, lang_code)
        return res

    def action_save(self):
        self.ensure_one()
        params = self.env['ir.config_parameter'].sudo()
        lang_code = self._lang_code()
        for field_name, key in self.PARAM_KEYS.items():
            val = getattr(self, field_name) or ''
            if field_name in self.TRANSLATED_FIELDS:
                if lang_code == 'en_US':
                    # en_US = giá trị fallback gốc.
                    params.set_param(key, val)
                else:
                    # Ngôn ngữ khác -> ghi key theo lang, giữ nguyên
                    # key gốc (en_US) làm fallback.
                    params.set_param(
                        self._lang_param_key(key, lang_code), val)
            else:
                params.set_param(key, val)
        return {'type': 'ir.actions.act_window_close'}
