"""Read-only HTTPS smoke gate; no login, provider, mutation, credential or insecure TLS."""
import argparse
import html
import json
from urllib.parse import urlsplit
from xml.etree import ElementTree

import httpx


def verify(base_url, product_slug, *, transport=None):
    url = urlsplit(base_url)
    if (url.scheme != 'https' or not url.hostname or url.username or url.password
            or url.path not in {'', '/'} or url.query or url.fragment):
        raise ValueError('release_gate_requires_public_https_origin')
    if not product_slug or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in product_slug):
        raise ValueError('invalid_product_slug')
    origin = base_url.rstrip('/')
    paths = ['/api/health', '/api/ready', '/api/shoes/' + product_slug,
             '/shoes/' + product_slug, '/this-route-must-not-exist', '/robots.txt', '/sitemap.xml']
    results = {}
    with httpx.Client(base_url=origin, timeout=20, follow_redirects=False,
                      trust_env=False, transport=transport) as client:
        for path in paths:
            with client.stream('GET', path, headers={'DNT': '1'}) as response:
                body = bytearray()
                for chunk in response.iter_bytes():
                    body.extend(chunk)
                    if len(body) > 2_000_000:
                        raise ValueError('release_response_too_large')
                results[path] = (response.status_code, dict(response.headers), bytes(body))
    for path, (status, headers, body) in results.items():
        expected = 404 if path == '/this-route-must-not-exist' else 200
        if status != expected:
            raise ValueError('unexpected_http_status:' + path)
        if headers.get('x-content-type-options') != 'nosniff' or headers.get('x-frame-options') != 'DENY':
            raise ValueError('missing_security_headers:' + path)
    ready = json.loads(results['/api/ready'][2])
    if (ready.get('status') != 'ready' or ready.get('shoes', 0) <= 0
            or ready.get('semantic') != dict(required=True, status='ready')):
        raise ValueError('semantic_or_catalog_not_ready')
    product = json.loads(results['/api/shoes/' + product_slug][2])
    page = results['/shoes/' + product_slug][2].decode()
    name = product['summary']['name']
    if html.escape(name) + ' | راد</title>' not in page or origin + '/shoes/' + product_slug not in page:
        raise ValueError('product_metadata_mismatch')
    if 'script-src' not in results['/shoes/' + product_slug][1].get('content-security-policy', ''):
        raise ValueError('html_csp_missing')
    if 'noindex,follow' not in results['/this-route-must-not-exist'][2].decode():
        raise ValueError('not_found_not_noindexed')
    if not results['/robots.txt'][1].get('content-type', '').startswith('text/plain'):
        raise ValueError('robots_not_text')
    if 'Sitemap: ' + origin + '/sitemap.xml' not in results['/robots.txt'][2].decode():
        raise ValueError('robots_sitemap_origin_mismatch')
    sitemap = ElementTree.fromstring(results['/sitemap.xml'][2])
    if sitemap.tag != '{http://www.sitemaps.org/schemas/sitemap/0.9}urlset':
        raise ValueError('invalid_sitemap')
    return dict(status='pass', requests=len(results), paid_calls=0,
                limitation='Does not verify DB permissions, backups, load capacity or live model quality.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', required=True)
    parser.add_argument('--product', required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.base_url, args.product)))


if __name__ == '__main__':
    main()
