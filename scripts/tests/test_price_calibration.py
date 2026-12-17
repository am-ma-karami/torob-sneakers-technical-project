import importlib.util
from pathlib import Path

import pytest

spec=importlib.util.spec_from_file_location('price_calibration',Path(__file__).parents[1]/'price_calibration.py')
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def test_empty_labels_do_not_mean_zero_error():
    result=m.evaluate([])
    assert result['original_false_flag_rate'] is None
    assert result['status']=='needs_independent_validation'


def test_original_discount_is_a_false_flag_not_proof_of_replica():
    result=m.evaluate([dict(ratio=.3,verified_class='original',evidence_sha256='a'*64)])
    assert result['original_false_flag_rate']==1
    assert result['replica_flag_recall'] is None
    assert result['runtime_policy_changed'] is False


def test_duplicate_evidence_cannot_inflate_calibration():
    row=dict(ratio=.2,verified_class='replica',evidence_sha256='a'*64)
    with pytest.raises(ValueError):
        m.evaluate([row,row])
