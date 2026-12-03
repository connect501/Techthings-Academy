import base64

from odoo import api, models
from odoo.tools.misc import file_open

from ..controllers.main import ACADEMY_COURSES, get_academy_courses_with_urls, get_course_meta_for_channel


class Website(models.Model):
    _inherit = 'website'

    def _get_academy_courses(self):
        return get_academy_courses_with_urls(self.env)

    def _get_course_meta_for_channel(self, channel):
        return get_course_meta_for_channel(channel)

    @api.model
    def _ensure_academy_courses(self):
        """Seed the 8 Techthings Academy eLearning courses & lessons on fresh databases idempotently."""
        Channel = self.env['slide.channel'].sudo()
        Slide = self.env['slide.slide'].sudo()
        IMD = self.env['ir.model.data'].sudo()

        for seq_idx, cdata in enumerate(ACADEMY_COURSES, start=1):
            xmlid = cdata['xmlid']
            imd = IMD.search([
                ('module', '=', 'theme_techthings_academy'),
                ('name', '=', xmlid),
                ('model', '=', 'slide.channel'),
            ], limit=1)
            channel = Channel.browse(imd.res_id) if imd and imd.res_id else Channel
            if not channel or not channel.exists():
                channel = Channel.search([('name', '=', cdata['title'])], limit=1)

            if not channel or not channel.exists():
                image_b64 = False
                cover_rel = cdata.get('cover_file')
                if cover_rel:
                    try:
                        with file_open(f'theme_techthings_academy/static/src/img/{cover_rel}', 'rb') as f:
                            image_b64 = base64.b64encode(f.read()).decode('ascii')
                    except OSError:
                        image_b64 = False

                vals = {
                    'name': cdata['title'],
                    'description': cdata['summary'],
                    'channel_type': 'training',
                    'enroll': 'public',
                    'visibility': 'public',
                    'allow_comment': True,
                    'website_published': True,
                    'sequence': seq_idx * 10,
                }
                if image_b64:
                    vals['image_1920'] = image_b64
                channel = Channel.create(vals)

            if not imd:
                IMD.create({
                    'module': 'theme_techthings_academy',
                    'name': xmlid,
                    'model': 'slide.channel',
                    'res_id': channel.id,
                    'noupdate': True,
                })

            if not channel.slide_ids:
                seq = 10
                for section_title, lessons in cdata.get('sections', []):
                    Slide.create({
                        'name': section_title,
                        'channel_id': channel.id,
                        'is_category': True,
                        'slide_category': 'document',
                        'is_published': True,
                        'sequence': seq,
                    })
                    seq += 10
                    for lesson_title, hours, is_preview, html_body in lessons:
                        Slide.create({
                            'name': lesson_title,
                            'channel_id': channel.id,
                            'is_category': False,
                            'slide_category': 'article',
                            'html_content': html_body,
                            'completion_time': float(hours),
                            'is_preview': bool(is_preview),
                            'is_published': True,
                            'sequence': seq,
                        })
                        seq += 10

    @api.model
    def _setup_techthings_academy_branding(self):
        """Ensure Odoo menus, logo, header CTA, and eLearning courses work out-of-the-box on install."""
        self._ensure_academy_courses()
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

        # Update default Header CTA button and remove placeholder +1 555-555-5556 header phone clutter
        cta_views = View.search([('key', '=', 'website.header_call_to_action')])
        for cta_view in cta_views:
            arch = cta_view.arch_db or ''
            if 'href="/contactus"' in arch and '>Contact Us<' in arch:
                cta_view.write({
                    'arch_db': arch.replace('href="/contactus"', 'href="/register"').replace('>Contact Us<', '>Enroll Now<'),
                })

        text_views = View.search([('key', '=', 'website.header_text_element')])
        for tv in text_views:
            arch = tv.arch_db or ''
            vals = {}
            if '+1 555-555-5556' in arch:
                vals['arch_db'] = (
                    arch.replace('tel://+15555555556', 'tel:+256741117264')
                    .replace('+1 555-555-5556', '+256-741-117-264')
                )
            if tv.active:
                vals['active'] = False
            if vals:
                tv.write(vals)

