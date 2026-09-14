import re
from django import template

register = template.Library()

@register.filter(name='to_embed_url')
def to_embed_url(url):
    if not url:
        return ''

    url = url.strip()

    # YouTube: youtu.be/<id>
    match_short = re.search(r'youtu\.be/([a-zA-Z0-9_\-]+)', url)
    if match_short:
        return f"https://www.youtube.com/embed/{match_short.group(1)}?rel=0&modestbranding=1"

    # YouTube: youtube.com/watch?v=<id>
    match_watch = re.search(r'youtube\.com/watch\?v=([a-zA-Z0-9_\-]+)', url)
    if match_watch:
        return f"https://www.youtube.com/embed/{match_watch.group(1)}?rel=0&modestbranding=1"

    # YouTube: youtube.com/embed/<id>
    match_embed = re.search(r'youtube\.com/embed/([a-zA-Z0-9_\-]+)', url)
    if match_embed:
        return f"https://www.youtube.com/embed/{match_embed.group(1)}?rel=0&modestbranding=1"

    # Vimeo: vimeo.com/<id>
    match_vimeo = re.search(r'vimeo\.com/(?:video/)?([0-9]+)', url)
    if match_vimeo:
        return f"https://player.vimeo.com/video/{match_vimeo.group(1)}"

    return url
