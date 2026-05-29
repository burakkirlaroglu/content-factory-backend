# scripts/create_prod_like_test_users.py

from django.contrib.auth import get_user_model


User = get_user_model()


TEST_USERS = [
    {
        "username": "editor",
        "email": "editor@example.com",
        "password": "EditorPass123!",
        "role": "editor",
        "is_staff": False,
        "is_superuser": False,
        "is_generation_enabled": True,
    },
    {
        "username": "viewer",
        "email": "viewer@example.com",
        "password": "ViewerPass123!",
        "role": "viewer",
        "is_staff": False,
        "is_superuser": False,
        "is_generation_enabled": False,
    },
]


def set_if_field_exists(instance, field_name: str, value):
    field_names = {field.name for field in instance._meta.fields}

    if field_name in field_names:
        setattr(instance, field_name, value)
        return True

    return False


for item in TEST_USERS:
    user, created = User.objects.get_or_create(
        username=item["username"],
        defaults={
            "email": item["email"],
        },
    )

    user.email = item["email"]
    user.set_password(item["password"])

    set_if_field_exists(user, "role", item["role"])
    set_if_field_exists(user, "is_staff", item["is_staff"])
    set_if_field_exists(user, "is_superuser", item["is_superuser"])
    set_if_field_exists(user, "is_generation_enabled", item["is_generation_enabled"])

    if hasattr(user, "is_active"):
        user.is_active = True

    user.save()

    print(
        f"{'Created' if created else 'Updated'} user: "
        f"username={item['username']} "
        f"email={item['email']} "
        f"password={item['password']} "
        f"role={item['role']}"
    )
