# apps/settings/serializers.py

from rest_framework import serializers

from apps.settings.models import AppSetting
from apps.settings.registry import get_setting_definition


class AppSettingSerializer(serializers.ModelSerializer):
    allowed_values = serializers.SerializerMethodField()

    class Meta:
        model = AppSetting
        fields = [
            "key",
            "value",
            "description",
            "allowed_values",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "key",
            "description",
            "allowed_values",
            "created_at",
            "updated_at",
        ]

    def get_allowed_values(self, obj):
        definition = get_setting_definition(obj.key)

        if definition is None:
            return []

        return definition.allowed_values