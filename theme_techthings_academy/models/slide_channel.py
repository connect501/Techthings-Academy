import re

from odoo import api, fields, models


def _slugify_section(value):
    slug = re.sub(r'[^a-z0-9]+', '-', (value or '').strip().lower()).strip('-')
    return slug or 'general'


class AcademyCourseSection(models.Model):
    _name = 'academy.course.section'
    _description = 'Techthings Academy Course Category / Section'
    _order = 'sequence, id'

    name = fields.Char(string='Section Name', required=True, translate=True)
    slug = fields.Char(
        string='Filter Key',
        required=True,
        help='Used in tabs and URL query ?track=<slug> (e.g. functional, development, certification).',
    )
    sequence = fields.Integer(default=10)
    show_as_tab = fields.Boolean(string='Show as Homepage / Catalog Filter', default=True)
    active = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('slug') and vals.get('name'):
                vals['slug'] = _slugify_section(vals['name'])
            elif vals.get('slug'):
                vals['slug'] = _slugify_section(vals['slug'])
        return super().create(vals_list)

    def write(self, vals):
        if vals.get('slug'):
            vals['slug'] = _slugify_section(vals['slug'])
        return super().write(vals)


class SlideChannel(models.Model):
    _inherit = 'slide.channel'

    tt_show_on_homepage = fields.Boolean(
        string='Show on Homepage',
        default=True,
        help='Toggle whether this course appears in the Academy Mastery Curriculum section on the homepage.',
    )
    tt_show_in_catalog = fields.Boolean(
        string='Show in Courses Catalog',
        default=True,
        help='Toggle whether this course appears on /courses and in the header course search.',
    )
    tt_section_ids = fields.Many2many(
        'academy.course.section',
        'academy_channel_section_rel',
        'channel_id',
        'section_id',
        string='Academy Categories / Sections',
        help='Choose which homepage tabs and catalog categories this course belongs to.',
    )
    tt_level = fields.Char(string='Course Level', default='All Levels')
    tt_duration = fields.Char(string='Duration Label', help='e.g. 14h 30m (auto-calculated if empty)')
    tt_tuition = fields.Char(string='Current Tuition', default='Contact Admissions')
    tt_old_tuition = fields.Char(string='Compare-at Tuition')
    tt_instructor_name = fields.Char(string='Lead Instructor')
    tt_instructor_img = fields.Char(string='Instructor Image URL')
    tt_highlights = fields.Text(
        string='Card Highlights (one per line)',
        help='Up to 4 concise bullet highlights shown on the homepage and catalog course cards.',
    )
    tt_summary = fields.Text(string='Short Card Summary')
    tt_rating_display = fields.Char(string='Rating Display', default='4.9')
