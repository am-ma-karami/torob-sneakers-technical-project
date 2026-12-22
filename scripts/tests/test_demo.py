"""Demo setup requires no optional dependencies and never overwrites private settings."""
import importlib.util
from pathlib import Path

import pytest


def helper():
    path=Path(__file__).parents[1]/'demo.py'
    spec=importlib.util.spec_from_file_location('rad_demo_helper_test',path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_demo_config_is_private_random_and_never_prints_credentials(tmp_path,capsys):
    h=helper()
    h.configure(tmp_path)
    value=(tmp_path/'.env').read_text()
    assert '55433/rad_demo' in value and 'METIS_API_KEY=\n' in value
    assert 'VITE_PUBLIC_DEMO=true' in value
    assert (tmp_path/'.env').stat().st_mode & 0o777==0o600
    output=capsys.readouterr().out
    for line in value.splitlines():
        if line.startswith(('POSTGRES_PASSWORD=','AI_HASH_SECRET=','AI_PROXY_SECRET=')):
            assert line.split('=',1)[1] not in output
    with pytest.raises(SystemExit,match='preserved'):
        h.configure(tmp_path)
    assert (tmp_path/'.env').read_text()==value


def test_credential_scan_checks_inside_the_public_compressed_snapshot():
    import gzip
    import importlib.util
    path=Path(__file__).parents[1]/'check_staged_secrets.py'
    spec=importlib.util.spec_from_file_location('rad_demo_scanner_test',path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.inspect('demo/catalog.json.gz',gzip.compress(('sk-'+'a'*24).encode()))==['provider key']
    assert module.inspect('demo/catalog.json.gz',b'not gzip')==['invalid compressed public snapshot']
