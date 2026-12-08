"""Read-only diagnostics. No data imports, migrations, model downloads or AI calls."""
import argparse
import json
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))


def main():
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    from app.core.config import get_settings, validate_runtime

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', action='store_true', help='Read configured DB connectivity/head/counts')
    parser.add_argument('--semantic', action='store_true', help='Load cached pinned query models; no network or writes')
    args = parser.parse_args()
    settings = get_settings()
    cfg = Config(str(ROOT / 'alembic.ini'))
    cfg.set_main_option('script_location', str(ROOT / 'backend/alembic'))
    expected = ScriptDirectory.from_config(cfg).get_current_head()
    report = dict(paid_calls=0, database_checked=False, migration_expected=expected,
        ai_configured=bool(settings.metis_api_key.get_secret_value()),
        ai_operational='unverified_without_explicit_live_eval',
        e5_assets_present=(settings.embedding_cache_dir / 'e5').is_dir(), clip_assets_present=(settings.embedding_cache_dir / 'model').is_dir(),
        environment=settings.environment, limits=dict(input_token_upper_bound=settings.ai_input_token_budget,
            output_tokens=settings.ai_max_output_tokens, calls_per_operation=settings.ai_max_calls_per_operation,
            provider_concurrency=settings.ai_max_concurrency, timeout_seconds=settings.metis_timeout_seconds,
            generation_timeout_seconds=settings.metis_generation_timeout_seconds))
    try:
        validate_runtime(settings)
        report['configuration_valid'] = True
    except RuntimeError as error:
        report.update(configuration_valid=False, error_category=str(error))
    report['libraries'] = {}
    if args.semantic:
        from app.embeddings.runtime import initialize
        try:
            report['semantic'] = initialize()
        except RuntimeError as error:
            report['semantic'] = dict(status='unavailable', reason=str(error))
    for package in ['fastapi', 'sqlalchemy', 'langchain-openai', 'langgraph', 'pgvector']:
        try:
            report['libraries'][package] = version(package)
        except PackageNotFoundError:
            report['libraries'][package] = 'missing'
    if args.database:
        from app.db.session import engine
        from sqlalchemy import text
        try:
            with engine.connect() as connection:
                report.update(database_checked=True, database_available=True,
                    migration_actual=connection.scalar(text('SELECT version_num FROM alembic_version')),
                    catalog_count=connection.scalar(text('SELECT count(*) FROM shoes')),
                    vector_extension=connection.scalar(text("SELECT extversion FROM pg_extension WHERE extname='vector'")))
                report['migration_current'] = report['migration_actual'] == expected
        except Exception as error:
            report.update(database_checked=True, database_available=False, database_error_type=type(error).__name__)
    print(json.dumps(report, indent=2))
    return int(not report['configuration_valid']
               or args.semantic and report['semantic']['status'] != 'ready'
               or args.database and not (report.get('database_available') and report.get('migration_current')))


if __name__ == '__main__':
    raise SystemExit(main())
