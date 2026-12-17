"""Evaluate frozen price-discrepancy thresholds on independently verified labels.

Input stays private: [{ratio, verified_class: original|replica, evidence_sha256}].
This report neither trains a model nor overwrites seller statements or runtime policy.
"""
import argparse
import json
import math
import re
from pathlib import Path


def evaluate(rows):
    seen=set()
    known={'original':[], 'replica':[]}
    for r in rows:
        ratio=r['ratio']
        evidence=r['evidence_sha256']
        if (type(ratio) not in (int,float) or not math.isfinite(ratio) or ratio<=0
                or r['verified_class'] not in known or not re.fullmatch('[a-f0-9]{64}', evidence)
                or evidence in seen):
            raise ValueError('Invalid or duplicate independently labelled observation')
        seen.add(evidence)
        known[r['verified_class']].append(ratio<.5)
    originals=known['original']
    replicas=known['replica']
    return dict(policy='price-discrepancy-engineering-v1', samples=len(rows),
                original_samples=len(originals), replica_samples=len(replicas),
                original_false_flag_rate=sum(originals)/len(originals) if originals else None,
                replica_flag_recall=sum(replicas)/len(replicas) if replicas else None,
                status='needs_independent_validation' if min(len(originals),len(replicas))<30 else 'measured_sample_only',
                authenticity_probability=None, runtime_policy_changed=False,
                limitation='Observational sample only; requires independent evidence, representative sampling and held-out validation.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    args=parser.parse_args()
    print(json.dumps(evaluate(json.loads(args.input.read_text())),indent=2))


if __name__=='__main__':
    main()
