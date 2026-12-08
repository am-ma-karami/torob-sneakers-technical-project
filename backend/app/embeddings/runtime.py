"""Offline serving preflight and export of pinned query encoders, never catalog writes."""

import argparse
import hashlib
import json
import os
import re
import shutil
import tempfile
from functools import lru_cache
from pathlib import Path

from app.core.config import get_settings

_ready = False


def verify_manifest(directory: Path):
    root = directory.resolve()
    manifest_path = root / 'manifest.json'
    if manifest_path.stat().st_size > 2_000_000:
        raise ValueError('invalid_model_manifest')
    manifest = json.loads(manifest_path.read_text())
    if not isinstance(manifest, dict):
        raise ValueError('invalid_model_manifest')
    files = manifest.get('files', {})
    if not isinstance(files, dict) or manifest.get('version') != 1 or not 2 <= len(files) <= 2000:
        raise ValueError('invalid_model_manifest')
    for name, digest in files.items():
        if not isinstance(name, str) or not name or not isinstance(digest, str):
            raise ValueError('invalid_model_manifest_path')
        relative = Path(name)
        path = (root / relative).resolve()
        if (relative.is_absolute() or '..' in relative.parts or relative.parts[0] not in {'model', 'e5'}
                or not path.is_relative_to(root) or not re.fullmatch(r'[a-f0-9]{64}', digest)):
            raise ValueError('invalid_model_manifest_path')
        with path.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
                raise ValueError('model_asset_checksum_mismatch')


@lru_cache(maxsize=1)
def initialize():
    from app.services.search import query_vector, text_query_vector

    global _ready
    try:
        if get_settings().semantic_required:
            verify_manifest(get_settings().embedding_cache_dir)
        clip = query_vector('a running shoe')
        text = text_query_vector('کفش مناسب پیاده‌روی')
        if len(clip) != 512 or len(text) != 384:
            raise ValueError('unexpected_encoder_dimensions')
    except (ImportError, OSError, RuntimeError, ValueError):
        raise RuntimeError('semantic_runtime_unavailable_prepare_pinned_models') from None
    _ready = True
    return dict(status='ready', dimensions=dict(clip=512, e5=384), paid_calls=0)


def readiness():
    return dict(required=get_settings().semantic_required, status='ready' if _ready else 'unchecked')


def export(directory: Path, *, link=False):
    """Export only model assets from a working cache; credentials/photos/data stay out."""
    initialize()
    source = get_settings().embedding_cache_dir
    destination = directory.resolve()
    if destination.exists() or destination.is_relative_to(source.resolve()):
        raise ValueError('export_requires_new_directory_outside_source_cache')
    from app.embeddings.spec import MODEL_NAME, MODEL_REVISION
    snapshot = Path('model') / ('models--' + MODEL_NAME.replace('/', '--')) / 'snapshots' / MODEL_REVISION
    locations = [(source / snapshot, snapshot), (source / 'e5', Path('e5'))]
    required = sum(p.stat().st_size for src, _ in locations for p in src.rglob('*') if p.is_file())
    destination.parent.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(destination.parent).free < (0 if link else required) + 100_000_000:
        raise ValueError('insufficient_space_for_model_export')
    # Stage only pinned snapshots, not unused repository blobs. A failure leaves
    # neither a partial final artifact nor a multi-GB abandoned copy.
    staging = Path(tempfile.mkdtemp(prefix='.model-export-', dir=destination.parent))
    try:
        def copy(src, dst):
            if link:
                os.link(Path(src).resolve(), dst)
            else:
                shutil.copy2(src, dst)
        for src, relative in locations:
            shutil.copytree(src, staging / relative, copy_function=copy)
        hashes = {}
        for p in sorted(staging.rglob('*')):
            if p.is_file():
                with p.open('rb') as stream:
                    hashes[str(p.relative_to(staging))] = hashlib.file_digest(stream, 'sha256').hexdigest()
        (staging / 'manifest.json').write_text(json.dumps(dict(version=1, files=hashes), indent=2) + '\n')
        verify_manifest(staging)
        staging.rename(destination)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    return dict(status='exported', files=len(hashes), paid_calls=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export', type=Path, help='NEW model-only serving directory, mounted read-only')
    parser.add_argument('--link', action='store_true', help='Same-filesystem local hardlinks; never edit serving assets')
    args = parser.parse_args()
    print(json.dumps(export(args.export, link=args.link) if args.export else initialize()))


if __name__ == '__main__':
    main()
