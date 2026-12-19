from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from content_os import (
    LANGUAGES,
    PILLARS,
    PLATFORMS,
    STATUSES,
    append_row,
    build_weekly_pack,
    follower_snapshot,
    load_csv,
    make_store,
    save_dataframe,
)
from social_metrics import SocialMetric, collect_social_metrics


st.set_page_config(page_title="AgriTantra Content OS", page_icon="🌱", layout="wide")


def currency(value: float) -> str:
    return f"₹{value:,.0f}"


def social_config() -> dict[str, dict[str, str]]:
    try:
        return {
            section: {key: str(value) for key, value in st.secrets.get(section, {}).items()}
            for section in ("youtube", "meta", "linkedin")
        }
    except (FileNotFoundError, OSError):
        return {}


@st.cache_data(ttl="15m", max_entries=4, show_spinner="Checking social platforms…")
def live_social_metrics(config: dict[str, dict[str, str]]) -> list[SocialMetric]:
    return collect_social_metrics(config)


@st.fragment(run_every="30m")
def follower_cards(fallback: dict[str, int], target: int) -> None:
    live = {metric.platform: metric for metric in live_social_metrics(social_config())}
    with st.container(horizontal=True):
        for platform in PLATFORMS:
            metric = live[platform]
            followers = metric.followers if metric.followers is not None else fallback.get(platform, 0)
            remaining = max(target - followers, 0)
            st.metric(
                platform,
                f"{followers:,}",
                f"{remaining:,} remaining",
                delta_color="off",
                border=True,
                help=f"{metric.status}: {metric.detail}",
            )
    connected = sum(metric.status == "Connected" for metric in live.values())
    st.caption(
        f"Live connections: {connected}/4 · Automatically checks every 30 minutes · "
        "Manual data is used when an API is not connected."
    )


if "data_root" not in st.session_state:
    st.session_state.data_root = ""

with st.sidebar:
    st.title("AgriTantra")
    st.caption("One-year organic growth operating system")
    data_root = st.text_input(
        "Google Drive synced folder",
        value=st.session_state.data_root,
        placeholder=r"G:\My Drive\AgriTantra Content OS",
        help="Leave blank to use this project's local data folder.",
        key="drive_path_input",
    )
    st.session_state.data_root = data_root.strip()
    view = st.segmented_control(
        "Workspace",
        ["Command centre", "Content pipeline", "Weekly agent", "Metrics", "Budget", "Operating plan"],
        default="Command centre",
        required=True,
        key="workspace_view",
    )
    st.divider()
    st.caption("Primary audience: ambitious rural and small-town Indians aged 20–40.")

try:
    store = make_store(st.session_state.data_root or None)
except OSError as error:
    st.error(
        f"The configured data folder is unavailable: {error}",
        title="Storage connection failed",
    )
    st.stop()

content = load_csv(store.content)
metrics = load_csv(store.metrics)
budget = load_csv(store.budget)
campaign = load_csv(store.campaign) if store.campaign.exists() else pd.DataFrame()
latest = follower_snapshot(metrics)

st.title("AgriTantra Content OS", anchor=False)
st.caption(f"Data root: {store.root.resolve()}")

if view == "Command centre":
    current = dict(zip(latest["platform"], latest["followers"]))
    target = 30000
    follower_cards({key: int(value) for key, value in current.items()}, target)

    status_counts = content.groupby("status").size().reindex(STATUSES, fill_value=0).reset_index()
    status_counts.columns = ["status", "items"]
    follower_chart = latest.copy()
    follower_chart["target"] = target
    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            st.subheader("Current followers versus target")
            st.echarts_chart(
                {
                    "tooltip": {"trigger": "axis", "valueFormatter": "compact"},
                    "legend": {},
                    "dataset": {"source": follower_chart},
                    "xAxis": {"type": "category"},
                    "yAxis": {"type": "value"},
                    "series": [
                        {"name": "Followers", "type": "bar", "encode": {"x": "platform", "y": "followers"}},
                        {"name": "Target", "type": "line", "encode": {"x": "platform", "y": "target"}},
                    ],
                },
                height=330,
                alt="Follower progress toward 30,000 on YouTube, Instagram, Facebook and LinkedIn",
            )
    with right:
        with st.container(border=True):
            st.subheader("Annual content pipeline")
            st.echarts_chart(
                {
                    "tooltip": {"trigger": "axis", "valueFormatter": "compact"},
                    "dataset": {"source": status_counts},
                    "xAxis": {"type": "category"},
                    "yAxis": {"type": "value"},
                    "series": [{"type": "bar", "encode": {"x": "status", "y": "items"}}],
                },
                height=330,
                alt="Content items by production status, with most items currently in the idea stage",
            )

    next_items = content[content["status"] != "Published"].head(6)
    st.subheader("Next six weekly episodes")
    st.dataframe(
        next_items[["id", "publish_date", "title", "pillar", "status"]],
        hide_index=True,
        alt="The next six planned weekly AgriTantra episodes",
    )

    if not campaign.empty:
        st.subheader("Jagriti Yatra: next 14 days")
        st.caption("Post-Yatra facilitator campaign · 20 December 2026 to 2 January 2027")
        st.dataframe(
            campaign[["date", "day", "content", "platform", "format", "status"]],
            hide_index=True,
            alt="Fourteen-day Jagriti Yatra post-journey content campaign",
        )

elif view == "Content pipeline":
    st.header("Content pipeline", anchor=False)
    st.caption("Edit status, dates, language and notes. Changes save to the selected data folder.")
    edited = st.data_editor(
        content,
        key="content_editor",
        hide_index=True,
        disabled=["id", "week"],
        column_config={
            "publish_date": st.column_config.DateColumn("Publish date"),
            "pillar": st.column_config.SelectboxColumn("Pillar", options=PILLARS),
            "primary_language": st.column_config.SelectboxColumn("Language", options=LANGUAGES),
            "status": st.column_config.SelectboxColumn("Status", options=STATUSES),
        },
        alt="Editable annual content production pipeline",
    )
    if st.button("Save pipeline", type="primary", icon=":material/save:", key="save_pipeline"):
        save_dataframe(store.content, edited)
        st.success("Pipeline saved to the configured data folder.", title="Saved")

elif view == "Weekly agent":
    st.header("Weekly planning agent", anchor=False)
    candidates = content[content["status"] != "Published"]
    labels = {f"{row.id} — {row.title}": row._asdict() for row in candidates.itertuples(index=False)}
    selected_label = st.selectbox("Episode", labels.keys(), key="agent_episode")
    selected = labels[selected_label]
    st.table(
        {
            "Episode": selected["id"],
            "Pillar": selected["pillar"],
            "Language": selected["primary_language"],
            "Publish date": selected["publish_date"],
        },
        border="horizontal",
        width="content",
        alt="Selected episode details for the weekly planning agent",
    )
    st.markdown(
        "The agent creates an editable Markdown production pack with hooks, outline, five short-video cuts, visual plan and quality checklist."
    )
    if st.button("Generate weekly production pack", type="primary", icon=":material/auto_awesome:", key="generate_pack"):
        path = build_weekly_pack(selected, store)
        st.success(f"Created {path.name}", title="Production pack ready")
        st.download_button(
            "Download production pack",
            data=path.read_text(encoding="utf-8"),
            file_name=path.name,
            mime="text/markdown",
            icon=":material/download:",
            key="download_pack",
        )

elif view == "Metrics":
    st.header("Growth metrics", anchor=False)
    with st.form("metrics_form", border=True):
        row = st.container(horizontal=True, vertical_alignment="bottom")
        metric_date = row.date_input("Date", value=date.today(), key="metric_date")
        platform = row.selectbox("Platform", PLATFORMS, key="metric_platform")
        followers = row.number_input("Followers", min_value=0, step=1, key="metric_followers")
        views = row.number_input("Views", min_value=0, step=1, key="metric_views")
        reach = row.number_input("Reach", min_value=0, step=1, key="metric_reach")
        engagements = row.number_input("Engagements", min_value=0, step=1, key="metric_engagements")
        posts = row.number_input("Posts", min_value=0, step=1, key="metric_posts")
        submitted = st.form_submit_button("Add snapshot", type="primary", icon=":material/add_chart:")
    if submitted:
        append_row(
            store.metrics,
            {
                "date": metric_date.isoformat(),
                "platform": platform,
                "followers": followers,
                "reach": reach,
                "views": views,
                "watch_hours": 0,
                "engagements": engagements,
                "posts": posts,
            },
        )
        st.success("Metric snapshot saved.", title="Saved")
    st.dataframe(metrics.sort_values("date", ascending=False), hide_index=True, alt="Recorded social platform growth metrics")

elif view == "Budget":
    st.header("Monthly investment", anchor=False)
    planned = float(budget["planned"].sum())
    actual = float(budget["actual"].sum())
    with st.container(horizontal=True):
        st.metric("Planned", currency(planned), border=True)
        st.metric("Actual", currency(actual), border=True)
        st.metric("Available", currency(max(planned - actual, 0)), border=True)
    edited_budget = st.data_editor(
        budget,
        key="budget_editor",
        hide_index=True,
        column_config={
            "planned": st.column_config.NumberColumn("Planned", format="₹%.0f"),
            "actual": st.column_config.NumberColumn("Actual", format="₹%.0f"),
        },
        alt="Editable monthly AgriTantra content investment budget",
    )
    if st.button("Save budget", type="primary", icon=":material/save:", key="save_budget"):
        save_dataframe(store.budget, edited_budget)
        st.success("Budget saved.", title="Saved")

elif view == "Operating plan":
    st.header("One-year operating plan", anchor=False)
    plan = pd.DataFrame(
        [
            ["Q1", "Discovery", "12 long videos, 60 shorts, test languages and hooks", "Find two winning pillars"],
            ["Q2", "Focus", "Repeat winning series, two collaborations monthly", "Build repeat viewers"],
            ["Q3", "Authority", "Case studies, interviews, monthly workshop", "Become a trusted mentor"],
            ["Q4", "Scale", "Dub top catalogue and expand proven formats", "Push each platform toward 30K"],
        ],
        columns=["Quarter", "Mission", "Work", "Outcome"],
    )
    st.table(plan, alt="Quarterly operating plan for the AgriTantra one-year growth programme")
    st.subheader("Adobe production system")
    st.info(
        "Use the one-year Adobe benefit from Airtel as the primary editing and design system. "
        "Do not buy another editing, thumbnail or avatar subscription until the exact Adobe "
        "entitlement has been checked.",
        title="Included software benefit",
        icon=":material/redeem:",
    )
    st.table(
        pd.DataFrame(
            [
                ["Adobe Express", "Thumbnails, carousels, brand templates and social graphics"],
                ["Premiere Rush or Premiere Pro", "Long-video editing and five vertical cuts"],
                ["Adobe Podcast Enhance", "Clean Godox microphone narration, if included"],
                ["Adobe Firefly", "Supporting visuals and avatar backgrounds"],
                ["Character Animator", "Reusable faceless presenter, if included"],
                ["Lightroom", "Improve phone, DSLR and field photographs"],
            ],
            columns=["Adobe tool", "AgriTantra use"],
        ),
        alt="Adobe tools mapped to AgriTantra production tasks, subject to the Airtel plan entitlement",
    )
    st.caption(
        "Record the benefit expiry date and future renewal price. Keep original project files in "
        "Google Drive even when Creative Cloud storage is available."
    )
    st.subheader("Sustainable weekly rhythm")
    st.markdown(
        """
- **Monday–Thursday:** 45–75 minutes per evening for research, scripts and voiceovers.
- **Friday:** 30 minutes for analytics; otherwise rest.
- **Saturday:** 4–5 hours for batch recording and field footage.
- **Sunday:** 3–4 hours for editing, packaging and scheduling.
- **Weekly limit:** approximately 11–13 hours, including one protected family evening.
"""
    )
    st.subheader("Weekly Adobe workflow")
    st.markdown(
        """
1. **Wednesday:** finish the script and visual storyboard.
2. **Thursday:** record narration and clean the audio with the included Adobe tools.
3. **Saturday:** capture original field, travel, DSLR, action-camera and drone footage.
4. **Sunday morning:** edit the 8–12 minute master video.
5. **Sunday afternoon:** reframe the master into five vertical clips and add captions.
6. Create one thumbnail, one LinkedIn post and one reusable regional-language template.
7. Export watermark-free files, archive them in Google Drive and schedule publication.
"""
    )
    st.subheader("Non-negotiable quality rules")
    st.markdown(
        """
1. One clearly defined viewer and one problem per video.
2. Original experience, calculation, field evidence or framework in every episode.
3. No purchased followers, engagement pods or mass follow requests.
4. Avatar appears in no more than roughly 25% of a long video.
5. Review analytics every four weeks; expand the top 20% and stop the bottom 30% after enough tests.
"""
    )

