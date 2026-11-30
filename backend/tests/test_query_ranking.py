from types import SimpleNamespace

from app.schemas.search import HardFilters, Preferences
from app.services.recommendation_scoring import retrieval_focus, score_product


def test_technical_image_channel_cannot_affect_rank():
    doc = SimpleNamespace(facts={"measurements": {}, "attributes": {}})
    prefs = Preferences()
    a = score_product(doc, prefs, {"text": .4, "image": 0}, 0, True, focus="technical")
    b = score_product(doc, prefs, {"text": .4, "image": 1}, 0, True, focus="technical")
    assert a["ranking_score"] == b["ranking_score"]
    assert retrieval_focus("کفش با ظاهر خوب زیر 250 گرم، فوم نرم", prefs) == "technical"
    assert retrieval_focus("کفش با ظاهر حجیم", prefs) == "visual"
    assert retrieval_focus("ظاهر جذاب", Preferences(cushion="soft")) == "technical"
    assert retrieval_focus("زیر 250 گرم", prefs, HardFilters(weight_max=250)) == "technical"


def test_visual_channel_is_separate_from_engineering_score():
    doc = SimpleNamespace(facts={"measurements": {}, "attributes": {}})
    scores = [score_product(doc, Preferences(), {"text": .4, "image": 1}, 0, True, focus=f)
              for f in ["technical", "visual"]]
    assert scores[1]["ranking_score"] > scores[0]["ranking_score"]
    assert all(s["match_score"] is None for s in scores)
