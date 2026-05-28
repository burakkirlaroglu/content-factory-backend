# apps/media/services/media_temp_path_service.py

from pathlib import Path

from apps.media.services.media_asset_path_service import MediaAssetPathService


class MediaTempPathService:
    """
    Builds temporary local file paths for generated media.

    These paths are working files only.
    They are not intended to be permanent storage paths.

    Permanent generated media should be uploaded through GeneratedMediaStorageService.
    """

    @classmethod
    def get_content_workdir(cls, content_id: int) -> Path:
        path = MediaAssetPathService.get_workdir() / "contents" / str(content_id)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @classmethod
    def get_short_workdir(cls, short_id: int) -> Path:
        path = MediaAssetPathService.get_workdir() / "shorts" / str(short_id)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @classmethod
    def content_audio_path(cls, content_id: int) -> Path:
        return cls.get_content_workdir(content_id) / "audio.mp3"

    @classmethod
    def content_subtitle_path(cls, content_id: int) -> Path:
        return cls.get_content_workdir(content_id) / "subtitle.ass"

    @classmethod
    def content_video_path(cls, content_id: int) -> Path:
        return cls.get_content_workdir(content_id) / "video.mp4"

    @classmethod
    def short_audio_path(cls, short_id: int) -> Path:
        return cls.get_short_workdir(short_id) / "audio.mp3"

    @classmethod
    def short_video_path(cls, short_id: int) -> Path:
        return cls.get_short_workdir(short_id) / "video.mp4"

    @staticmethod
    def remove_file_if_exists(path: str | Path) -> None:
        file_path = Path(path)

        if file_path.exists() and file_path.is_file():
            file_path.unlink()

    @staticmethod
    def cleanup_directory_if_empty(path: str | Path) -> None:
        directory = Path(path)

        if not directory.exists() or not directory.is_dir():
            return

        try:
            directory.rmdir()
        except OSError:
            # Directory is not empty.
            return