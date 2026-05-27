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


class CanDownloadGeneratedMedia(BasePermission):
    """
    Generated media download permission.

    Rule:
    - Admin can download every generated media file.
    - Non-admin users can only download media for content they created.
    """

    message = "You do not have permission to download this generated media."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        profile = getattr(user, "profile", None)
        role = getattr(profile, "role", None)

        if role == UserRole.ADMIN:
            return True

        created_by_id = getattr(obj, "created_by_id", None)

        if created_by_id is None:
            return False

        return created_by_id == user.id
