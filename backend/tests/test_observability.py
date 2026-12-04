"""Telemetry tests never call a real model or write into the application database."""

import json

import pytest
from app.core import observability as obs


def test_nested_stages_have_real_parent_links_and_bounded_timings():
    with obs.correlation() as current:
        with obs.stage("outer"):
            with obs.stage("inner"):
                obs.event("decision", phase="review", private_message="DO_NOT_RECORD")
    spans = current["spans"]
    outer, inner = spans
    assert len(outer["span_id"]) == len(inner["span_id"]) == 16
    assert inner["parent_span_id"] == outer["span_id"]
    assert outer["parent_span_id"] == current["root_span_id"]
    assert inner["elapsed_ms"] >= 0 and outer["elapsed_ms"] >= inner["elapsed_ms"]
    assert "DO_NOT_RECORD" not in json.dumps(current)


def test_failed_stage_records_category_without_exception_details():
    with obs.correlation() as current:
        with pytest.raises(ValueError):
            with obs.stage("broken"):
                raise ValueError("DO_NOT_RECORD")
    assert current["spans"][0]["status"] == "error"
    assert current["spans"][0]["error_category"] == "ValueError"
    assert "DO_NOT_RECORD" not in json.dumps(current)
