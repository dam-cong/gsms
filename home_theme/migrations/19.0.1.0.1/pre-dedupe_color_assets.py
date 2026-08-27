# -*- coding: utf-8 -*-

"""Remove duplicate colour-override assets.

The in-app colour editor could, in an inconsistent state (an ir.asset kept
while its attachment was removed), create a SECOND ``replace`` ir.asset for the
same custom file in the same bundle. Two ``replace`` directives for one file
break asset generation: the first one consumes/removes the target from the
bundle, so the second fails with
``ValueError: File(s) .../colors_light.scss not found in bundle ...`` -> HTTP 500
on every backend page.

This pre-migration drops the duplicate(s), keeping the original (lowest id), so
exactly one ``replace`` remains and the customised colours are preserved. It is
a pre-migration so the cleanup happens before assets are regenerated during the
module update. The editor itself has been hardened to no longer create the
duplicate.
"""


def migrate(cr, version):
    cr.execute(
        """
        DELETE FROM ir_asset a
        USING ir_asset b
        WHERE a.directive = 'replace'
          AND a.path LIKE '/_custom/%'
          AND a.path = b.path
          AND a.target = b.target
          AND a.bundle = b.bundle
          AND a.id > b.id
        """
    )
