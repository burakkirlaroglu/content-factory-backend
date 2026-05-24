# apps/publishing/services/youtube_service.py

from __future__ import annotations

from pathlib import Path
from typing import Any

from django.conf import settings
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from apps.learning.services.learning_data_service import LearningDataService
from apps.media.services.media_asset_service import MediaAssetService
from apps.publishing.services.publication_service import YouTubePublicationService


class YouTubeService:
    SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
    API_SERVICE_NAME = "youtube"
    API_VERSION = "v3"

    DEFAULT_TAGS = [
        "learn english",
        "english conversation",
        "english listening practice",
        "a2 english",
        "english speaking practice",
        "daily english conversation",
    ]

    def __init__(self):
        self.client_secret_path = Path(
            getattr(
                settings,
                "YOUTUBE_CLIENT_SECRET_FILE",
                Path(settings.BASE_DIR) / "config" / "youtube" / "client_secret.json",
            )
        )

        self.token_path = Path(
            getattr(
                settings,
                "YOUTUBE_TOKEN_FILE",
                Path(settings.BASE_DIR) / "config" / "youtube" / "token.json",
            )
        )

        self.youtube = self._build_client()

    def upload_content(self, content) -> dict[str, Any]:
        video_path = self._get_video_path(content)

        if not video_path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")

        title = self._build_title(content)
        description = self._build_description(content)
        tags = self._build_tags(content)

        body = {
            "snippet": {
                "title": title,
                "description": description,
                "tags": tags,
                "categoryId": "27",
                "defaultLanguage": "en",
                "defaultAudioLanguage": "en",
            },
            "status": {
                "privacyStatus": "private",
                "selfDeclaredMadeForKids": False,
            },
        }

        media = MediaFileUpload(
            str(video_path),
            mimetype="video/mp4",
            chunksize=1024 * 1024 * 8,
            resumable=True,
        )

        request = self.youtube.videos().insert(
            part="snippet,status",
            body=body,
            media_body=media,
        )

        response = None

        while response is None:
            _, response = request.next_chunk()

        return response

    def _get_video_path(self, content) -> Path:
        media_payload = MediaAssetService.get_payload_for_content(content)
        raw_video_path = media_payload.get("video_path")

        if not raw_video_path:
            raise FileNotFoundError(
                f"Video path is empty for content_id={content.id}"
            )

        video_path = Path(str(raw_video_path))

        if video_path.is_absolute():
            return video_path

        base_dir = Path(settings.BASE_DIR)
        media_root = Path(
            getattr(
                settings,
                "MEDIA_ROOT",
                base_dir / "media",
            )
        )

        if not media_root.is_absolute():
            media_root = base_dir / media_root

        candidate_from_media_root = (media_root / video_path).resolve()
        candidate_from_base_dir = (base_dir / video_path).resolve()

        if candidate_from_media_root.exists():
            return candidate_from_media_root

        return candidate_from_base_dir

    def _build_client(self):
        creds = self._load_credentials()

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                creds = self._run_oauth_flow()

            self._save_credentials(creds)

        return build(
            self.API_SERVICE_NAME,
            self.API_VERSION,
            credentials=creds,
        )

    def _load_credentials(self):
        if not self.token_path.exists():
            return None

        return Credentials.from_authorized_user_file(
            str(self.token_path),
            self.SCOPES,
        )

    def _save_credentials(self, creds: Credentials):
        self.token_path.parent.mkdir(parents=True, exist_ok=True)

        self.token_path.write_text(
            creds.to_json(),
            encoding="utf-8",
        )

    def _run_oauth_flow(self):
        if not self.client_secret_path.exists():
            raise FileNotFoundError(
                f"YouTube client secret file not found: {self.client_secret_path}"
            )

        flow = InstalledAppFlow.from_client_secrets_file(
            str(self.client_secret_path),
            self.SCOPES,
        )

        return flow.run_local_server(
            port=0,
            prompt="consent",
            access_type="offline",
        )

    def _build_title(self, content) -> str:
        publication_payload = YouTubePublicationService.get_payload_for_content(content)

        return str(
            publication_payload.get("title")
            or content.title
        )[:100]

    def _build_tags(self, content) -> list[str]:
        publication_payload = YouTubePublicationService.get_payload_for_content(content)

        tags = []

        publication_tags = publication_payload.get("tags") or []

        if isinstance(publication_tags, list):
            tags.extend(publication_tags)

        elif isinstance(publication_tags, str):
            tags.extend(
                [
                    item.strip()
                    for item in publication_tags.split(",")
                    if item.strip()
                ]
            )

        tags.extend(self.DEFAULT_TAGS)

        clean_tags = []
        seen = set()

        for tag in tags:
            tag = str(tag).strip().lower()

            if not tag or tag in seen:
                continue

            clean_tags.append(tag)
            seen.add(tag)

        return clean_tags[:15]

    def _build_description(self, content) -> str:
        publication_payload = YouTubePublicationService.get_payload_for_content(content)

        if publication_payload.get("description"):
            return str(publication_payload["description"])

        return self._default_description(content)

    def _default_description(self, content) -> str:
        learning_payload = LearningDataService.get_payload_for_content(content)

        vocabulary = self._format_vocabulary(learning_payload["vocabulary"])
        expressions = self._format_expressions(learning_payload["useful_expressions"])
        grammar = self._format_grammar(learning_payload["grammar_notes"])

        return f"""Practice English listening with a natural, real conversation.

In this video, Olivia and William talk about {content.topic}

This conversation is designed to help you:
• improve your listening skills
• understand natural English in context
• learn useful vocabulary and expressions
• feel more confident when speaking

━━━━━━━━━━━━━━━━━━━━━━
🔤 Vocabulary
━━━━━━━━━━━━━━━━━━━━━━
{vocabulary}

━━━━━━━━━━━━━━━━━━━━━━
💬 Useful Expressions
━━━━━━━━━━━━━━━━━━━━━━
{expressions}

━━━━━━━━━━━━━━━━━━━━━━
📘 Grammar Notes
━━━━━━━━━━━━━━━━━━━━━━
{grammar}

━━━━━━━━━━━━━━━━━━━━━━
🎧 Listening Tip
━━━━━━━━━━━━━━━━━━━━━━
Listen once without subtitles, then listen again with subtitles to improve both understanding and pronunciation.

This video uses original educational content and synthetic voices designed for English learning.

If this conversation helps you, consider subscribing for more natural English practice.

#learnenglish #englishconversation #englishlistening #a2english
""".strip()

    @staticmethod
    def _format_vocabulary(items: list[dict[str, Any]]) -> str:
        if not items:
            return "• Vocabulary notes will be added soon."

        lines = []

        for item in items[:5]:
            word = item.get("word", "")
            part_of_speech = item.get("part_of_speech", "")
            meaning = item.get("meaning", "")
            example = item.get("example", "")

            label = word

            if part_of_speech:
                label = f"{word} ({part_of_speech})"

            lines.append(f"• {label} — {meaning}")

            if example:
                lines.append(f"  → {example}")

        return "\n".join(lines)

    @staticmethod
    def _format_expressions(items: list[dict[str, Any]]) -> str:
        if not items:
            return "• Useful expressions will be added soon."

        lines = []

        for item in items[:5]:
            expression = item.get("expression", "")
            meaning = item.get("meaning", "")
            example = item.get("example", "")

            lines.append(f"• {expression} — {meaning}")

            if example:
                lines.append(f"  → {example}")

        return "\n".join(lines)

    @staticmethod
    def _format_grammar(items: list[dict[str, Any]]) -> str:
        if not items:
            return "• Grammar notes will be added soon."

        lines = []

        for item in items[:4]:
            pattern = item.get("title") or item.get("pattern") or ""
            explanation = item.get("explanation", "")

            lines.append(f"• {pattern} — {explanation}")

            examples = item.get("examples") or []

            if isinstance(examples, list):
                for example in examples[:2]:
                    if isinstance(example, str) and example.strip():
                        lines.append(f"  → {example.strip()}")

        return "\n".join(lines)