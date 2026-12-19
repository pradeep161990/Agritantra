from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class SocialMetric:
    platform: str
    followers: int | None
    status: str
    detail: str


def _get_json(url: str, headers: dict[str, str] | None = None) -> dict[str, Any]:
    request = Request(url, headers=headers or {})
    try:
        with urlopen(request, timeout=12) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise RuntimeError(f"API returned HTTP {error.code}") from error
    except URLError as error:
        raise RuntimeError("API connection failed") from error


def fetch_youtube(api_key: str, channel: str) -> SocialMetric:
    identifier = channel.strip()
    query = {"part": "statistics", "key": api_key}
    if identifier.startswith("UC"):
        query["id"] = identifier
    else:
        query["forHandle"] = identifier.removeprefix("@")
    payload = _get_json(
        "https://www.googleapis.com/youtube/v3/channels?" + urlencode(query)
    )
    items = payload.get("items", [])
    if not items:
        raise RuntimeError("YouTube channel was not found")
    count = int(items[0]["statistics"]["subscriberCount"])
    return SocialMetric("YouTube", count, "Connected", "YouTube Data API")


def fetch_instagram(access_token: str, user_id: str) -> SocialMetric:
    query = urlencode({"fields": "followers_count", "access_token": access_token})
    payload = _get_json(f"https://graph.facebook.com/v27.0/{user_id}?{query}")
    return SocialMetric(
        "Instagram", int(payload["followers_count"]), "Connected", "Meta Graph API"
    )


def fetch_facebook(access_token: str, page_id: str) -> SocialMetric:
    query = urlencode({"fields": "followers_count", "access_token": access_token})
    payload = _get_json(f"https://graph.facebook.com/v27.0/{page_id}?{query}")
    return SocialMetric(
        "Facebook", int(payload["followers_count"]), "Connected", "Meta Graph API"
    )


def fetch_linkedin(access_token: str, api_version: str) -> SocialMetric:
    payload = _get_json(
        "https://api.linkedin.com/rest/memberFollowersCount?q=me",
        {
            "Authorization": f"Bearer {access_token}",
            "LinkedIn-Version": api_version,
            "X-Restli-Protocol-Version": "2.0.0",
        },
    )
    items = payload.get("elements", [])
    if not items:
        raise RuntimeError("LinkedIn returned no follower data")
    count = int(items[0]["memberFollowersCount"])
    return SocialMetric("LinkedIn", count, "Connected", "LinkedIn Community API")


def collect_social_metrics(config: dict[str, dict[str, str]]) -> list[SocialMetric]:
    results: list[SocialMetric] = []
    integrations = [
        (
            "YouTube",
            "youtube",
            ("api_key", "channel"),
            lambda values: fetch_youtube(values["api_key"], values["channel"]),
        ),
        (
            "Instagram",
            "meta",
            ("access_token", "instagram_user_id"),
            lambda values: fetch_instagram(
                values["access_token"], values["instagram_user_id"]
            ),
        ),
        (
            "Facebook",
            "meta",
            ("access_token", "facebook_page_id"),
            lambda values: fetch_facebook(
                values["access_token"], values["facebook_page_id"]
            ),
        ),
        (
            "LinkedIn",
            "linkedin",
            ("access_token", "api_version"),
            lambda values: fetch_linkedin(
                values["access_token"], values["api_version"]
            ),
        ),
    ]
    for platform, section, required, fetcher in integrations:
        values = config.get(section, {})
        if not all(values.get(key, "").strip() for key in required):
            results.append(SocialMetric(platform, None, "Setup required", "Using manual data"))
            continue
        try:
            results.append(fetcher(values))
        except (KeyError, TypeError, ValueError, RuntimeError) as error:
            results.append(SocialMetric(platform, None, "Connection error", str(error)))
    return results
