from unittest.mock import patch

from social_metrics import collect_social_metrics, fetch_youtube


def test_youtube_follower_count() -> None:
    with patch(
        "social_metrics._get_json",
        return_value={"items": [{"statistics": {"subscriberCount": "123"}}]},
    ):
        metric = fetch_youtube("key", "AgriTantra2021")
    assert metric.followers == 123
    assert metric.status == "Connected"


def test_missing_credentials_use_manual_fallback() -> None:
    metrics = collect_social_metrics({})
    assert [metric.platform for metric in metrics] == [
        "YouTube",
        "Instagram",
        "Facebook",
        "LinkedIn",
    ]
    assert all(metric.status == "Setup required" for metric in metrics)
