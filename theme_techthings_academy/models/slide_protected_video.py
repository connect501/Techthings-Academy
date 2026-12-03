import base64
import hashlib
import hmac
import re
import time
from urllib.parse import urlparse

from markupsafe import Markup

from odoo import _, api, fields, models


DEFAULT_VAULT_DOMAINS = 'localhost, 127.0.0.1, techthings.it, *.techthings.it'


def _normalize_host_entry(raw):
    """Return lowercase (hostname, full_netloc_or_host) normalized from a URL or host string."""
    val = (raw or '').strip().lower()
    if not val:
        return ''
    if '://' in val:
        parsed = urlparse(val)
        val = parsed.netloc or parsed.path
    val = val.split('/')[0].strip()
    return val


def _strip_port(netloc):
    if not netloc:
        return ''
    if netloc.startswith('[') and ']' in netloc:
        return netloc.split(']')[0] + ']'
    return netloc.split(':', 1)[0]


def _parse_domain_list(*raw_sources):
    domains = []
    seen = set()
    for source in raw_sources:
        if not source:
            continue
        for item in re.split(r'[\s,;]+', str(source)):
            norm = _normalize_host_entry(item)
            if norm and norm not in seen:
                seen.add(norm)
                domains.append(norm)
    return domains


def _host_matches_pattern(candidate_netloc, pattern):
    """Check exact netloc/hostname match or wildcard subdomain (*.example.com)."""
    cand_netloc = _normalize_host_entry(candidate_netloc)
    pat = _normalize_host_entry(pattern)
    if not cand_netloc or not pat:
        return False
    cand_host = _strip_port(cand_netloc)
    pat_host = _strip_port(pat)

    # Exact match including port when pattern specifies a port
    if ':' in pat and cand_netloc == pat:
        return True
    if pat.startswith('*.'):
        suffix = pat_host[1:]  # '.techthings.it'
        bare = pat_host[2:]    # 'techthings.it'
        return cand_host == bare or cand_host.endswith(suffix)
    if ':' not in pat:
        return cand_host == pat_host
    return False


class Website(models.Model):
    _inherit = 'website'

    tt_allowed_video_domains = fields.Char(
        string='Allowed Video Playback Domains',
        default=DEFAULT_VAULT_DOMAINS,
        help=(
            'Comma-separated hostnames authorized to stream Domain-Locked Vault videos '
            '(e.g. academy.techthings.it, *.techthings.it, localhost:8069).'
        ),
    )

    def _get_allowed_video_domains(self, course_override=None, slide_override=None, request_host=None):
        self.ensure_one() if self else None
        website_domain = self.domain if self else ''
        site_allowed = self.tt_allowed_video_domains if self else DEFAULT_VAULT_DOMAINS
        sources = []
        if slide_override:
            sources.append(slide_override)
        elif course_override:
            sources.append(course_override)
        else:
            sources.append(site_allowed or DEFAULT_VAULT_DOMAINS)
        # Always trust configured Odoo website domain + current site default when no per-slide restriction overrides it
        if not slide_override and not course_override and website_domain:
            sources.append(website_domain)
        if not sources:
            sources.append(DEFAULT_VAULT_DOMAINS)
        domains = _parse_domain_list(*sources)
        if request_host and not slide_override and not course_override:
            req_norm = _normalize_host_entry(request_host)
            # Include current served host when running local dev or matching configured website base
            if _strip_port(req_norm) in ('localhost', '127.0.0.1'):
                if req_norm not in domains:
                    domains.append(req_norm)
        return domains


class SlideChannel(models.Model):
    _inherit = 'slide.channel'

    tt_allowed_video_domains = fields.Char(
        string='Course Allowed Video Domains',
        help='Optional comma-separated hostnames restricting where this course\'s protected videos can play. Uses Website default if empty.',
    )
    tt_video_watermark_enabled = fields.Boolean(
        string='Enable Student Video Watermark',
        default=True,
        help='Overlay viewer identity & domain watermark on protected videos in this course.',
    )


class Slide(models.Model):
    _inherit = 'slide.slide'

    tt_video_source_mode = fields.Selection(
        [
            ('external', 'YouTube / Vimeo / Google Drive Link'),
            ('protected', 'Techthings Domain-Locked Vault (.mp4 Upload)'),
        ],
        string='Video Source Mode',
        default='external',
        required=True,
    )
    tt_video_file = fields.Binary(
        string='Protected Video File (.mp4 / .webm)',
        attachment=True,
        help='Private video stored in Odoo filestore and delivered via domain-locked, signed HTTP range streaming.',
    )
    tt_video_filename = fields.Char(string='Video Filename')
    tt_allowed_domains = fields.Char(
        string='Allowed Playback Domains (Override)',
        help='Comma-separated domains allowed to play this lesson (e.g. academy.techthings.it, localhost:8069). Leave blank to inherit Website/Course domains.',
    )
    tt_watermark_enabled = fields.Boolean(
        string='Student Watermark',
        default=True,
        help='Display dynamic logged-in student email & domain overlay across the video player.',
    )
    tt_disable_download = fields.Boolean(
        string='Lock Download, PiP & Right-Click',
        default=True,
        help='Hide browser download/playback-rate controls, disable Picture-in-Picture, and block right-click.',
    )
    video_source_type = fields.Selection(
        selection_add=[('techthings_vault', 'Techthings Domain-Locked Vault')],
    )
    slide_type = fields.Selection(
        selection_add=[('techthings_video', 'Domain-Locked Video')],
        ondelete={'techthings_video': 'set null'},
    )

    @api.depends('slide_category', 'tt_video_source_mode', 'tt_video_filename', 'video_url')
    def _compute_video_source_type(self):
        super()._compute_video_source_type()
        for slide in self:
            if slide.slide_category == 'video' and slide.tt_video_source_mode == 'protected':
                slide.video_source_type = 'techthings_vault'

    @api.depends('slide_category', 'source_type', 'video_source_type')
    def _compute_slide_type(self):
        super()._compute_slide_type()
        for slide in self:
            if slide.slide_category == 'video' and slide.video_source_type == 'techthings_vault':
                slide.slide_type = 'techthings_video'

    def _compute_slide_icon_class(self):
        super()._compute_slide_icon_class()
        for slide in self:
            if slide.slide_type == 'techthings_video':
                slide.slide_icon_class = 'play_circle'

    @api.depends('slide_category', 'google_drive_id', 'video_source_type', 'youtube_id', 'tt_video_source_mode')
    def _compute_embed_code(self):
        super()._compute_embed_code()
        for slide in self:
            if slide.slide_category == 'video' and slide.video_source_type == 'techthings_vault':
                player_url = '/academy/video/player/%d' % slide.id
                slide.embed_code = Markup(
                    '<iframe src="%s" class="tt-vault-player-iframe" allow="autoplay; fullscreen" '
                    'allowfullscreen="true" frameborder="0" referrerpolicy="strict-origin-when-cross-origin" '
                    'aria-label="%s"></iframe>'
                ) % (player_url, _('Protected Lesson Video'))
                # Prevent third-party iframe embed snippet leaks in the Share dialog
                slide.embed_code_external = False

    def _get_vault_secret(self):
        icp = self.env['ir.config_parameter'].sudo()
        secret = icp.get_str('database.secret', '') or ''
        if not secret:
            secret = icp.get_str('web.base.url', '') or 'techthings-vault'
        return str(secret)

    def _get_vault_allowed_domains(self, request_host=None):
        self.ensure_one()
        website = self.channel_id.website_id or self.env['website'].sudo().search([], limit=1)
        if website:
            return website._get_allowed_video_domains(
                course_override=self.channel_id.tt_allowed_video_domains,
                slide_override=self.tt_allowed_domains,
                request_host=request_host,
            )
        return _parse_domain_list(self.tt_allowed_domains, self.channel_id.tt_allowed_video_domains, DEFAULT_VAULT_DOMAINS)

    def _is_vault_origin_allowed(self, request_host=None, referer=None, origin=None):
        """Verify Host + optional Referer/Origin against configured allowed domains."""
        self.ensure_one()
        allowed = self._get_vault_allowed_domains(request_host=request_host)
        if not allowed:
            return False

        # Host header must belong to allowed domains
        if request_host and not any(_host_matches_pattern(request_host, pat) for pat in allowed):
            return False

        # If browser sends Origin, it must match an allowed domain
        if origin and origin.lower() != 'null':
            if not any(_host_matches_pattern(origin, pat) for pat in allowed):
                return False

        # If Referer is present, its host must match an allowed domain
        if referer:
            if not any(_host_matches_pattern(referer, pat) for pat in allowed):
                return False

        return True

    def _generate_vault_token(self, user_id, host, ttl_seconds=7200):
        self.ensure_one()
        exp = int(time.time()) + int(ttl_seconds)
        norm_host = _strip_port(_normalize_host_entry(host))
        payload = f"{self.id}:{int(user_id)}:{norm_host}:{exp}"
        sig = hmac.new(
            self._get_vault_secret().encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256,
        ).hexdigest()
        token_raw = f"{exp}.{sig}"
        return base64.urlsafe_b64encode(token_raw.encode('ascii')).decode('ascii').rstrip('=')

    def _verify_vault_token(self, token, user_id, host):
        self.ensure_one()
        if not token:
            return False
        try:
            padded = token + '=' * (-len(token) % 4)
            decoded = base64.urlsafe_b64decode(padded.encode('ascii')).decode('ascii')
            exp_str, sig = decoded.split('.', 1)
            exp = int(exp_str)
        except (ValueError, UnicodeDecodeError):
            return False

        if exp < int(time.time()):
            return False

        norm_host = _strip_port(_normalize_host_entry(host))
        payload = f"{self.id}:{int(user_id)}:{norm_host}:{exp}"
        expected_sig = hmac.new(
            self._get_vault_secret().encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(sig, expected_sig)

    def _has_vault_playback_access(self):
        """Enforce Odoo enrollment, preview, or instructor rights."""
        self.ensure_one()
        if not self.exists() or not self.active or self.video_source_type != 'techthings_vault':
            return False
        if not self.website_published and not self.channel_id.can_upload:
            return False
        return bool(self.is_preview or self.channel_id.is_member or self.channel_id.can_upload)
