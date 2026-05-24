# apps/accounts/permissions.py

from rest_framework.permissions import BasePermission

from apps.accounts.models import UserRole


def get_user_profile(user):
    if not user or not user.is_authenticated:
        return None

    return getattr(user, "profile", None)


class IsAdminRole(BasePermission):
    message = "Only admin users can perform this action."

    def has_permission(self, request, view):
        profile = get_user_profile(request.user)

        if not profile:
            return False

        return profile.role == UserRole.ADMIN


class CanViewContent(BasePermission):
    message = "You do not have permission to view this resource."

    def has_permission(self, request, view):
        profile = get_user_profile(request.user)

        if not profile:
            return False

        return profile.role in {
            UserRole.ADMIN,
            UserRole.EDITOR,
            UserRole.VIEWER,
        }


class CanGenerateContent(BasePermission):
    message = "You do not have permission to generate content."

    def has_permission(self, request, view):
        profile = get_user_profile(request.user)

        if not profile:
            return False

        if profile.role == UserRole.ADMIN:
            return True

        return (
            profile.role == UserRole.EDITOR
            and profile.is_generation_enabled
        )


class CanApprovePaidGeneration(BasePermission):
    message = "Only admin users can approve paid generation actions."

    def has_permission(self, request, view):
        profile = get_user_profile(request.user)

        if not profile:
            return False

        return profile.role == UserRole.ADMIN


class CanAccessDevtools(BasePermission):
    message = "Only admin users can access devtools endpoints."

    def has_permission(self, request, view):
        profile = get_user_profile(request.user)

        if not profile:
            return False

        return profile.role == UserRole.ADMIN