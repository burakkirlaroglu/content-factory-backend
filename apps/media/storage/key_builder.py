# apps/media/storage/key_builder.py


class GeneratedMediaStorageKeyBuilder:
    """
    Builds stable object storage keys for generated media.

    These keys are intended to be stored in existing DB fields such as:
    - ContentMediaAsset.audio_path
    - ContentMediaAsset.subtitle_path
    - ContentMediaAsset.video_path
    - ContentShort.audio_path
    - ContentShort.video_path

    The field names still say "path", but after storage migration they represent
    storage keys, not permanent local filesystem paths.
    """

    @staticmethod
    def content_audio(content_id: int) -> str:
        return f"contents/{content_id}/audio/audio.mp3"

    @staticmethod
    def content_subtitle(content_id: int) -> str:
        return f"contents/{content_id}/subtitles/subtitle.ass"

    @staticmethod
    def content_video(content_id: int) -> str:
        return f"contents/{content_id}/videos/video.mp4"

    @staticmethod
    def short_audio(short_id: int) -> str:
        return f"shorts/{short_id}/audio/audio.mp3"

    @staticmethod
    def short_video(short_id: int) -> str:
        return f"shorts/{short_id}/videos/video.mp4"