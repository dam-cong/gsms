# -*- coding: utf-8 -*-

from . import controllers
from . import models


def _uninstall_cleanup(env):
    """Clean up color assets on module uninstall"""
    try:
        env['res.config.settings']._reset_light_color_assets()
    except Exception:
        pass
