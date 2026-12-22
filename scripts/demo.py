"""Local-only public demo setup. Configuration uses stdlib; secrets are never printed."""
import argparse
import os
import secrets
import shutil
import socket
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def configure(root=ROOT):
    p = root/'.env'
    password = secrets.token_urlsafe(32)
    content = '\n'.join([
        '# Generated local demo only. Never commit this file.',
        f'DATABASE_URL=postgresql+psycopg://rad:{password}@127.0.0.1:55433/rad_demo',
        f'POSTGRES_PASSWORD={password}',
        'ENVIRONMENT=development',
        'CORS_ORIGINS=["http://127.0.0.1:5173","http://localhost:5173","http://127.0.0.1:8080"]',
        'SEMANTIC_REQUIRED=false',
        'FX_AUTO_REFRESH=false',
        'AI_IMAGE_REFRESH_BATCH=0',
        'EVALUATION_AUTO_CONTRACT=false',
        'EVALUATION_WORKER_ENABLED=true',
        'ADMIN_COOKIE_SECURE=false',
        'AI_HASH_SECRET='+secrets.token_urlsafe(32),
        'AI_PROXY_SECRET='+secrets.token_urlsafe(32),
        'METIS_API_KEY=',
        'VITE_PUBLIC_DEMO=true',
    ])+'\n'
    try:
        descriptor=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    except FileExistsError:
        raise SystemExit('Existing .env preserved. Inspect it; use a fresh checkout for this demo.') from None
    with os.fdopen(descriptor,'w') as stream:
        stream.write(content)
    print('Created private local demo settings; no credentials printed.')


def database():
    from urllib.parse import urlsplit

    import psycopg
    from dotenv import dotenv_values
    from psycopg import sql
    raw=dotenv_values(ROOT/'.env',interpolate=False).get('DATABASE_URL','')
    url=urlsplit(raw.replace('postgresql+psycopg:','postgresql:'))
    if url.hostname!='127.0.0.1' or url.port!=55433 or url.username!='rad' or url.path!='/rad_demo' or not url.password:
        raise SystemExit('Native demo requires its generated loopback55433/rad_demo settings.')
    for tool in ['initdb','pg_ctl']:
        if not shutil.which(tool):
            raise SystemExit('Install PostgreSQL18 and put its bin directory on PATH.')
    local=ROOT/'.local'
    local.mkdir(exist_ok=True,mode=0o700)
    cluster=local/'demo-postgres'
    if not (cluster/'PG_VERSION').exists():
        if cluster.exists():
            raise SystemExit('Partial demo cluster preserved; inspect it first.')
        with socket.socket() as check:
            if check.connect_ex(('127.0.0.1',55433))==0:
                raise SystemExit('Demo port is occupied; no existing server was changed.')
        with tempfile.NamedTemporaryFile(mode='w',dir=local,delete=False) as handle:
            handle.write(url.password+'\n')
            private=Path(handle.name)
        private.chmod(0o600)
        try:
            subprocess.run(['initdb','-D',str(cluster),'-A','scram-sha-256','-U','rad','--pwfile='+str(private),'--encoding=UTF8','--locale=C'],check=True,capture_output=True)
        finally:
            private.unlink()
    if (cluster/'PG_VERSION').read_text().strip()!='18':
        raise SystemExit('Demo cluster version differs; no automatic upgrade is performed.')
    running=subprocess.run(['pg_ctl','-D',str(cluster),'status'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    if running.returncode:
        subprocess.run(['pg_ctl','-D',str(cluster),'-l',str(local/'demo-postgres.log'),'-o','-p 55433 -h 127.0.0.1 -k /tmp -c shared_buffers=32MB -c max_wal_size=64MB -c min_wal_size=32MB','start'],check=True,capture_output=True)
    with psycopg.connect(host='127.0.0.1',port=55433,user='rad',password=url.password,dbname='postgres',autocommit=True) as conn:
        if not conn.execute('SELECT 1 FROM pg_database WHERE datname=%s',('rad_demo',)).fetchone():
            conn.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier('rad_demo')))
    print('Dedicated native demo PostgreSQL is ready. Existing databases were not replaced.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['configure','database'])
    args=parser.parse_args()
    os.umask(0o077)
    if args.command=='configure':
        configure()
    else:
        database()


if __name__=='__main__':
    main()
