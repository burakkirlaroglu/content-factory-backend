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

    Supported objects:
    - Content
    - ContentShort-like objects with content.created_by
    """

    message = "You do not have permission to download this generated media."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        profile = get_user_profile(user)
        role = profile.role

        if role == UserRole.ADMIN:
            return True

        owner_id = self._get_owner_id(obj)

        if owner_id is None:
            return False

        return owner_id == user.id

    @staticmethod
    def _get_owner_id(obj) -> int | None:
        direct_owner_id = getattr(obj, "created_by_id", None)

        if direct_owner_id is not None:
            return direct_owner_id

        content = getattr(obj, "content", None)

        if content is not None:
            return getattr(content, "created_by_id", None)

        return None
