"""Generate/check current eval metadata directly from the runtime dataset selector."""
import argparse
import ast
import json
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def render():
    tree=ast.parse((ROOT/'backend/app/evaluations/dataset.py').read_text())
    assignment=next(n for n in tree.body if isinstance(n,ast.Assign)
                    and any(isinstance(t,ast.Name) and t.id=='DATASET' for t in n.targets))
    relative=ast.literal_eval(assignment.value.right)
    suite=json.loads((ROOT/'backend/app'/relative).read_text())
    schema=ast.parse((ROOT/'backend/app/evaluations/schema.py').read_text())
    versions={n.targets[0].id:ast.literal_eval(n.value) for n in schema.body
              if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
              and n.targets[0].id in {'EVALUATOR_VERSION','SCORE_VERSION'}}
    cases=suite['cases']
    live=[c for c in cases if c['max_calls']>0 or c['input'].get('kind')=='embedding']
    text=f'''# Current evaluation reference

Generated from the same dataset selected by the runtime. Do not edit counts manually.

- Version {suite['version']}
- Evaluator {versions['EVALUATOR_VERSION']}
- Score formula {versions['SCORE_VERSION']}
- Cases {len(cases)}
- Contract cases {len(cases)-len(live)}
- Live cases {len(live)}
- Full live maximum provider admissions {sum(c['max_calls'] for c in live)}
- Splits {dict(sorted(Counter(c['split'] for c in cases).items()))}

These are dataset definitions, not results from an executed evaluation.
Independent human gold approval and buyer satisfaction are not established by
contract scores. Run-output human assessments are separate and do not rewrite gold.

Regenerate with \u0060python scripts/eval_reference.py\u0060. CI uses \u0060--check\u0060.
'''
    return text


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    target=ROOT/'docs/eval-current.md'
    text=render()
    if a.check:
        if not target.exists() or target.read_text()!=text:
            raise SystemExit('Current eval reference is stale. Run scripts/eval_reference.py.')
    else:
        target.write_text(text)


if __name__=='__main__':
    main()
