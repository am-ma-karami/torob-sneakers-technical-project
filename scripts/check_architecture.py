"""Small executable import contract, including explicit pre-existing adapter debt."""
import argparse
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Existing presentation adapters are documented debt, not permission for new inversions.
ADAPTERS = {
    ('repositories/search.py', 'app.services.presentation'),
    ('repositories/search.py', 'app.services.search_explanations'),
    ('repositories/catalog.py', 'app.services.presentation'),
    ('repositories/offers.py', 'app.services.exchange_rates'),
    ('repositories/offers.py', 'app.services.offers'),
}


def violations(root):
    errors = []
    for path in sorted((root / 'backend/app').rglob('*.py')):
        rel = path.relative_to(root / 'backend/app').as_posix()
        for node in ast.walk(ast.parse(path.read_text())):
            modules = ([node.module or ''] if isinstance(node, ast.ImportFrom)
                       else [a.name for a in node.names] if isinstance(node, ast.Import) else [])
            for module in modules:
                rule = None
                if module.split('.')[0] in {'openai', 'langchain_openai'} and rel != 'services/llm.py':
                    rule = 'provider clients belong only in services/llm.py'
                if rel.startswith(('models/', 'schemas/')) and module.startswith(('app.api', 'app.services', 'app.repositories')):
                    rule = 'models/schemas cannot depend on HTTP or business services'
                if rel.startswith(('services/', 'repositories/', 'embeddings/')) and module.startswith('app.api'):
                    rule = 'lower layers cannot depend on HTTP routes'
                if rel.startswith('repositories/') and module.startswith('app.services') and (rel, module) not in ADAPTERS:
                    rule = 'new repository-to-service inversion requires an actual boundary fix'
                if rule:
                    errors.append(f'{rel}:{node.lineno}: {rule}')
    return errors


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args()
    errors = violations(args.root)
    for error in errors:
        print(error)
    print(f'Architecture contract: {len(errors)} violations; {len(ADAPTERS)} explicit historical adapter exceptions.')
    raise SystemExit(bool(errors))
