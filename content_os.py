from __future__ import annotations

import csv
import json
import os
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd


PLATFORMS = ["YouTube", "Instagram", "Facebook", "LinkedIn"]
PILLARS = [
    "Career growth",
    "Entrepreneurship",
    "Agriculture",
    "Mentoring and impact",
]
LANGUAGES = ["Hindi/Hinglish", "English", "Kannada", "Marathi", "Konkani"]
STATUSES = ["Idea", "Research", "Script", "Production", "Scheduled", "Published"]


@dataclass(frozen=True)
class Store:
    root: Path

    @property
    def content(self) -> Path:
        return self.root / "content_plan.csv"

    @property
    def metrics(self) -> Path:
        return self.root / "metrics.csv"

    @property
    def budget(self) -> Path:
        return self.root / "budget.csv"

    @property
    def settings(self) -> Path:
        return self.root / "settings.json"

    @property
    def campaign(self) -> Path:
        return self.root / "jagriti_yatra_campaign.csv"

    @property
    def generated(self) -> Path:
        return self.root / "generated"


def resolve_root() -> Path:
    configured = os.getenv("AGRITANTRA_DRIVE_PATH", "").strip()
    return Path(configured).expanduser() if configured else Path(__file__).parent / "data"


def make_store(root: str | Path | None = None) -> Store:
    chosen = Path(root).expanduser() if root else resolve_root()
    chosen.mkdir(parents=True, exist_ok=True)
    store = Store(chosen)
    store.generated.mkdir(parents=True, exist_ok=True)
    seed_store(store)
    return store


def _write_csv(path: Path, rows: list[dict[str, Any]], columns: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def seed_store(store: Store) -> None:
    if not store.settings.exists():
        store.settings.write_text(
            json.dumps(
                {
                    "brand": "AgriTantra",
                    "target_per_platform": 30000,
                    "weekly_hours": 12,
                    "monthly_budget_inr": 5000,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    if not store.content.exists():
        topics = [
            ("Inside Jagriti Yatra: 15 days that changed how I see rural India", "Mentoring and impact"),
            ("Seven entrepreneurship lessons from 8,000 km across India", "Entrepreneurship"),
            ("Five opportunities for rural youth", "Career growth"),
            ("Vermicompost business: cost and income", "Agriculture"),
            ("From agriculture to global programme leadership", "Mentoring and impact"),
            ("Test a business idea before investing", "Entrepreneurship"),
            ("What professionals should learn about AI", "Career growth"),
            ("Career opportunities in Goa beyond tourism", "Career growth"),
            ("Three agribusiness opportunities in Karnataka", "Agriculture"),
            ("What Jagriti Yatra taught me", "Mentoring and impact"),
            ("Create a one-year career roadmap", "Career growth"),
            ("Start a rural business under ₹25,000", "Entrepreneurship"),
        ]
        start = date.today() - timedelta(days=date.today().weekday())
        rows: list[dict[str, Any]] = []
        for week in range(52):
            topic, pillar = topics[week % len(topics)]
            publish_date = start + timedelta(weeks=week, days=6)
            rows.append(
                {
                    "id": f"W{week + 1:02d}",
                    "week": week + 1,
                    "publish_date": publish_date.isoformat(),
                    "title": topic,
                    "pillar": pillar,
                    "primary_language": "Hindi/Hinglish",
                    "format": "Long video + 5 short clips",
                    "platforms": "YouTube|Instagram|Facebook|LinkedIn",
                    "status": "Idea",
                    "owner": "Pradeep",
                    "notes": "",
                }
            )
        _write_csv(store.content, rows, list(rows[0]))

    if not store.metrics.exists():
        baselines = {"YouTube": 45, "Instagram": 50, "Facebook": 11, "LinkedIn": 2934}
        rows = []
        today = date.today().isoformat()
        for platform, followers in baselines.items():
            rows.append(
                {
                    "date": today,
                    "platform": platform,
                    "followers": followers,
                    "reach": 0,
                    "views": 0,
                    "watch_hours": 0,
                    "engagements": 0,
                    "posts": 0,
                }
            )
        _write_csv(store.metrics, rows, list(rows[0]))

    if not store.budget.exists():
        rows = [
            {"month": date.today().strftime("%Y-%m"), "category": "Adobe tools via Airtel benefit", "planned": 0, "actual": 0},
            {"month": date.today().strftime("%Y-%m"), "category": "Travel and field production", "planned": 1200, "actual": 0},
            {"month": date.today().strftime("%Y-%m"), "category": "Props and demonstrations", "planned": 800, "actual": 0},
            {"month": date.today().strftime("%Y-%m"), "category": "Collaborations", "planned": 700, "actual": 0},
            {"month": date.today().strftime("%Y-%m"), "category": "Storage and automation", "planned": 500, "actual": 0},
            {"month": date.today().strftime("%Y-%m"), "category": "Contingency", "planned": 800, "actual": 0},
            {"month": date.today().strftime("%Y-%m"), "category": "Promotion of proven content only", "planned": 1000, "actual": 0},
        ]
        _write_csv(store.budget, rows, list(rows[0]))


def load_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)


def append_row(path: Path, row: dict[str, Any]) -> None:
    existing = pd.read_csv(path)
    pd.concat([existing, pd.DataFrame([row])], ignore_index=True).to_csv(path, index=False)


def save_dataframe(path: Path, frame: pd.DataFrame) -> None:
    frame.to_csv(path, index=False)


def follower_snapshot(metrics: pd.DataFrame) -> pd.DataFrame:
    if metrics.empty:
        return pd.DataFrame(columns=["platform", "followers"])
    work = metrics.copy()
    work["date"] = pd.to_datetime(work["date"], errors="coerce")
    work = work.sort_values("date")
    return work.groupby("platform", as_index=False).tail(1)[["platform", "followers"]]


def build_weekly_pack(item: dict[str, Any], store: Store) -> Path:
    title = str(item["title"])
    pillar = str(item["pillar"])
    language = str(item.get("primary_language", "Hindi/Hinglish"))
    pack = f"""# {title}

Generated: {datetime.now().isoformat(timespec='minutes')}
Pillar: {pillar}
Primary language: {language}

## Audience problem

Describe one specific person, the situation they face, and the decision they need to make.

## Long-video promise

By the end of this episode, the viewer will have a practical roadmap, example, or calculation.

## Opening hook options

1. Most people make this decision too early. Here is the safer way.
2. Before you invest money or leave your job, calculate these three things.
3. This opportunity looks simple, but one hidden cost changes everything.

## 8–12 minute outline

1. Problem and consequence — 30 seconds
2. Why this matters now — 60 seconds
3. Three-step framework — 4 minutes
4. Real example or calculation — 3 minutes
5. Risks and who should avoid it — 90 seconds
6. Action checklist and next episode — 60 seconds

## Five short-video cuts

1. The strongest surprising fact
2. One common mistake
3. Three-step checklist
4. Calculation or before/after comparison
5. Regional-language summary

## Visual plan

- Avatar: opening, transitions, closing (maximum 25%)
- Original field/travel footage: 30%
- Charts, text and calculations: 25%
- Photographs, evidence and screen demonstrations: 20%

## Platform packaging

- YouTube: detailed searchable title and thumbnail with 3–5 words
- Instagram: 30–45 second vertical Reel with captions
- Facebook: regional framing and a practical caption
- LinkedIn: professional lesson, framework or personal experience

## Quality gate

- Original insight or lived experience included
- Claims verified and sources recorded
- Licensed or original visuals only
- Captions reviewed
- One audience and one problem
- Next episode promise included
"""
    safe_name = "".join(char if char.isalnum() or char in "-_" else "-" for char in title.lower()).strip("-")[:70]
    path = store.generated / f"{item['id']}-{safe_name}.md"
    path.write_text(pack, encoding="utf-8")
    return path

