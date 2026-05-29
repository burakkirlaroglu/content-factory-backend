# scripts/api_smoke_test.py

from __future__ import annotations

import os
import sys
import time
from dataclasses import dataclass
from typing import Any

import requests


BASE_URL = os.getenv("API_BASE_URL", "http://localhost").rstrip("/")

# Login endpoint. If your backend uses a different path, override with env:
# AUTH_LOGIN_PATH=/api/auth/login/
AUTH_LOGIN_PATH = os.getenv("AUTH_LOGIN_PATH", "/api/auth/login/")

CONTENT_ID = os.getenv("CONTENT_ID", "").strip()
SHORT_ID = os.getenv("SHORT_ID", "").strip()

TIMEOUT_SECONDS = int(os.getenv("API_TIMEOUT_SECONDS", "30"))


@dataclass(frozen=True)
class TestUser:
    label: str
    username: str
    password: str
    enabled: bool = True


@dataclass(frozen=True)
class Endpoint:
    name: str
    method: str
    path: str
    expected_statuses: tuple[int, ...] = (200,)
    auth_required: bool = True
    stream: bool = False


def env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)

    if value is None:
        return default

    return value.strip().lower() in {"1", "true", "yes", "on"}


def build_test_users() -> list[TestUser]:
    """
    Optional users:

    ADMIN_USERNAME / ADMIN_PASSWORD
    EDITOR_USERNAME / EDITOR_PASSWORD
    VIEWER_USERNAME / VIEWER_PASSWORD

    If a username/password pair is missing, that user is skipped.
    """

    users = [
        TestUser(
            label="admin",
            username=os.getenv("ADMIN_USERNAME", "").strip(),
            password=os.getenv("ADMIN_PASSWORD", "").strip(),
        ),
        TestUser(
            label="editor",
            username=os.getenv("EDITOR_USERNAME", "").strip(),
            password=os.getenv("EDITOR_PASSWORD", "").strip(),
        ),
        TestUser(
            label="viewer",
            username=os.getenv("VIEWER_USERNAME", "").strip(),
            password=os.getenv("VIEWER_PASSWORD", "").strip(),
        ),
    ]

    return [
        user
        for user in users
        if user.enabled and user.username and user.password
    ]


def extract_access_token(payload: dict[str, Any]) -> str:
    """
    Supports common login response shapes:

    {
      "access": "...",
      "refresh": "..."
    }

    {
      "token": "..."
    }

    {
      "access_token": "..."
    }

    {
      "data": {
        "access": "..."
      }
    }
    """

    candidates = [
        payload.get("access"),
        payload.get("token"),
        payload.get("access_token"),
        payload.get("jwt"),
    ]

    data = payload.get("data")

    if isinstance(data, dict):
        candidates.extend(
            [
                data.get("access"),
                data.get("token"),
                data.get("access_token"),
                data.get("jwt"),
            ]
        )

    for value in candidates:
        if isinstance(value, str) and value.strip():
            return value.strip()

    raise ValueError(
        "Could not extract access token from login response. "
        f"Response keys={list(payload.keys())}"
    )


def login_user(user: TestUser) -> str:
    url = f"{BASE_URL}{AUTH_LOGIN_PATH}"

    payload_candidates = [
        {
            "username": user.username,
            "password": user.password,
        },
        {
            "email": user.username,
            "password": user.password,
        },
    ]

    last_error = None

    for payload in payload_candidates:
        try:
            response = requests.post(
                url,
                json=payload,
                timeout=TIMEOUT_SECONDS,
                headers={
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                },
            )

            if response.status_code >= 400:
                last_error = (
                    f"status={response.status_code} "
                    f"body={response.text[:500]}"
                )
                continue

            data = response.json()
            return extract_access_token(data)

        except Exception as exc:
            last_error = str(exc)

    raise RuntimeError(
        f"Login failed for user={user.label} username={user.username}. "
        f"Last error: {last_error}"
    )


def build_headers(token: str | None = None) -> dict[str, str]:
    headers = {
        "Accept": "application/json, */*",
    }

    if token:
        headers["Authorization"] = f"Bearer {token}"

    return headers


def request_endpoint(endpoint: Endpoint, token: str | None) -> dict[str, Any]:
    url = f"{BASE_URL}{endpoint.path}"
    headers = build_headers(token if endpoint.auth_required else None)

    started_at = time.perf_counter()

    try:
        response = requests.request(
            method=endpoint.method,
            url=url,
            headers=headers,
            timeout=TIMEOUT_SECONDS,
            stream=endpoint.stream,
        )

        elapsed_ms = round((time.perf_counter() - started_at) * 1000, 2)

        content_type = response.headers.get("Content-Type", "")
        content_length = response.headers.get("Content-Length", "")

        body_preview = ""

        if endpoint.stream:
            first_chunk = next(response.iter_content(chunk_size=512), b"")
            body_preview = f"<binary stream first_chunk={len(first_chunk)} bytes>"
            response.close()
        else:
            body_preview = response.text[:500].replace("\n", "\\n")

        passed = response.status_code in endpoint.expected_statuses

        return {
            "name": endpoint.name,
            "method": endpoint.method,
            "url": url,
            "status_code": response.status_code,
            "expected_statuses": endpoint.expected_statuses,
            "passed": passed,
            "elapsed_ms": elapsed_ms,
            "content_type": content_type,
            "content_length": content_length,
            "body_preview": body_preview,
        }

    except requests.RequestException as exc:
        elapsed_ms = round((time.perf_counter() - started_at) * 1000, 2)

        return {
            "name": endpoint.name,
            "method": endpoint.method,
            "url": url,
            "status_code": None,
            "expected_statuses": endpoint.expected_statuses,
            "passed": False,
            "elapsed_ms": elapsed_ms,
            "content_type": "",
            "content_length": "",
            "body_preview": f"REQUEST ERROR: {exc}",
        }


def get_public_endpoints() -> list[Endpoint]:
    return [
        Endpoint(
            name="Nginx health",
            method="GET",
            path="/nginx-health",
            expected_statuses=(200,),
            auth_required=False,
        ),
        Endpoint(
            name="API health",
            method="GET",
            path="/api/health/",
            expected_statuses=(200,),
            auth_required=False,
        ),
    ]


def get_authenticated_endpoints_for_user(user_label: str) -> list[Endpoint]:
    """
    Expected statuses are intentionally role-aware for sensitive/admin-like endpoints.

    For editor/admin:
      most normal endpoints should be 200.

    For viewer:
      generation/admin/devtools endpoints may return 403.
    """

    is_viewer = user_label == "viewer"

    endpoints: list[Endpoint] = [
        Endpoint(
            name="Content list",
            method="GET",
            path="/api/contents/",
            expected_statuses=(200, 403) if is_viewer else (200,),
        ),
        Endpoint(
            name="Learning posts list",
            method="GET",
            path="/api/learning-posts/",
            expected_statuses=(200, 403, 404),
        ),
        Endpoint(
            name="Settings list",
            method="GET",
            path="/api/settings/",
            expected_statuses=(200, 403, 404),
        ),
        Endpoint(
            name="Devtools infra status",
            method="GET",
            path="/api/devtools/infra-status/",
            expected_statuses=(200, 403, 404),
        ),
        Endpoint(
            name="Shorts list",
            method="GET",
            path="/api/shorts/",
            expected_statuses=(200, 403, 404),
        ),
    ]

    if CONTENT_ID:
        # For viewer, downloading another user's content should ideally be 403.
        # But if CONTENT_ID belongs to viewer, it may be 200.
        # So viewer allows 200/403/404 here.
        download_expected = (200, 404) if not is_viewer else (200, 403, 404)

        endpoints.extend(
            [
                Endpoint(
                    name=f"Content detail #{CONTENT_ID}",
                    method="GET",
                    path=f"/api/contents/{CONTENT_ID}/",
                    expected_statuses=(200, 403, 404) if is_viewer else (200, 404),
                ),
                Endpoint(
                    name=f"Content audio download #{CONTENT_ID}",
                    method="GET",
                    path=f"/api/contents/{CONTENT_ID}/download/audio/",
                    expected_statuses=download_expected,
                    stream=True,
                ),
                Endpoint(
                    name=f"Content subtitle download #{CONTENT_ID}",
                    method="GET",
                    path=f"/api/contents/{CONTENT_ID}/download/subtitle/",
                    expected_statuses=download_expected,
                    stream=True,
                ),
                Endpoint(
                    name=f"Content video download #{CONTENT_ID}",
                    method="GET",
                    path=f"/api/contents/{CONTENT_ID}/download/video/",
                    expected_statuses=download_expected,
                    stream=True,
                ),
                Endpoint(
                    name=f"Content invalid asset type #{CONTENT_ID}",
                    method="GET",
                    path=f"/api/contents/{CONTENT_ID}/download/banana/",
                    expected_statuses=(400, 403, 404) if is_viewer else (400,),
                ),
            ]
        )

    if SHORT_ID:
        download_expected = (200, 404) if not is_viewer else (200, 403, 404)

        endpoints.extend(
            [
                Endpoint(
                    name=f"Short detail #{SHORT_ID}",
                    method="GET",
                    path=f"/api/shorts/{SHORT_ID}/",
                    expected_statuses=(200, 403, 404),
                ),
                Endpoint(
                    name=f"Short audio download #{SHORT_ID}",
                    method="GET",
                    path=f"/api/shorts/{SHORT_ID}/download/audio/",
                    expected_statuses=download_expected,
                    stream=True,
                ),
                Endpoint(
                    name=f"Short video download #{SHORT_ID}",
                    method="GET",
                    path=f"/api/shorts/{SHORT_ID}/download/video/",
                    expected_statuses=download_expected,
                    stream=True,
                ),
                Endpoint(
                    name=f"Short invalid asset type #{SHORT_ID}",
                    method="GET",
                    path=f"/api/shorts/{SHORT_ID}/download/banana/",
                    expected_statuses=(400, 403, 404) if is_viewer else (400,),
                ),
            ]
        )

    return endpoints


def print_result(result: dict[str, Any], user_label: str | None = None) -> None:
    icon = "PASS" if result["passed"] else "FAIL"
    prefix = f"[{user_label}] " if user_label else ""

    print(
        f"[{icon}] {prefix}{result['method']} {result['url']} "
        f"-> {result['status_code']} "
        f"expected={result['expected_statuses']} "
        f"{result['elapsed_ms']}ms"
    )

    if result["content_type"]:
        print(f"      content-type: {result['content_type']}")

    if result["content_length"]:
        print(f"      content-length: {result['content_length']}")

    if not result["passed"]:
        print(f"      body: {result['body_preview']}")


def run_public_tests() -> list[dict[str, Any]]:
    print("\nPublic endpoints")
    print("-" * 80)

    results = []

    for endpoint in get_public_endpoints():
        result = request_endpoint(endpoint, token=None)
        results.append(result)
        print_result(result)

    return results


def run_user_tests(user: TestUser, token: str) -> list[dict[str, Any]]:
    print(f"\nAuthenticated endpoints for {user.label} ({user.username})")
    print("-" * 80)

    results = []

    for endpoint in get_authenticated_endpoints_for_user(user.label):
        result = request_endpoint(endpoint, token=token)
        results.append(result)
        print_result(result, user_label=user.label)

    return results


def main() -> int:
    print("Content Factory API Smoke Test")
    print(f"BASE_URL={BASE_URL}")
    print(f"AUTH_LOGIN_PATH={AUTH_LOGIN_PATH}")

    if CONTENT_ID:
        print(f"CONTENT_ID={CONTENT_ID}")

    if SHORT_ID:
        print(f"SHORT_ID={SHORT_ID}")

    print("=" * 80)

    all_results = []

    all_results.extend(run_public_tests())

    users = build_test_users()

    if not users:
        print(
            "\nNo login users configured. Set at least one of:\n"
            "  ADMIN_USERNAME / ADMIN_PASSWORD\n"
            "  EDITOR_USERNAME / EDITOR_PASSWORD\n"
            "  VIEWER_USERNAME / VIEWER_PASSWORD\n",
            file=sys.stderr,
        )
        return 1

    tokens: dict[str, str] = {}

    print("\nLogin")
    print("-" * 80)

    for user in users:
        try:
            token = login_user(user)
            tokens[user.label] = token
            print(
                f"[PASS] login user={user.label} username={user.username} "
                f"token_length={len(token)}"
            )
        except Exception as exc:
            print(
                f"[FAIL] login user={user.label} username={user.username}: {exc}",
                file=sys.stderr,
            )
            all_results.append(
                {
                    "name": f"login {user.label}",
                    "passed": False,
                    "method": "POST",
                    "url": f"{BASE_URL}{AUTH_LOGIN_PATH}",
                    "status_code": None,
                    "expected_statuses": (200,),
                    "elapsed_ms": 0,
                    "body_preview": str(exc),
                }
            )

    for user in users:
        token = tokens.get(user.label)

        if not token:
            continue

        all_results.extend(run_user_tests(user, token))

    print("\n" + "=" * 80)

    passed_count = sum(1 for result in all_results if result["passed"])
    failed_count = len(all_results) - passed_count

    print(f"Summary: passed={passed_count} failed={failed_count} total={len(all_results)}")

    if failed_count:
        print("\nFailed checks:")
        for result in all_results:
            if not result["passed"]:
                print(
                    f"- {result['name']}: "
                    f"{result.get('method')} {result.get('url')} "
                    f"status={result.get('status_code')} "
                    f"expected={result.get('expected_statuses')} "
                    f"body={result.get('body_preview', '')}"
                )

    return 0 if failed_count == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())