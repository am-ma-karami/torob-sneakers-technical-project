from app.services.presentation import review_translation


def test_verified_megablast_review_meanings():
    assert review_translation('Poor toebox durability') == ['دوام ضعیف رویه در ناحیهٔ پنجه']
    assert review_translation('Performs at any pace and distance') == ['عملکرد مناسب در سرعت‌ها و مسافت‌های مختلف']
    assert review_translation('Extremely expensive for a training shoe') == ['برای یک کفش تمرینی بسیار گران است']
    assert 'پوشش' in review_translation('Limited outsole coverage')[0]
