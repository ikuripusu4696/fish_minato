#!/usr/bin/env python3
"""Probe the public weekly-fish-challenge endpoint without using a user's browser credentials.

This script creates its own HTTP session. It never reads or prints personal tokens,
player IDs, cookies, or challenge progress.
"""
import json
import sys
import requests

BASE = "https://minato.sabap.online"
HEADERS = {
    "Accept": "application/json",
    "Origin": BASE,
    "Referer": BASE + "/fish/challenges",
    "User-Agent": "fish-minato-weekly-mission-check/1.0",
}

def collect_slugs(value, found):
    if isinstance(value, dict):
        slug = value.get("fishSlug")
        if isinstance(slug, str) and slug.strip():
            found.append(slug.strip())
        for child in value.values():
            collect_slugs(child, found)
    elif isinstance(value, list):
        for child in value:
            collect_slugs(child, found)

def main():
    client = requests.Session()
    try:
        session_response = client.get(
            BASE + "/api/phone/v1/session",
            headers=HEADERS,
            timeout=20,
        )
    except requests.RequestException as exc:
        print("SESSION_REQUEST_FAILED:", type(exc).__name__)
        return 1

    print("SESSION_HTTP_STATUS:", session_response.status_code)
    if session_response.status_code != 200:
        print("ANONYMOUS_SESSION_NOT_AVAILABLE")
        return 1

    try:
        session_data = session_response.json()
    except ValueError:
        print("SESSION_RESPONSE_NOT_JSON")
        return 1

    if session_data.get("state") != "Allowed":
        print("SESSION_STATE:", str(session_data.get("state", "unknown"))[:40])
        print("ANONYMOUS_SESSION_NOT_ALLOWED")
        return 1

    csrf = session_data.get("csrfToken")
    session_cookie = client.cookies.get("__Host-minato-phone")
    if not isinstance(csrf, str) or not csrf or not session_cookie:
        print("SESSION_MISSING_REQUIRED_FIELDS")
        return 1

    request_headers = dict(HEADERS)
    request_headers["Content-Type"] = "application/json"
    request_headers["x-csrf-token"] = csrf
    payload = {
        "session": session_cookie,
        "correlationId": 10,
        "kind": "PHONE",
        "request": {
            "type": "online.sabap.minato.protocol.PhoneRequest.FishChallenges",
            "requestId": 9,
        },
    }

    try:
        response = client.post(
            BASE + "/api/phone/v1/requests",
            headers=request_headers,
            json=payload,
            timeout=20,
        )
    except requests.RequestException as exc:
        print("CHALLENGE_REQUEST_FAILED:", type(exc).__name__)
        return 1

    print("CHALLENGE_HTTP_STATUS:", response.status_code)
    if response.status_code != 200:
        print("ANONYMOUS_CHALLENGE_ACCESS_NOT_CONFIRMED")
        return 1

    try:
        data = response.json()
    except ValueError:
        print("CHALLENGE_RESPONSE_NOT_JSON")
        return 1

    slugs = []
    collect_slugs(data, slugs)
    # Keep only unique slug identifiers; never print player-specific progress.
    slugs = list(dict.fromkeys(slugs))
    print("FISH_MISSION_COUNT:", len(slugs))
    if slugs:
        print("FISH_MISSION_SLUGS:")
        for slug in slugs:
            print("-", slug)
        print("ANONYMOUS_API_ACCESS_CONFIRMED")
        return 0

    print("NO_FISH_SLUGS_FOUND_IN_RESPONSE")
    print("TOP_LEVEL_KEYS:", ", ".join(sorted(data.keys())) if isinstance(data, dict) else type(data).__name__)
    return 2

if __name__ == "__main__":
    sys.exit(main())
