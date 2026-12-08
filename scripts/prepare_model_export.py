"""Make ONLY a verified public-model export readable by the rootless serving UID.

Private source-cache permissions are preserved, including when export used --link.
No database, credentials, inference or network access.
"""
import json
import shutil
import stat
import tempfile
from pathlib import Path

from app.core.config import ROOT
from app.embeddings.runtime import verify_manifest


def prepare(directory):
    root = Path(directory).resolve()
    verify_manifest(root)
    files = json.loads((root / 'manifest.json').read_text())['files']
    for name in [*files, 'manifest.json']:
        path = root / name
        mode = stat.S_IMODE(path.stat().st_mode)
        if not mode & stat.S_IROTH:
            # Never chmod a source-cache inode shared by --link. Copy just this
            # unreadable asset to a new inode before granting public-model reads.
            if path.stat().st_nlink > 1:
                required = path.stat().st_size + 100_000_000
                if shutil.disk_usage(root).free < required:
                    raise ValueError('insufficient_space_to_separate_private_model_inode')
                with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
                    temporary = Path(tmp.name)
                try:
                    shutil.copyfile(path, temporary)
                    temporary.replace(path)
                finally:
                    temporary.unlink(missing_ok=True)
            path.chmod(mode | 0o444)
    for path in [root, *[p for p in root.rglob('*') if p.is_dir()]]:
        path.chmod(stat.S_IMODE(path.stat().st_mode) | 0o555)
    verify_manifest(root)
    return dict(status='readable_model_export', files=len(files), source_cache_permissions_changed=False)


if __name__ == '__main__':
    print(json.dumps(prepare(ROOT / '.local/semantic-runtime')))
