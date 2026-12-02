import base64

from odoo import api, models
from odoo.tools.misc import file_open

from ..controllers.main import get_academy_courses_with_urls, get_course_meta_for_channel


class Website(models.Model):
    _inherit = 'website'

    def _get_academy_courses(self):
        return get_academy_courses_with_urls(self.env)

    def _get_course_meta_for_channel(self, channel):
        return get_course_meta_for_channel(channel)

    @api.model
    def _setup_techthings_academy_branding(self):
        """Ensure Odoo menus, logo, and header CTA match Techthings Academy across all header templates."""
        Menu = self.env['website.menu'].sudo()
        View = self.env['ir.ui.view'].sudo()

        try:
            with file_open('theme_techthings_academy/static/src/img/logo.png', 'rb') as f:
                logo_b64 = base64.b64encode(f.read()).decode('ascii')
        except OSError:
            logo_b64 = False

        desired_menus = [
            ('Home', '/', 10, []),
            ('Courses', '/courses', 20, [
                ('All Odoo Courses', '/courses', 10),
                ('Odoo Functional Track', '/courses?track=functional', 20),
                ('Odoo Developer Track', '/courses?track=development', 30),
                ('Certification & Deployment', '/courses?track=certification', 40),
                ('eLearning Portal', '/slides', 50),
            ]),
            ('About', '/about', 30, []),
            ('Contact', '/contactus', 40, []),
        ]

        for website in self.sudo().search([]):
            if logo_b64:
                website.logo = logo_b64

            root_menu = website.menu_id
            if not root_menu:
                continue

            existing_top = Menu.search([('parent_id', '=', root_menu.id), ('website_id', '=', website.id)])
            by_url = {m.url: m for m in existing_top}
            by_name = {(m.name or '').strip().lower(): m for m in existing_top}

            # Remove default generic /slides "Courses" duplicate if replacing with rich dropdown menu
            legacy_slides = by_url.get('/slides')
            if legacy_slides and (legacy_slides.name or '').strip().lower() == 'courses' and '/courses' not in by_url:
                legacy_slides.write({'url': '/courses', 'sequence': 20})
                by_url['/courses'] = legacy_slides

            for label, url, seq, children in desired_menus:
                menu_rec = by_url.get(url) or by_name.get(label.lower())
                if not menu_rec:
                    menu_rec = Menu.create({
                        'name': label,
                        'url': url,
                        'parent_id': root_menu.id,
                        'sequence': seq,
                        'website_id': website.id,
                    })
                else:
                    menu_rec.write({'name': label, 'url': url, 'sequence': seq})

                if children:
                    existing_children = Menu.search([('parent_id', '=', menu_rec.id), ('website_id', '=', website.id)])
                    child_by_url = {c.url: c for c in existing_children}
                    for c_name, c_url, c_seq in children:
                        c_rec = child_by_url.get(c_url)
                        if not c_rec:
                            Menu.create({
                                'name': c_name,
                                'url': c_url,
                                'parent_id': menu_rec.id,
                                'sequence': c_seq,
                                'website_id': website.id,
                            })
                        else:
                            c_rec.write({'name': c_name, 'sequence': c_seq})

        # Update default Header CTA button so it points to /register ("Enroll Now") while remaining editable in Website Editor
        cta_views = View.search([('key', '=', 'website.header_call_to_action')])
        for cta_view in cta_views:
            arch = cta_view.arch_db or ''
            if 'href="/contactus"' in arch and '>Contact Us<' in arch:
                cta_view.write({
                    'arch_db': arch.replace('href="/contactus"', 'href="/register"').replace('>Contact Us<', '>Enroll Now<'),
                })

