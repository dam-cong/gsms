# -*- coding: utf-8 -*-

{
    'name': 'Home Screen Theme',
    'version': '19.0.1.1.1',
    'category': 'Themes/Backend',
    'summary': 'Free Odoo backend theme: modern home screen & app launcher with custom colors, wallpaper, quick app search and drag-and-drop app ordering',
    'description': """
Home Screen Theme
=================

A modern, customizable home screen for Odoo 19 with theme color management and 
personalized app organization.

Features
--------

**Custom Home Screen Dashboard**
- Clean, responsive grid layout for all installed apps
- Drag and drop to reorder apps (saved per user)
- Custom background image support
- Wallpaper gallery: nine bundled backgrounds, one click to apply
- Smooth animations and transitions

**Theme Color Customization**
- Brand color (logo, links)
- Primary color (buttons, selections)
- Info, Success, Warning, Danger colors
- Navbar background and text colors
- Home app names text color

**Smart Navigation**
- Desktop: Arrow-based navigation between Home and apps
- Mobile: Native sidebar toggle preserved
- Seamless state management across page loads

**Technical Highlights**
- Built with OWL (Odoo Web Library) components
- SCSS-based color theming with live preview
- User-specific app ordering stored in database
- Clean, documented codebase

Configuration
-------------
Go to Settings → Home Screen Theme to customize:
- Upload custom background image
- Adjust all theme colors
- Reset colors to defaults

Looking for Dark Mode?
----------------------
Full backend dark mode (Light / Dark / System) and a dedicated dark color
palette are available in the **Home Screen Theme Pro** add-on.

Compatibility
-------------
- Odoo 19.0 Community Edition
- All standard Odoo modules
    """,
    'author': 'SynthraTech SAS',
    'maintainer': 'SynthraTech SAS',
    'support': 'soporte.synthra@gmail.com',
    'license': 'LGPL-3',
    'depends': ['web', 'base'],
    'data': [
        'security/ir.model.access.csv',
        'views/webclient_templates.xml',
        'views/home_screen_views.xml',
        'views/res_config_settings_views.xml',
    ],
    'assets': {
        'web._assets_primary_variables': [
            ('prepend', 'home_theme/static/src/scss/colors.scss'),
            (
                'before',
                'home_theme/static/src/scss/colors.scss',
                'home_theme/static/src/scss/colors_light.scss'
            ),
        ],
        'web.assets_backend': [
            'home_theme/static/src/scss/home_screen_colors.scss',
            'home_theme/static/src/scss/home_screen.scss',
            'home_theme/static/src/scss/color_field.scss',
            'home_theme/static/src/scss/color_settings.scss',
            'home_theme/static/src/xml/navbar.xml',
            'home_theme/static/src/xml/home_screen.xml',
            'home_theme/static/src/xml/color_field.xml',
            'home_theme/static/src/js/home_menu_service.js',
            'home_theme/static/src/js/navbar_patch.js',
            'home_theme/static/src/js/webclient_patch.js',
            'home_theme/static/src/js/home_screen.js',
            'home_theme/static/src/js/color_field.js',
        ],
    },
    # Store gallery (first image = card thumbnail). Lead with the designed banner,
    # matching the Pro / Dashboard / Website listings; screenshots follow.
    'images': [
        'static/description/banner.png',
        'static/description/theme_screenshot.png',
        'static/description/screenshot_1_screenshot.png',
        'static/description/screenshot_2.png',
        'static/description/screenshot_3.png',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'uninstall_hook': '_uninstall_cleanup',
}
