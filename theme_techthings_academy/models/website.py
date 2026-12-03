import base64

from odoo import api, models
from odoo.tools.misc import file_open

from ..controllers.main import ACADEMY_COURSES, get_academy_courses_with_urls, get_course_meta_for_channel


class Website(models.Model):
    _inherit = 'website'

    def _get_academy_sections(self):
        return self.env['academy.course.section'].sudo().search(
            [('active', '=', True), ('show_as_tab', '=', True)],
            order='sequence asc, id asc',
        )

    def _get_academy_courses(self, for_homepage=False, for_catalog=False):
        return get_academy_courses_with_urls(self.env, for_homepage=for_homepage, for_catalog=for_catalog)

    def _get_course_meta_for_channel(self, channel):
        return get_course_meta_for_channel(channel)

    @api.model
    def _ensure_academy_sections(self):
        """Create default Academy track sections once if not yet created."""
        Section = self.env['academy.course.section'].sudo()
        IMD = self.env['ir.model.data'].sudo()
        defaults = [
            ('section_functional', 'Functional Track', 'functional', 10),
            ('section_development', 'Development Track', 'development', 20),
            ('section_certification', 'Certification', 'certification', 30),
        ]
        by_slug = {}
        for xmlid, name, slug, seq in defaults:
            imd = IMD.search([
                ('module', '=', 'theme_techthings_academy'),
                ('name', '=', xmlid),
                ('model', '=', 'academy.course.section'),
            ], limit=1)
            sec = Section.browse(imd.res_id) if imd and imd.res_id else Section
            if not sec or not sec.exists():
                sec = Section.with_context(active_test=False).search([('slug', '=', slug)], limit=1)
            if not sec or not sec.exists():
                sec = Section.create({
                    'name': name,
                    'slug': slug,
                    'sequence': seq,
                    'show_as_tab': True,
                    'active': True,
                })
            if not imd:
                IMD.create({
                    'module': 'theme_techthings_academy',
                    'name': xmlid,
                    'model': 'academy.course.section',
                    'res_id': sec.id,
                    'noupdate': True,
                })
            by_slug[slug] = sec
        return by_slug

    @api.model
    def _ensure_academy_courses(self):
        """Seed the 8 Techthings Academy eLearning courses, sections & lessons idempotently."""
        sections_by_slug = self._ensure_academy_sections()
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

            sec = sections_by_slug.get(cdata['track'])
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
                    'tt_show_on_homepage': True,
                    'tt_show_in_catalog': True,
                    'tt_tuition': cdata['tuition'],
                    'tt_old_tuition': cdata['old_tuition'],
                    'tt_duration': cdata['duration'],
                    'tt_level': cdata['level'],
                    'tt_instructor_name': cdata['instructor'],
                    'tt_instructor_img': cdata['instructor_img'],
                    'tt_summary': cdata['summary'],
                    'tt_highlights': '\n'.join(cdata['topics']),
                    'tt_rating_display': cdata['rating'],
                }
                if sec:
                    vals['tt_section_ids'] = [(6, 0, [sec.id])]
                if image_b64:
                    vals['image_1920'] = image_b64
                channel = Channel.create(vals)
            else:
                # Populate card fields on upgrade only when empty so admin edits remain preserved
                backfill = {}
                if not channel.tt_section_ids and sec:
                    backfill['tt_section_ids'] = [(4, sec.id)]
                if not channel.tt_tuition or channel.tt_tuition == 'Contact Admissions':
                    backfill['tt_tuition'] = cdata['tuition']
                if not channel.tt_old_tuition:
                    backfill['tt_old_tuition'] = cdata['old_tuition']
                if not channel.tt_duration:
                    backfill['tt_duration'] = cdata['duration']
                if not channel.tt_instructor_name:
                    backfill['tt_instructor_name'] = cdata['instructor']
                if not channel.tt_instructor_img:
                    backfill['tt_instructor_img'] = cdata['instructor_img']
                if not channel.tt_summary:
                    backfill['tt_summary'] = cdata['summary']
                if not channel.tt_highlights:
                    backfill['tt_highlights'] = '\n'.join(cdata['topics'])
                if not channel.tt_level or channel.tt_level == 'All Levels':
                    backfill['tt_level'] = cdata['level']
                if not channel.tt_rating_display:
                    backfill['tt_rating_display'] = cdata['rating']
                if backfill:
                    channel.write(backfill)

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

            if xmlid == 'channel_course_1':
                self._ensure_sample_protected_video_lesson(channel)

    @api.model
    def _ensure_sample_protected_video_lesson(self, channel):
        """Seed one domain-locked MP4 preview lesson in Course 1 idempotently."""
        if not channel or not channel.exists():
            return
        IMD = self.env['ir.model.data'].sudo()
        Slide = self.env['slide.slide'].sudo()
        xmlid = 'slide_sample_protected_video_lesson'
        imd = IMD.search([
            ('module', '=', 'theme_techthings_academy'),
            ('name', '=', xmlid),
            ('model', '=', 'slide.slide'),
        ], limit=1)
        slide = Slide.browse(imd.res_id) if imd and imd.res_id else Slide
        if slide and slide.exists():
            return

        try:
            with file_open('theme_techthings_academy/static/src/media/sample_odoo_lesson.mp4', 'rb') as f:
                video_b64 = base64.b64encode(f.read()).decode('ascii')
        except OSError:
            return

        first_section = Slide.search([
            ('channel_id', '=', channel.id),
            ('is_category', '=', True),
        ], order='sequence asc, id asc', limit=1)
        min_seq = (first_section.sequence + 2) if first_section else 5

        slide = Slide.with_context(skip_video_compress=True).create({
            'name': 'Sample Video: Odoo Workspace & Domain-Locked Vault Demo',
            'channel_id': channel.id,
            'is_category': False,
            'slide_category': 'video',
            'tt_video_source_mode': 'protected',
            'tt_video_file': video_b64,
            'tt_video_filename': 'sample_odoo_lesson.mp4',
            'tt_watermark_enabled': True,
            'tt_disable_download': True,
            'tt_video_compression_status': 'compressed',
            'tt_video_original_size': '77.4 KB',
            'tt_video_compressed_size': '77.4 KB',
            'tt_video_compression_note': 'Pre-optimized 720p H.264 +faststart sample stream',
            'completion_time': 0.05,
            'is_preview': True,
            'is_published': True,
            'sequence': min_seq,
            'description': (
                '<p>Live demonstration of the Techthings Odoo Academy <strong>Domain-Locked Video Vault</strong> '
                '— self-hosted MP4 streaming with signed tokens, domain/hotlink checks, download lock, '
                'and student watermark (no Vimeo subscription needed).</p>'
            ),
        })
        if imd:
            imd.write({'res_id': slide.id})
        else:
            IMD.create({
                'module': 'theme_techthings_academy',
                'name': xmlid,
                'model': 'slide.slide',
                'res_id': slide.id,
                'noupdate': True,
            })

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

