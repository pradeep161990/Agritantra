from pathlib import Path

from content_os import build_weekly_pack, follower_snapshot, load_csv, make_store


def test_seed_and_generate_pack(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    content = load_csv(store.content)
    metrics = load_csv(store.metrics)

    assert len(content) == 52
    assert set(follower_snapshot(metrics)["platform"]) == {
        "YouTube",
        "Instagram",
        "Facebook",
        "LinkedIn",
    }

    path = build_weekly_pack(content.iloc[0].to_dict(), store)
    assert path.exists()
    assert "Five short-video cuts" in path.read_text(encoding="utf-8")

