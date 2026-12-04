"""Deterministic in-panel policy assessments, never external notifications or model judges."""
from app.services.observability_metrics import DEFINITIONS

POLICY = dict(version='rad-sli-policy-v2', status='provisional_engineering_targets_not_industry_thresholds',
              minimum_samples=30, latency_p95_ms=10000)
ACTIONS = {
    'availability': 'traceهای خطای HTTP را باز کن و مرحلهٔ خطا را بررسی کن.',
    'grounding_acceptance': 'response_validation و نوع خطای شواهد را بررسی کن؛ guard را حذف نکن.',
    'fallback_rate': 'trace مسیر RAG را برای خطای provider، ساخت context یا اعتبارسنجی باز کن.',
    'capacity_rejection': 'سهمیه، تعداد پذیرش‌ها و خطای CONCURRENCY_LIMIT را بررسی کن؛ بدون اندازه‌گیری سقف را زیاد نکن.',
    'trace_health': 'رویداد حذف‌شده و span ناتمام را بررسی کن؛ این نسبت پوشش کل ترافیک نیست.',
    'token_coverage': 'گزارش usage مدل و فراخوانی‌های ناموفق را بررسی کن؛ مقدار نامعلوم را صفر نگیر.',
    'provider_success': 'نوع خطای تماس مدل و زمان llm_structured را بررسی کن.',
    'intent_acceptance': 'intent_validation را با eval دارای جواب مرجع بررسی کن؛ عبور از guard دقت زبان طبیعی نیست.',
}


def assess(stats, health, complete=True):
    checks = {}
    for definition in DEFINITIONS:
        if definition['target'] is None:
            continue
        key = definition['key']
        metric = (stats or {}).get(key) or {}
        numerator, denominator = metric.get('numerator', 0), metric.get('denominator', 0)
        status = ('unavailable' if not complete or stats is None else 'insufficient_data'
                  if denominator < definition['minimum'] else 'ok')
        if status == 'ok':
            # Exact counts, not a rounded percentage that could hide a breach.
            good = (100*numerator <= definition['target']*denominator if definition['direction'] == 'lte'
                    else 100*numerator >= definition['target']*denominator)
            status = 'ok' if good else 'breach'
        checks[key] = dict(key=key,title=definition['title'],status=status,minimum=definition['minimum'],
            numerator=numerator,denominator=denominator,value=metric.get('value'),threshold=definition['target'],
            direction=definition['direction'],scope='selected_public_window',action=ACTIONS[key])
    for operation in ['search', 'advisor', 'explanation']:
        row = (stats or {}).get('latency', {}).get(operation, {})
        count, value = row.get('n', 0), row.get('p95_ms')
        status = ('unavailable' if not complete or stats is None else 'insufficient_data'
                  if count < POLICY['minimum_samples'] or value is None else
                  'breach' if value > POLICY['latency_p95_ms'] else 'ok')
        key = 'latency_' + operation
        checks[key] = dict(key=key,title='p95 · '+operation,status=status,minimum=POLICY['minimum_samples'],
            numerator=None,denominator=count,value=value,threshold=POLICY['latency_p95_ms'],direction='lte',
            scope='successful_http_operation_including_cached_polls' if operation == 'explanation' else 'successful_http_operation',
            action='گزارش مرحله‌ها و trace نمونه را بررسی کن؛ زمان‌های تو‌در‌تو را جمع نزن.')
    failures, attempts = health.get('failed', 0), health.get('attempted', 0)
    checks['persistence'] = dict(key='persistence',title='خطای ذخیرهٔ trace',
        status='breach' if failures else 'ok' if attempts else 'insufficient_data',
        numerator=failures,denominator=attempts,value=failures,threshold=0,direction='lte',minimum=1,
        scope='current_process_since_restart',action='اتصال و ظرفیت pool دیتابیس را بررسی کن؛ این شمارنده پوشش همهٔ workerها نیست.')
    active = sum(c['status'] == 'breach' for c in checks.values())
    uncertain = sum(c['status'] in {'insufficient_data', 'unavailable'} for c in checks.values())
    return dict(version=POLICY['version'],overall='attention' if active else 'insufficient_data' if uncertain else 'ok',
                active_count=active,uncertain_count=uncertain,checks=checks,
                delivery='in_panel_only_no_external_notifications')
