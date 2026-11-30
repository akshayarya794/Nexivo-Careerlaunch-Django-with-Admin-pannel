import urllib.parse
from django.core.exceptions import ValidationError

ALLOWED_VIDEO_HOSTS = {
    'youtube.com',
    'www.youtube.com',
    'm.youtube.com',
    'youtu.be',
    'www.youtube-nocookie.com',
    'vimeo.com',
    'www.vimeo.com',
    'player.vimeo.com',
}


def validate_video_embed_url(value):
    """
    Validates that a video embed URL uses HTTPS and points to an approved video provider (YouTube or Vimeo).
    Rejects insecure schemes, unknown hosts, and invalid URL formats.
    """
    if not value:
        return

    value = value.strip()
    try:
        parsed = urllib.parse.urlparse(value)
    except Exception:
        raise ValidationError("Invalid video URL format.")

    if parsed.scheme.lower() != 'https':
        raise ValidationError("Video embed URLs must use HTTPS.")

    hostname = (parsed.hostname or '').lower()
    if not hostname:
        raise ValidationError("Video URL is missing a valid hostname.")

    if hostname not in ALLOWED_VIDEO_HOSTS:
        raise ValidationError(
            f"Unsupported video host '{hostname}'. Only YouTube and Vimeo video URLs are permitted."
        )

