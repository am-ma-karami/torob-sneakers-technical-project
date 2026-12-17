"""Human output assessments; never promoted to gold or population accuracy."""
from collections import defaultdict

CRITERIA = ('top3_relevant', 'buyable', 'within_three_questions')


def summarize(reviews, results):
    completed = {(r['case_id'], r['trial']) for r in results if r['status'] in {'pass', 'fail'}}
    grouped = defaultdict(list)
    for r in reviews:
        key = (r['case_id'], r['trial'])
        if key in completed and r['scores'].get('verdict') in {'accept', 'reject'}:
            grouped[key].append(r['scores'])
    metrics = {}
    for criterion in CRITERIA:
        values = []
        disagreements = 0
        for judgments in grouped.values():
            votes = [j[criterion] for j in judgments if isinstance(j.get(criterion), bool)]
            if not votes:
                continue
            disagreements += int(len(set(votes)) > 1)
            # Conservative: each reviewed trial counts once and succeeds only if all agree.
            values.append(all(votes))
        metrics[criterion] = dict(success=sum(values), reviewed=len(values),
                                  rate=sum(values)/len(values) if values else None,
                                  disagreements=disagreements)
    return dict(version='buyer-review-v1', completed_trials=len(completed), reviewed_trials=len(grouped),
                coverage=len(grouped)/len(completed) if completed else None, metrics=metrics,
                calibrated=False, interpretation='Reviewed trial subset only; not independent gold approval or population accuracy.')
