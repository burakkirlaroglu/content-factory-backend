# apps/analytics/services/youtube_basic_stats_service.py

from __future__ import annotations

import logging
from dataclasses import dataclass

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


class YouTubeBasicStatsError(Exception):
    pass


@dataclass(frozen=True)
class YouTubeVideoBasicStats:
    youtube_video_id: str
    view_count: int
    like_count: int
    comment_count: int
    raw_payload: dict


class YouTubeBasicStatsService:
    API_URL = "https://www.googleapis.com/youtube/v3/videos"
    MAX_BATCH_SIZE = 50

    @classmethod
    def fetch_video_stats(cls, youtube_video_ids: list[str]) -> dict[str, YouTubeVideoBasicStats]:
        clean_ids = cls._normalize_video_ids(youtube_video_ids)

        if not clean_ids:
            return {}

        api_key = getattr(settings, "YOUTUBE_DATA_API_KEY", "")

        if not api_key:
            raise YouTubeBasicStatsError("YOUTUBE_DATA_API_KEY is not configured.")

        output: dict[str, YouTubeVideoBasicStats] = {}

        for batch in cls._chunk(clean_ids, cls.MAX_BATCH_SIZE):
            output.update(
                cls._fetch_video_stats_batch(
                    youtube_video_ids=batch,
                    api_key=api_key,
                )
            )

        return output

    @classmethod
    def _fetch_video_stats_batch(
        cls,
        youtube_video_ids: list[str],
        api_key: str,
    ) -> dict[str, YouTubeVideoBasicStats]:
        params = {
            "part": "statistics",
            "id": ",".join(youtube_video_ids),
            "key": api_key,
        }

        response = requests.get(
            cls.API_URL,
            params=params,
            timeout=30,
        )

        if response.status_code >= 400:
            raise YouTubeBasicStatsError(
                f"YouTube Data API failed: {response.status_code} - {response.text}"
            )

        payload = response.json()
        items = payload.get("items") or []

        stats_by_video_id: dict[str, YouTubeVideoBasicStats] = {}

        for item in items:
            youtube_video_id = item.get("id")
            statistics = item.get("statistics") or {}

            if not youtube_video_id:
                continue

            stats_by_video_id[youtube_video_id] = YouTubeVideoBasicStats(
                youtube_video_id=youtube_video_id,
                view_count=cls._to_int(statistics.get("viewCount")),
                like_count=cls._to_int(statistics.get("likeCount")),
                comment_count=cls._to_int(statistics.get("commentCount")),
                raw_payload=item,
            )

        missing_ids = set(youtube_video_ids) - set(stats_by_video_id.keys())

        if missing_ids:
            logger.warning(
                "Some YouTube video stats were not returned. missing_ids=%s",
                sorted(missing_ids),
            )

        return stats_by_video_id

    @staticmethod
    def _normalize_video_ids(youtube_video_ids: list[str]) -> list[str]:
        seen = set()
        output = []

        for value in youtube_video_ids:
            video_id = str(value or "").strip()

            if not video_id:
                continue

            if video_id in seen:
                continue

            seen.add(video_id)
            output.append(video_id)

        return output

    @staticmethod
    def _to_int(value) -> int:
        try:
            return int(value)
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def _chunk(values: list[str], size: int):
        for index in range(0, len(values), size):
            yield values[index : index + size]