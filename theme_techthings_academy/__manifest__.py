{
    'name': 'Techthings Odoo Academy Theme',
    'summary': 'Techthings Odoo Academy eLearning & Website Theme (Functional & Development Training)',
    'description': (
        'Official Techthings Odoo Academy website & eLearning theme featuring Caveat + Inter typography, '
        'Techthings brand palette, Odoo app marquee, full Odoo eLearning course detail pages, '
        'Mobile Money & Visa/Card payment options, and structured online mastery outlines.'
    ),
    'category': 'Theme/Education',
    'version': '20.0.2.1.0',
    'depends': ['website', 'website_slides'],
    'data': [
        'security/ir.access.csv',
        'views/layout_templates.xml',
        'views/homepage.xml',
        'views/pages.xml',
        'views/slides_templates.xml',
        'views/slide_channel_views.xml',
        'views/protected_video_views.xml',
        'data/website_data.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'theme_techthings_academy/static/src/scss/skillgro_academy.scss',
            'theme_techthings_academy/static/src/xml/protected_video_templates.xml',
        ],
        'web.assets_frontend_minimal': [
            'theme_techthings_academy/static/src/js/skillgro_academy.js',
        ],
    },
    'images': [
        'static/description/cover.png',
    ],
    'author': 'Techthings Odoo Academy',
    'website': 'https://www.techthings.it',
    'license': 'LGPL-3',
}
