"""Database tooling safety tests. No PostgreSQL server or live API required."""
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location('rad_database_tools', Path(__file__).parents[1] / 'database.py')
db = importlib.util.module_from_spec(spec)
spec.loader.exec_module(db)


def bundle(tmp_path):
    p = tmp_path / 'database.dump'
    p.write_bytes(b'PGDMPtest-archive')
    manifest = dict(format=1, postgres_major=18, bytes=p.stat().st_size, sha256=db.checksum(p),
                    inventory={'tables': {'public.shoes': 2}, 'fingerprints':{'public.shoes':'a'*32},
                               'extensions':{}, 'migrations':[]} )
    (tmp_path / 'manifest.json').write_text(json.dumps(manifest))
    return tmp_path


def test_backup_validates_hash_before_using_database(tmp_path, monkeypatch):
    folder = bundle(tmp_path)
    (folder / 'database.dump').write_bytes(b'PGDMPaltered!!!!!')
    monkeypatch.setattr(db, 'run', lambda *a, **k: pytest.fail('must not run tools for corrupt backup'))
    with pytest.raises(db.Failure, match='integrity'):
        db.check_bundle(folder)


def test_missing_bundle(tmp_path):
    with pytest.raises(db.Failure, match='Incomplete'):
        db.check_bundle(tmp_path)


def test_valid_archive_and_client_age(tmp_path, monkeypatch):
    folder = bundle(tmp_path)
    calls = []
    def run(tool, args):
        calls.append((tool, args))
        return b'pg_restore (PostgreSQL) 18.1' if '--version' in args else b'TOC'
    monkeypatch.setattr(db, 'run', run)
    assert db.check_bundle(folder)['postgres_major'] == 18
    assert calls[-1][1][0] == '--list'
    monkeypatch.setattr(db, 'run', lambda *a: b'pg_restore (PostgreSQL) 17.4')
    with pytest.raises(db.Failure, match='older'):
        db.check_bundle(folder)


def test_symlinks_refused(tmp_path):
    folder = bundle(tmp_path)
    p = folder / 'database.dump'
    p.rename(folder / 'other')
    p.symlink_to(folder / 'other')
    with pytest.raises(db.Failure, match='regular'):
        db.check_bundle(folder)


def test_target_file_cannot_inherit_source_url(tmp_path, monkeypatch):
    monkeypatch.setenv('DATABASE_URL', 'postgresql://source:private@source/source')
    f = tmp_path / 'target.env'
    f.write_text('DATABASE_URL=postgresql+psycopg://owner:p%40ss@localhost:55432/rad_new\n')
    target = db.config(f)
    assert target['dbname'] == 'rad_new'
    assert target['password'] == 'p@ss'
    assert db.pg_env(target)['PGPASSWORD'] == 'p@ss'
    assert db.pg_env(target)['PGDATABASE'] == 'rad_new'


@pytest.mark.parametrize('url', ['sqlite:///test', 'postgresql://a:b@host/',
                                 'postgresql://a:b@host/rad?options=-c%20search_path%3Dother',
                                 'postgresql://a:b@host/rad%20host%3Devil'])
def test_reject_partial_or_ambiguous_backup_targets(tmp_path, url):
    f = tmp_path / 'target.env'
    f.write_text('DATABASE_URL=' + url)
    with pytest.raises(db.Failure):
        db.config(f)


def test_no_environment_source_fallback_for_missing_target(tmp_path, monkeypatch):
    monkeypatch.setenv('DATABASE_URL', 'postgresql://owner:p@host/source')
    with pytest.raises(db.Failure):
        db.config(tmp_path / 'missing.env')


def test_libpq_ambient_settings_are_cleared(monkeypatch):
    monkeypatch.setenv('PGOPTIONS', '-c search_path=other')
    monkeypatch.setenv('PGSERVICE', 'some-other-db')
    assert 'PGOPTIONS' not in db.pg_env()
    assert 'PGSERVICE' not in db.pg_env()


def test_pg_restore_command_keeps_password_out_of_argv(monkeypatch):
    from types import SimpleNamespace
    def launch(argv, **kwargs):
        assert 'secret' not in ' '.join(argv)
        assert kwargs['env']['PGPASSWORD'] == 'secret'
        return SimpleNamespace(returncode=1, stderr=b'password=secret', stdout=b'')
    monkeypatch.setattr(db, 'client', lambda _: '/bin/pg_restore')
    monkeypatch.setattr(db.subprocess, 'run', launch)
    with pytest.raises(db.Failure, match='failed') as error:
        db.run('pg_restore', ['--version'], {'password': 'secret'})
    assert 'secret' not in str(error.value)


class FakeConnection:
    def __init__(self, occupied=False, version=180001, extensions=()):
        self.occupied, self.version, self.extensions = occupied, version, extensions
    def __enter__(self):
        return self
    def __exit__(self, *args):
        pass
    def execute(self, query):
        if query == db.OCCUPIED:
            self.row = (self.occupied,)
        elif 'pg_try_advisory_lock' in str(query):
            self.row = (True,)
        elif str(query).startswith('SHOW'):
            self.row = (self.version,)
        else:
            self.row = (None,)
        return self
    def fetchone(self):
        return self.row
    def fetchall(self):
        return self.extensions
    def commit(self):
        pass


def test_nonempty_target_blocked_before_restore(monkeypatch, tmp_path):
    monkeypatch.setattr(db, 'check_bundle', lambda _: dict(postgres_major=18))
    monkeypatch.setattr(db, 'connect', lambda _: FakeConnection(occupied=True))
    monkeypatch.setattr(db, 'run', lambda *a: pytest.fail('must not change nonempty target'))
    with pytest.raises(db.Failure, match='not empty'):
        db.restore(tmp_path, {})


def test_version_mismatch_and_missing_extension_block_restore(monkeypatch, tmp_path):
    monkeypatch.setattr(db, 'check_bundle', lambda _: dict(postgres_major=18,
                       inventory={'extensions': {'vector': '0.8.7'}}))
    monkeypatch.setattr(db, 'run', lambda *a: pytest.fail('must not restore'))
    monkeypatch.setattr(db, 'connect', lambda _: FakeConnection(version=170001))
    with pytest.raises(db.Failure, match='same major'):
        db.restore(tmp_path, {})
    monkeypatch.setattr(db, 'connect', lambda _: FakeConnection())
    with pytest.raises(db.Failure, match='extension vector'):
        db.restore(tmp_path, {})
