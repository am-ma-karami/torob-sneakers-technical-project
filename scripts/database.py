"""Private logical PostgreSQL backups; explicit, non-destructive empty-DB restore.

Uses installed PostgreSQL clients, psycopg and python-dotenv. No API/provider calls.
Run from any directory. Passwords never appear in argv, receipts or error output.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from dotenv import dotenv_values
from psycopg import sql
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
TABLES = """
SELECT n.nspname, c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
WHERE c.relkind IN ('r','p') AND n.nspname NOT IN ('pg_catalog','information_schema')
AND n.nspname NOT LIKE 'pg_toast%%' AND n.nspname NOT LIKE 'pg_temp%%'
AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.classid='pg_class'::regclass
AND d.objid=c.oid AND d.deptype='e') ORDER BY 1,2
"""
# Any user object makes a target occupied, even when every table has zero rows.
OCCUPIED = """
SELECT EXISTS(SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
WHERE n.nspname NOT IN ('pg_catalog','information_schema') AND n.nspname NOT LIKE 'pg_%%'
AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.classid='pg_class'::regclass
AND d.objid=c.oid AND d.deptype='e'))
OR EXISTS(SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
WHERE n.nspname NOT IN ('pg_catalog','information_schema') AND n.nspname NOT LIKE 'pg_%%'
AND NOT EXISTS(SELECT 1 FROM pg_depend d WHERE d.classid='pg_proc'::regclass
AND d.objid=p.oid AND d.deptype='e'))
OR EXISTS(SELECT 1 FROM pg_namespace WHERE nspname NOT IN ('public','pg_catalog','information_schema')
AND nspname NOT LIKE 'pg_%%')
"""


class Failure(Exception):
    pass


def config(env_file: Path) -> dict:
    # An explicit target file is self-contained, never accidentally overlaid by
    # the operator's source DATABASE_URL environment variable.
    values = dotenv_values(env_file, interpolate=False)
    raw = values.get('MIGRATION_DATABASE_URL') or values.get('DATABASE_URL')
    if not raw:
        raise Failure('Set DATABASE_URL (owner/backup identity) in the selected private env file.')
    try:
        url = make_url(raw)
        if (url.get_backend_name() != 'postgresql' or not url.database or not url.username
                or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_-]*', url.database)):
            raise ValueError()
        allowed = {'sslmode', 'sslrootcert', 'sslcert', 'sslkey', 'channel_binding'}
        if set(url.query) - allowed:
            raise ValueError()
        return dict(host=url.host or 'localhost', port=url.port or 5432, dbname=url.database,
                    user=url.username, password=url.password or '', **dict(url.query))
    except (ValueError, TypeError):
        raise Failure('Invalid PostgreSQL URL or unsupported URL options; use a full-database owner URL.') from None


def client(tool: str) -> str:
    binary = str(Path(os.environ['PG_BIN']) / tool) if os.environ.get('PG_BIN') else shutil.which(tool)
    if not binary or not Path(binary).is_file():
        raise Failure(f'Install PostgreSQL client tools or set PG_BIN. Missing {tool}.')
    return binary


def pg_env(connection: dict | None = None) -> dict:
    # Ignore ambient libpq routing/role/session settings. Do not copy URL secrets to argv.
    env = {k: v for k, v in os.environ.items() if not k.startswith('PG')}
    env['PGCONNECT_TIMEOUT'] = '10'
    if connection:
        names = dict(host='PGHOST', port='PGPORT', dbname='PGDATABASE', user='PGUSER',
                     password='PGPASSWORD', sslmode='PGSSLMODE', sslrootcert='PGSSLROOTCERT',
                     sslcert='PGSSLCERT', sslkey='PGSSLKEY', channel_binding='PGCHANNELBINDING')
        env.update({names[k]: str(v) for k, v in connection.items()})
    return env


def run(tool: str, args: list[str], connection=None, output=None) -> bytes:
    result = subprocess.run([client(tool), *args], env=pg_env(connection),
                            stdout=output or subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if result.returncode:
        # libpq diagnostics can contain connection strings or private SQL literals.
        raise Failure(f'{tool} failed (exit {result.returncode}); check server/tool versions, permissions and disk.')
    return result.stdout or b''


def major(version: str) -> int:
    match = re.search(r'(?:PostgreSQL\)?\s+)(\d+)\.', version)
    if not match:
        raise Failure('Could not read PostgreSQL client version.')
    return int(match[1])


def connect(connection: dict):
    return psycopg.connect(**connection, connect_timeout=10)


def inventory(conn) -> dict:
    counts, fingerprints = {}, {}
    for schema, table in conn.execute(TABLES).fetchall():
        if schema.startswith(('rad_test_', 'rad_migration_')):
            raise Failure('Active temporary test schema detected. Finish tests before taking the full backup.')
        # Sort fixed-size per-row digests, including vector values and provenance.
        # SHA-256 protects the archive bytes; these digests detect recovery differences.
        count, digest = conn.execute(sql.SQL("""
            SELECT count(*), md5(coalesce(string_agg(md5(row_to_json(r)::text), ''
                ORDER BY md5(row_to_json(r)::text) COLLATE "C"), '')) FROM {}.{} r
        """).format(sql.Identifier(schema), sql.Identifier(table))).fetchone()
        counts[f'{schema}.{table}'] = count
        fingerprints[f'{schema}.{table}'] = digest
    extensions = dict(conn.execute("SELECT extname, extversion FROM pg_extension ORDER BY extname").fetchall())
    revisions = []
    if 'public.alembic_version' in counts:
        revisions = [x[0] for x in conn.execute('SELECT version_num FROM public.alembic_version ORDER BY 1')]
    return dict(tables=counts, fingerprints=fingerprints, extensions=extensions, migrations=revisions)


def checksum(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def check_bundle(bundle: Path) -> dict:
    dump = bundle / 'database.dump'
    receipt = bundle / 'manifest.json'
    if dump.is_symlink() or receipt.is_symlink():
        raise Failure('Backup files must be regular files.')
    try:
        manifest = json.loads(receipt.read_text())
        if (manifest['format'] != 1 or manifest['bytes'] != dump.stat().st_size
                or manifest['sha256'] != checksum(dump)):
            raise Failure('Backup integrity check failed. Do not restore this bundle.')
        with dump.open('rb') as stream:
            if stream.read(5) != b'PGDMP':
                raise Failure('Not a PostgreSQL custom archive.')
        state = manifest['inventory']
        if (not isinstance(manifest['postgres_major'], int)
                or set(state['tables']) != set(state['fingerprints'])
                or not all(isinstance(n, int) and n >= 0 for n in state['tables'].values())
                or not all(re.fullmatch('[a-f0-9]{32}', v) for v in state['fingerprints'].values())
                or not isinstance(state['extensions'], dict) or not isinstance(state['migrations'], list)):
            raise Failure('Invalid backup inventory.')
        if major(run('pg_restore', ['--version']).decode()) < manifest['postgres_major']:
            raise Failure('pg_restore is older than the source PostgreSQL major.')
        run('pg_restore', ['--list', str(dump)])
        return manifest
    except (KeyError, json.JSONDecodeError, FileNotFoundError, TypeError, AttributeError):
        raise Failure('Incomplete or invalid backup bundle.') from None


def backup(connection: dict, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8]
    partial = directory / ('.' + stamp + '.partial')
    final = directory / stamp
    partial.mkdir(mode=0o700)
    # Failed artifacts are retained privately as .partial, never advertised as a backup.
    with connect(connection) as conn:
        conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
        version = int(conn.execute('SHOW server_version_num').fetchone()[0]) // 10000
        if major(run('pg_dump', ['--version']).decode()) != version:
            raise Failure('Use pg_dump with the same PostgreSQL major version as the source.')
        snap = conn.execute('SELECT pg_export_snapshot()').fetchone()[0]
        state = inventory(conn)
        if 'public.shoes' not in state['tables'] or not state['migrations']:
            raise Failure('Source is not a migrated RAD catalog. Refusing an accidental empty backup.')
        dump = partial / 'database.dump'
        with dump.open('xb') as stream:
            os.chmod(dump, 0o600)
            run('pg_dump', ['--format=custom', '--no-owner', '--no-acl', '--no-password',
                            '--lock-wait-timeout=10s', '--snapshot=' + snap], connection, stream)
            stream.flush()
            os.fsync(stream.fileno())
        manifest = dict(format=1, created_at=datetime.now(timezone.utc).isoformat(),
                        postgres_major=version, sha256=checksum(dump), bytes=dump.stat().st_size,
                        inventory=state)
        receipt = partial / 'manifest.json'
        with receipt.open('x') as stream:
            json.dump(manifest, stream, indent=2)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(receipt, 0o600)
        check_bundle(partial)
    partial.rename(final)
    return final


def restore(bundle: Path, connection: dict) -> dict:
    manifest = check_bundle(bundle)
    with connect(connection) as conn:
        version = int(conn.execute('SHOW server_version_num').fetchone()[0]) // 10000
        if version != manifest['postgres_major']:
            raise Failure('Use a target PostgreSQL with the same major version as the backup.')
        if not conn.execute("SELECT pg_try_advisory_lock(192018, 1)").fetchone()[0]:
            raise Failure("Another restore is already running on this target.")
        if conn.execute(OCCUPIED).fetchone()[0]:
            raise Failure('Target database is not empty. No data has been changed. Create a separate empty database.')
        available = set(conn.execute('SELECT name, version FROM pg_available_extension_versions').fetchall())
        for extension, version in manifest['inventory']['extensions'].items():
            if (extension, version) not in available:
                raise Failure(f'Install matching server extension {extension} {version} before restoring.')
        conn.commit()
        # Atomic restore: no --clean, no DROP, no implicit target creation, no app migrations.
        run('pg_restore', ['--single-transaction', '--exit-on-error', '--no-owner', '--no-acl',
                           '--no-password', '--dbname=' + connection['dbname'], str(bundle / 'database.dump')],
            connection)
        result = inventory(conn)
        if result != manifest['inventory']:
            raise Failure('Restored inventory differs. Keep the application stopped and inspect this target.')
        return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('backup', help='Consistent full-database snapshot, no source writes')
    p.add_argument('--env-file', type=Path, default=ROOT / '.env')
    p.add_argument('--directory', type=Path, default=ROOT / '.local/backups')
    p = commands.add_parser('verify', help='Offline archive/hash validation, no database connection')
    p.add_argument('bundle', type=Path)
    p = commands.add_parser('restore', help='Restore only into an explicitly configured EMPTY database')
    p.add_argument('bundle', type=Path)
    p.add_argument('--target-env-file', type=Path, required=True)
    p.add_argument('--confirm-empty', action='store_true', required=True,
                   help='Acknowledge this trusted archive will execute SQL in the empty target')
    args = parser.parse_args(argv)
    os.umask(0o077)
    try:
        if args.command == 'backup':
            print('Backup verified:', backup(config(args.env_file), args.directory.resolve()))
        elif args.command == 'verify':
            manifest = check_bundle(args.bundle.resolve())
            print('Archive SHA-256 and table of contents verified; full recovery still needs a restore drill.')
            print('Tables:', len(manifest['inventory']['tables']))
        else:
            result = restore(args.bundle.resolve(), config(args.target_env_file))
            print('Restore verified. Matching table counts/content, migration revisions and extensions:', len(result['tables']))
        return 0
    except (Failure, OSError, psycopg.Error) as error:
        message = str(error) if isinstance(error, Failure) else type(error).__name__
        print('Database operation failed:', message, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
