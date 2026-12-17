"""Engineering freshness objectives, separate from inferred stock or authenticity."""


def buying_health(products, linked, eligible):
    priority = sorted(products, key=lambda p: (-(p['score'] or 0), p['id']))[:20]
    ids = {p['id'] for p in priority}
    fresh = len(ids & eligible)
    ratio = fresh / len(ids) if ids else None
    alerts = []
    if products and not eligible:
        alerts.append(dict(code='no_fresh_domestic_observations', severity='critical',
                           message='هیچ مشاهدهٔ تازه و معتبر خرید داخلی نداریم؛ منابع باید دوباره بررسی شوند.'))
    if ratio is not None and ratio < .8:
        alerts.append(dict(code='priority_coverage_below_target', severity='warning',
                           message='پوشش خرید تازهٔ مدل‌های اولویت‌دار کمتر از هدف 80 درصد است.'))
    return dict(version='buying-health-v1', priority_models=len(ids), priority_linked=len(ids & linked),
                priority_fresh=fresh, priority_fresh_ratio=ratio, target_ratio=.8,
                status='critical' if products and not eligible else 'warning' if alerts else 'healthy',
                alerts=alerts, priority=[dict(id=p['id'], name=p['name'], linked=p['id'] in linked,
                                             fresh=p['id'] in eligible) for p in priority],
                definition='Top 20 by stored catalog score/id; engineering target, not user demand or stock verification.')
