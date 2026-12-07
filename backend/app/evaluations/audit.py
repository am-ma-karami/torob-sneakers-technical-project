"""Dataset card for the declared contracts, not a model-quality certificate."""
from collections import Counter


def audit_suite(suite):
    tasks = []
    for task in sorted({c.task for c in suite.cases}):
        cases = [c for c in suite.cases if c.task == task]
        tasks.append(dict(task=task, cases=len(cases), families=len({c.family for c in cases}),
                          critical=sum(c.severity == 'critical' for c in cases),
                          with_explicit_gold=sum(bool(c.expected) and bool(c.rubric.criteria) for c in cases)))
    examples = [c for c in suite.cases if c.expected.get('normalized') is not None][:6]
    counts = Counter(tag for c in suite.cases for tag in c.tags)
    return dict(version='eval-dataset-card-v1', status='structural_pass_human_review_pending',
                cases=len(suite.cases), families=len({c.family for c in suite.cases}), tasks=tasks,
                normalized_outcome_cases=sum(c.expected.get('normalized') is not None for c in suite.cases),
                semantic_preservation_cases=sum(bool(c.expected.get('semantic_contains')) for c in suite.cases),
                rubric_criteria=sum(len(c.rubric.criteria) for c in suite.cases),
                human_review_pending=len(suite.cases), independent_human_reviewed=0,
                languages_and_scenarios=dict(sorted(counts.items())),
                examples=[dict(id=c.id, title=c.title, task=c.task, input=c.input, expected=c.expected,
                               criteria=[r.id for r in c.rubric.criteria]) for c in examples],
                limitations=['Synthetic/audit-authored labels require independent human review.',
                             'Legacy holdout is not claimed to be newly unseen.',
                             'Exact SQL/fact checks are not subjective fit, visual relevance or buyer satisfaction.',
                             'A deterministic grader measures live outputs too; it does not mean the model was mocked.'])
