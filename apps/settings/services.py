# apps/settings/services.py

from apps.settings.models import AppSetting
from apps.settings.registry import (
    AppSettingKeys,
    SETTING_DEFINITIONS,
    get_setting_definition,
)


class AppSettingError(Exception):
    pass


class UnknownAppSettingError(AppSettingError):
    pass


class InvalidAppSettingValueError(AppSettingError):
    pass


class AppSettingService:
    @staticmethod
    def get_value(key: str) -> str:
        definition = get_setting_definition(key)

        if definition is None:
            raise UnknownAppSettingError(f"Unknown setting key: {key}")

        setting, _ = AppSetting.objects.get_or_create(
            key=key,
            defaults={
                "value": definition.default,
                "description": definition.description,
            },
        )

        return setting.value

    @staticmethod
    def set_value(key: str, value: str) -> AppSetting:
        definition = get_setting_definition(key)

        if definition is None:
            raise UnknownAppSettingError(f"Unknown setting key: {key}")

        value = str(value).strip()

        if definition.allowed_values is not None and value not in definition.allowed_values:
            raise InvalidAppSettingValueError(
                f"Invalid value '{value}' for setting '{key}'. "
                f"Allowed values: {definition.allowed_values}"
            )

        AppSettingService._validate_custom_setting_value(
            key=key,
            value=value,
        )

        setting, _ = AppSetting.objects.update_or_create(
            key=key,
            defaults={
                "value": value,
                "description": definition.description,
            },
        )

        return setting

    @staticmethod
    def list_settings() -> list[AppSetting]:
        settings = []

        for key, definition in SETTING_DEFINITIONS.items():
            setting, _ = AppSetting.objects.get_or_create(
                key=key,
                defaults={
                    "value": definition.default,
                    "description": definition.description,
                },
            )
            settings.append(setting)

        return settings

    @staticmethod
    def _validate_custom_setting_value(key: str, value: str):
        if key == AppSettingKeys.SHORTS_BACKGROUND_MUSIC_VOLUME:
            try:
                volume = float(value)
            except (TypeError, ValueError):
                raise InvalidAppSettingValueError(
                    "shorts_background_music_volume must be a number between 0.0 and 1.0."
                )

            if volume < 0.0 or volume > 1.0:
                raise InvalidAppSettingValueError(
                    "shorts_background_music_volume must be between 0.0 and 1.0."
                )

        if key == AppSettingKeys.SHORTS_BACKGROUND_MUSIC_PATH and not value:
            raise InvalidAppSettingValueError(
                "shorts_background_music_path cannot be empty."
            )