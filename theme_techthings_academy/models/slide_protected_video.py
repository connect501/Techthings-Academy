import base64
import hashlib
import hmac
import logging
import os
import re
import shutil
import subprocess
import tempfile
import time
from urllib.parse import urlparse

from markupsafe import Markup

from odoo import _, api, fields, models


_logger = logging.getLogger(__name__)

DEFAULT_VAULT_DOMAINS = 'localhost, 127.0.0.1, techthings.it, *.techthings.it'
INLINE_COMPRESS_LIMIT_BYTES = 25 * 1024 * 1024  # 25 MB inline threshold; larger uploads queue cleanly to cron

COMPRESSION_PRESETS = {
    'high_720p': {'max_h': 720, 'crf': '27', 'audio_b': '96k', 'label': '720p Standard HD'},
    'balanced_1080p': {'max_h': 1080, 'crf': '25', 'audio_b': '128k', 'label': '1080p Crisp Screen Text'},
    'ultra_light_480p': {'max_h': 480, 'crf': '28', 'audio_b': '64k', 'label': '480p Low-Bandwidth Saver'},
}


def _format_byte_size(num_bytes):
    if not num_bytes or num_bytes <= 0:
        return '0 B'
    size = float(num_bytes)
    for unit in ('B', 'KB', 'MB', 'GB'):
        if size < 1024.0 or unit == 'GB':
            return f"{size:.1f} {unit}" if unit != 'B' else f"{int(size)} B"
        size /= 1024.0
    return f"{num_bytes} B"


def _binary_to_bytes(val):
    if not val:
        return b''
    if isinstance(val, (bytes, bytearray, memoryview)):
        return bytes(val)
    if hasattr(val, 'content'):
        return bytes(val.content)
    if isinstance(val, str):
        return base64.b64decode(val)
    return bytes(val)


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
    tt_domain_lock_enabled = fields.Boolean(
        string='Enable Domain Lock',
        default=True,
        help='Block external domains and unauthorized referrers/embeds from playing vault videos.',
    )
    tt_domain_logging_enabled = fields.Boolean(
        string='Log Video Domain Access & Blocks',
        default=True,
        help='Record allowed video streams and blocked (HTTP 403) external domain attempts in Odoo.',
    )
    tt_auto_compress_video = fields.Boolean(
        string='Auto-Shrink Uploaded Videos',
        default=True,
        help='Automatically re-encode uploaded .mp4/.mov/.webm lesson videos with FFmpeg H.264 +faststart to save disk and student bandwidth.',
    )
    tt_video_compression_preset = fields.Selection(
        [
            ('high_720p', '720p Standard HD (Recommended, Lowest Balanced Bandwidth)'),
            ('balanced_1080p', '1080p Sharp Screen Capture (Best for Code/ERP UI)'),
            ('ultra_light_480p', '480p Mobile Saver (Minimum File Size)'),
        ],
        string='Default Compression Quality',
        default='high_720p',
        required=True,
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


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    tt_domain_lock_enabled = fields.Boolean(
        related='website_id.tt_domain_lock_enabled',
        readonly=False,
    )
    tt_allowed_video_domains = fields.Char(
        related='website_id.tt_allowed_video_domains',
        readonly=False,
    )
    tt_domain_logging_enabled = fields.Boolean(
        related='website_id.tt_domain_logging_enabled',
        readonly=False,
    )
    tt_auto_compress_video = fields.Boolean(
        related='website_id.tt_auto_compress_video',
        readonly=False,
    )
    tt_video_compression_preset = fields.Selection(
        related='website_id.tt_video_compression_preset',
        readonly=False,
    )


class AcademyVideoAccessLog(models.Model):
    _name = 'academy.video.access.log'
    _description = 'Protected Video Domain & Playback Access Log'
    _order = 'create_date desc, id desc'

    slide_id = fields.Many2one('slide.slide', string='Video Lesson', ondelete='set null', index=True)
    channel_id = fields.Many2one('slide.channel', related='slide_id.channel_id', store=True, string='Course')
    user_id = fields.Many2one('res.users', string='Viewer / Student', ondelete='set null')
    status = fields.Selection(
        [
            ('allowed', 'Allowed Playback'),
            ('blocked_domain', 'Blocked: Unauthorized Domain'),
            ('blocked_hotlink', 'Blocked: Direct Download / Cross-Site'),
            ('blocked_token', 'Blocked: Invalid / Expired Token'),
            ('blocked_access', 'Blocked: Not Enrolled'),
        ],
        string='Status',
        required=True,
        index=True,
    )
    request_host = fields.Char(string='Request Host')
    referer = fields.Char(string='Referer URL')
    origin = fields.Char(string='Origin Header')
    remote_ip = fields.Char(string='Visitor IP')
    reason = fields.Char(string='Details')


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
    tt_compress_on_upload = fields.Boolean(
        string='Auto-Shrink Video Size (FFmpeg)',
        default=True,
        help='Automatically shrink heavy recorded videos to fast-loading H.264 MP4 when uploaded.',
    )
    tt_compression_preset = fields.Selection(
        [
            ('inherit', 'Use Website Default (Recommended)'),
            ('high_720p', '720p Standard HD (Lowest Balanced Bandwidth)'),
            ('balanced_1080p', '1080p Sharp Screen Capture (Best for Code/ERP UI)'),
            ('ultra_light_480p', '480p Mobile Saver (Minimum File Size)'),
        ],
        string='Quality / Shrink Preset',
        default='inherit',
        required=True,
    )
    tt_video_compression_status = fields.Selection(
        [
            ('none', 'Not Checked'),
            ('pending', 'Queued for Background Shrink'),
            ('compressed', 'Shrunk & Web-Optimized'),
            ('skipped', 'Already Optimal / Skipped'),
            ('failed', 'Compression Failed (Original Kept)'),
        ],
        string='Shrink Status',
        default='none',
        readonly=True,
        copy=False,
    )
    tt_video_original_size = fields.Char(string='Original Size', readonly=True, copy=False)
    tt_video_compressed_size = fields.Char(string='Optimized Size', readonly=True, copy=False)
    tt_video_compression_note = fields.Char(string='Shrink Details', readonly=True, copy=False)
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

    def _is_vault_domain_lock_active(self):
        self.ensure_one()
        website = self.channel_id.website_id or self.env['website'].sudo().search([], limit=1)
        if self.tt_allowed_domains or self.channel_id.tt_allowed_video_domains:
            return True
        return bool(website.tt_domain_lock_enabled) if website else True

    def _is_vault_origin_allowed(self, request_host=None, referer=None, origin=None):
        """Verify Host + optional Referer/Origin against configured allowed domains."""
        self.ensure_one()
        if not self._is_vault_domain_lock_active():
            return True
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

    def _get_effective_compression_preset(self):
        self.ensure_one()
        if self.tt_compression_preset and self.tt_compression_preset != 'inherit':
            return self.tt_compression_preset
        website = self.channel_id.website_id or self.env['website'].sudo().search([], limit=1)
        if website and website.tt_video_compression_preset in COMPRESSION_PRESETS:
            return website.tt_video_compression_preset
        return 'high_720p'

    def _should_auto_compress_on_save(self):
        self.ensure_one()
        if not self.tt_compress_on_upload or self.slide_category != 'video' or self.tt_video_source_mode != 'protected':
            return False
        if not self.tt_video_file:
            return False
        website = self.channel_id.website_id or self.env['website'].sudo().search([], limit=1)
        if website and not website.tt_auto_compress_video:
            return False
        return True

    def _get_video_source_attachment(self):
        self.ensure_one()
        return self.env['ir.attachment'].sudo().search([
            ('res_model', '=', 'slide.slide'),
            ('res_id', '=', self.id),
            ('res_field', '=', 'tt_video_file'),
        ], limit=1)

    def _estimate_video_size_bytes(self):
        self.ensure_one()
        att = self._get_video_source_attachment()
        if att and att.file_size:
            return int(att.file_size)
        val = self.tt_video_file
        if val:
            if hasattr(val, 'size'):
                return int(val.size)
            return len(_binary_to_bytes(val))
        return 0

    def _handle_post_upload_compression(self):
        cron = self.env.ref('theme_techthings_academy.ir_cron_compress_vault_videos', raise_if_not_found=False)
        for slide in self:
            if not slide._should_auto_compress_on_save():
                continue
            est_size = slide._estimate_video_size_bytes()
            if est_size > INLINE_COMPRESS_LIMIT_BYTES:
                slide.with_context(skip_video_compress=True).write({
                    'tt_video_compression_status': 'pending',
                    'tt_video_original_size': _format_byte_size(est_size),
                    'tt_video_compression_note': _(
                        'Queued (>25 MB): FFmpeg will shrink this video in the background shortly.'
                    ),
                })
                if cron:
                    cron.sudo()._trigger()
            else:
                slide._compress_protected_video(keep_original_if_larger=True)

    @api.model_create_multi
    def create(self, vals_list):
        slides = super().create(vals_list)
        if not self.env.context.get('skip_video_compress'):
            uploaded = slides.filtered(lambda s: s.tt_video_file and s.tt_video_source_mode == 'protected')
            if uploaded:
                uploaded._handle_post_upload_compression()
        return slides

    def write(self, vals):
        res = super().write(vals)
        if not self.env.context.get('skip_video_compress') and 'tt_video_file' in vals:
            uploaded = self.filtered(lambda s: s.tt_video_file and s.tt_video_source_mode == 'protected')
            if uploaded:
                uploaded._handle_post_upload_compression()
        return res

    def action_compress_protected_video(self):
        """Manual button action to immediately shrink/optimize uploaded lesson video."""
        for slide in self:
            if slide.slide_category == 'video' and slide.tt_video_source_mode == 'protected' and slide.tt_video_file:
                slide._compress_protected_video(keep_original_if_larger=True)
        return True

    def _compress_protected_video(self, keep_original_if_larger=True):
        """Re-encode tt_video_file using FFmpeg H.264 + AAC +faststart to shrink heavy recordings."""
        self.ensure_one()
        ffmpeg_bin = shutil.which('ffmpeg')
        if not ffmpeg_bin:
            self.with_context(skip_video_compress=True).write({
                'tt_video_compression_status': 'skipped',
                'tt_video_compression_note': _('FFmpeg not found on server; kept original uploaded file.'),
            })
            return False

        preset_key = self._get_effective_compression_preset()
        preset = COMPRESSION_PRESETS.get(preset_key, COMPRESSION_PRESETS['high_720p'])
        att = self._get_video_source_attachment()
        src_disk_path = att._full_path(att.store_fname) if att and att.store_fname else None

        with tempfile.TemporaryDirectory() as tmpdir:
            ext = os.path.splitext(self.tt_video_filename or (att.name if att else '') or 'video.mp4')[1] or '.mp4'
            if src_disk_path and os.path.isfile(src_disk_path):
                in_path = src_disk_path
                orig_size = os.path.getsize(src_disk_path)
            else:
                raw_data = _binary_to_bytes(att.raw if (att and att.raw) else self.tt_video_file)
                orig_size = len(raw_data)
                in_path = os.path.join(tmpdir, f'input{ext}')
                with open(in_path, 'wb') as f:
                    f.write(raw_data)

            out_path = os.path.join(tmpdir, 'compressed.mp4')
            max_h = preset['max_h']
            # Ensure even width/height at or below max_h without ever upscaling smaller captures
            vf_expr = f"scale=trunc(iw*min(1\\,{max_h}/ih)/2)*2:trunc(ih*min(1\\,{max_h}/ih)/2)*2"
            cmd = [
                ffmpeg_bin, '-y',
                '-i', in_path,
                '-vf', vf_expr,
                '-c:v', 'libx264',
                '-preset', 'medium',
                '-crf', preset['crf'],
                '-pix_fmt', 'yuv420p',
                '-c:a', 'aac',
                '-b:a', preset['audio_b'],
                '-movflags', '+faststart',
                out_path,
            ]
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            except (subprocess.SubprocessError, OSError) as exc:
                _logger.warning("Video compression error for slide %s: %s", self.id, exc)
                self.with_context(skip_video_compress=True).write({
                    'tt_video_compression_status': 'failed',
                    'tt_video_original_size': _format_byte_size(orig_size),
                    'tt_video_compression_note': str(exc)[:180],
                })
                return False

            if proc.returncode != 0 or not os.path.isfile(out_path):
                err_tail = (proc.stderr or 'FFmpeg conversion error').strip().splitlines()[-1][:180]
                _logger.warning("FFmpeg returned %s for slide %s: %s", proc.returncode, self.id, err_tail)
                self.with_context(skip_video_compress=True).write({
                    'tt_video_compression_status': 'failed',
                    'tt_video_original_size': _format_byte_size(orig_size),
                    'tt_video_compression_note': err_tail,
                })
                return False

            new_size = os.path.getsize(out_path)
            if keep_original_if_larger and new_size >= orig_size:
                self.with_context(skip_video_compress=True).write({
                    'tt_video_compression_status': 'skipped',
                    'tt_video_original_size': _format_byte_size(orig_size),
                    'tt_video_compressed_size': _format_byte_size(orig_size),
                    'tt_video_compression_note': _(
                        'Already optimal (%s): %s output (%s) was not smaller.'
                    ) % (_format_byte_size(orig_size), preset['label'], _format_byte_size(new_size)),
                })
                return True

            with open(out_path, 'rb') as out_fh:
                new_b64 = base64.b64encode(out_fh.read()).decode('ascii')

            base_name = os.path.splitext(self.tt_video_filename or f'lesson_{self.id}')[0]
            pct_saved = max(0.0, (1.0 - (new_size / float(orig_size or 1))) * 100.0)
            self.with_context(skip_video_compress=True).write({
                'tt_video_file': new_b64,
                'tt_video_filename': f"{base_name}.mp4",
                'tt_video_compression_status': 'compressed',
                'tt_video_original_size': _format_byte_size(orig_size),
                'tt_video_compressed_size': f"{_format_byte_size(new_size)} (-{pct_saved:.0f}%)",
                'tt_video_compression_note': _(
                    '%s: shrunk from %s to %s (saved %.0f%%) with +faststart streaming.'
                ) % (preset['label'], _format_byte_size(orig_size), _format_byte_size(new_size), pct_saved),
            })
            return True

    @api.model
    def _cron_compress_pending_videos(self, limit=4):
        """Process queued heavy videos (>25 MB) cleanly in the background."""
        pending = self.sudo().search([
            ('slide_category', '=', 'video'),
            ('tt_video_source_mode', '=', 'protected'),
            ('tt_video_compression_status', '=', 'pending'),
            ('tt_video_file', '!=', False),
        ], order='write_date asc, id asc', limit=limit)
        for slide in pending:
            try:
                slide._compress_protected_video(keep_original_if_larger=True)
                self.env.cr.commit()
            except Exception as exc:
                self.env.cr.rollback()
                _logger.exception("Cron video compression failed for slide %s: %s", slide.id, exc)
                slide.with_context(skip_video_compress=True).write({
                    'tt_video_compression_status': 'failed',
                    'tt_video_compression_note': str(exc)[:180],
                })
                self.env.cr.commit()
