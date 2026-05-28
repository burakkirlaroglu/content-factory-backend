# apps/settings/registry.py

from dataclasses import dataclass


@dataclass(frozen=True)
class SettingDefinition:
    key: str
    default: str
    allowed_values: list[str] | None = None
    description: str = ""


class AppSettingKeys:
    TTS_MODE = "tts_mode"
    SHORTS_BACKGROUND_MUSIC_PATH = "shorts_background_music_path"
    SHORTS_BACKGROUND_MUSIC_VOLUME = "shorts_background_music_volume"


class TTSMode:
    REAL = "real"
    SILENT = "silent"


SETTING_DEFINITIONS: dict[str, SettingDefinition] = {
    AppSettingKeys.TTS_MODE: SettingDefinition(
        key=AppSettingKeys.TTS_MODE,
        default=TTSMode.REAL,
        allowed_values=[
            TTSMode.REAL,
            TTSMode.SILENT,
        ],
        description="Controls whether audio generation uses real TTS or silent mock audio.",
    ),
    AppSettingKeys.SHORTS_BACKGROUND_MUSIC_PATH: SettingDefinition(
        key=AppSettingKeys.SHORTS_BACKGROUND_MUSIC_PATH,
        default="assets/media/music/background20.mp3",
        allowed_values=None,
        description="Default background music path used while rendering shorts.",
    ),
    AppSettingKeys.SHORTS_BACKGROUND_MUSIC_VOLUME: SettingDefinition(
        key=AppSettingKeys.SHORTS_BACKGROUND_MUSIC_VOLUME,
        default="0.18",
        allowed_values=None,
        description="Default background music volume for shorts. Value must be between 0.0 and 1.0.",
    ),
}


def get_setting_definition(key: str) -> SettingDefinition | None:
    return SETTING_DEFINITIONS.get(key)


def get_allowed_setting_keys() -> list[str]:
    return list(SETTING_DEFINITIONS.keys())