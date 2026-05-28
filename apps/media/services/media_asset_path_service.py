# apps/media/services/media_asset_path_service.py

from pathlib import Path

from django.conf import settings


class MediaAssetPathMissingError(FileNotFoundError):
    pass


class MediaAssetPathService:
    @staticmethod
    def get_workdir() -> Path:
        path = Path(settings.MEDIA_WORKDIR)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @staticmethod
    def get_assets_root() -> Path:
        return Path(settings.MEDIA_ASSETS_ROOT)

    @staticmethod
    def get_intro_video_path() -> Path:
        return Path(settings.MEDIA_INTRO_VIDEO_PATH)

    @staticmethod
    def get_background_video_path() -> Path:
        return Path(settings.MEDIA_BACKGROUND_VIDEO_PATH)

    @staticmethod
    def get_intro_music_path() -> Path:
        return Path(settings.MEDIA_INTRO_MUSIC_PATH)

    @staticmethod
    def get_outro_music_path() -> Path:
        return Path(settings.MEDIA_OUTRO_MUSIC_PATH)

    @staticmethod
    def get_background_music_path() -> Path:
        return Path(settings.MEDIA_BACKGROUND_MUSIC_PATH)

    @classmethod
    def assert_file_exists(cls, path: str | Path, label: str) -> Path:
        file_path = Path(path)

        if not file_path.exists():
            raise MediaAssetPathMissingError(
                f"{label} does not exist. path={file_path}"
            )

        if not file_path.is_file():
            raise MediaAssetPathMissingError(
                f"{label} is not a file. path={file_path}"
            )

        return file_path