"""Serve the same SPA shell with verified identity, metadata and real HTTP status."""
import html
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote, urlsplit
from xml.etree.ElementTree import Element, SubElement, tostring

from app.core.config import get_settings
from app.repositories import pages as repository

PAGES = {
    '/': ('راد | از فرم تا احساس حرکت', True),
    '/shoes': ('راد | کشف و مقایسه کفش', True),
    '/brands': ('راد | برندها', True),
    '/categories': ('راد | دسته‌های کفش', True),
    '/about': ('راد | درباره ما', True),
    '/finder': ('راد | کفش مناسب من', False),
    '/compare': ('راد | مقایسه کفش‌ها', False),
    '/compare/select': ('راد | انتخاب کفش برای مقایسه', False),
    '/semantic-search': ('راد | جست‌وجوی معنایی', False),
    '/admin': ('راد | مدیریت', False),
}
DESCRIPTION = 'کشف و مقایسه کفش با اندازه‌گیری‌های واقعی، مشخصات مستند و شواهد قیمت فروشگاه‌ها.'


def site_origin():
    settings = get_settings()
    value = settings.public_site_url or (settings.cors_origins[0] if settings.cors_origins else '')
    url = urlsplit(value)
    if (url.scheme not in {'http', 'https'} or not url.hostname or '*' in value
            or url.username or url.password or url.path not in {'', '/'} or url.query or url.fragment):
        raise ValueError('public_site_origin_invalid')
    return value.rstrip('/')


@lru_cache(maxsize=2)
def shell(path: str, modified: int):
    return Path(path).read_text()


def render(session, path):
    status, indexable = 200, False
    title, description = 'راد | این مسیر پیدا نشد', DESCRIPTION
    if path in PAGES:
        title, indexable = PAGES[path]
    elif path.startswith('/admin/'):
        title = PAGES['/admin'][0]
    elif re.fullmatch(r'/shoes/[a-z0-9-]{1,240}(?:/evidence)?', path):
        evidence = path.endswith('/evidence')
        row = repository.product(session, path.split('/')[2])
        if row:
            title, indexable = (f'شواهد کیفیت و قیمت {row.name} | راد', False) if evidence else (f'{row.name} | راد', True)
            description = f'بررسی {row.name}؛ مشخصات، اندازه‌گیری‌ها، رنگ‌ها و شواهد قیمت فروشگاه‌ها در راد.'
        else:
            status = 404
    else:
        status = 404
    template = get_settings().frontend_shell_path
    document = shell(str(template), template.stat().st_mtime_ns)
    document = re.sub(r'<title>.*?</title>', '<title>' + html.escape(title) + '</title>', document, flags=re.S)
    document = re.sub(r'<meta\s+name="description"\s+content="[^"]*"\s*/?>',
                      '<meta name="description" content="' + html.escape(description, quote=True) + '">', document)
    canonical = html.escape(site_origin() + quote(path, safe='/-'), quote=True)
    metadata = '<link rel="canonical" href="' + canonical + '">'
    metadata += '<meta name="robots" content="' + ('index,follow' if indexable else 'noindex,follow') + '">'
    return document.replace('</head>', metadata + '</head>'), status


def sitemap(session):
    slugs = repository.slugs(session)
    if len(slugs) + len(PAGES) > 50_000:
        raise ValueError('sitemap_requires_pagination')
    origin = site_origin()
    root = Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    paths = [p for p, (_, indexable) in PAGES.items() if indexable] + ['/shoes/' + slug for slug in slugs]
    for path in paths:
        SubElement(SubElement(root, 'url'), 'loc').text = origin + path
    return tostring(root, encoding='utf-8', xml_declaration=True)
