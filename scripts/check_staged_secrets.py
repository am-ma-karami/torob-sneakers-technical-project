"""Scan Git-visible blobs without printing credential values; not a full DLP system."""
import argparse
import gzip
import io
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = {
    'provider key': rb'\b(?:tpsg-|sk-(?:proj-)?)[A-Za-z0-9_-]{20,}',
    'design key': rb'21st_sk_[A-Za-z0-9]{20,}',
    'private key': rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
}
RAW = {'shoes-ui.json', 'visualization-data.json', 'source-records.jsonl', 'shoes-merged-complete.zip'}


def inspect(name, content):
    parts = Path(name).parts
    private = any(p in {'.local', '.aws'} for p in parts)
    # This reviewed repository-level agent configuration is intentionally tracked.
    private |= '.codex' in parts and name != '.codex/config.toml'
    private |= Path(name).name == 'admin-access.json'
    private |= Path(name).name.startswith('.env') and Path(name).name != '.env.example'
    private |= name in RAW
    issues = ['private local artifact'] if private else []
    if name == 'demo/catalog.json.gz':
        try:
            with gzip.GzipFile(fileobj=io.BytesIO(content)) as stream:
                content = stream.read(128 * 1024**2 + 1)
            if len(content) > 128 * 1024**2:
                return issues + ['oversized public snapshot']
        except (OSError, EOFError):
            return issues + ['invalid compressed public snapshot']
    for label, pattern in PATTERNS.items():
        if re.search(pattern, content):
            issues.append(label)
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument('--tracked', action='store_true')
    scope.add_argument('--worktree', action='store_true')
    args = parser.parse_args()
    command = (['ls-files', '-z'] if args.tracked else ['ls-files', '--cached', '--others', '--exclude-standard', '-z']
               if args.worktree else ['diff', '--cached', '--diff-filter=ACMR', '--name-only', '-z'])
    names = subprocess.check_output(['git', *command], cwd=ROOT).decode().split('\0')
    failed = False
    for name in sorted(set(filter(None, names))):
        if args.worktree:
            path = ROOT / name
            if not path.is_file():
                continue
            content = path.read_bytes()
        else:
            content = subprocess.check_output(['git', 'show', ('HEAD:' if args.tracked else ':') + name], cwd=ROOT)
        issues = inspect(name, content)
        if issues:
            print(f'{name}: {", ".join(issues)}; values suppressed')
            failed = True
    print('Credential-pattern scan ' + ('FAILED' if failed else 'passed') + '. Scope: ' + ('worktree' if args.worktree else 'HEAD' if args.tracked else 'staged'))
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
