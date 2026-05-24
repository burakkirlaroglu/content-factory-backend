# apps/accounts/serializers.py

from django.contrib.auth import authenticate
from rest_framework import serializers

from apps.accounts.models import UserProfile


class AuthUserSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    username = serializers.CharField()
    email = serializers.EmailField(allow_blank=True)
    role = serializers.CharField()
    is_generation_enabled = serializers.BooleanField()


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        username = attrs.get("username")
        password = attrs.get("password")

        user = authenticate(
            username=username,
            password=password,
        )

        if not user:
            raise serializers.ValidationError(
                "Invalid username or password."
            )

        if not user.is_active:
            raise serializers.ValidationError(
                "User account is disabled."
            )

        attrs["user"] = user
        return attrs


def serialize_auth_user(user) -> dict:
    profile, _ = UserProfile.objects.get_or_create(user=user)

    return {
        "id": user.id,
        "username": user.username,
        "email": user.email or "",
        "role": profile.role,
        "is_generation_enabled": profile.is_generation_enabled,
    }