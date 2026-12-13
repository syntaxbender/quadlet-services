"""Notify the HTTPS webhook and wait for the same request's targets."""

import hashlib
import hmac
import http.client
import json
import os
import re
import sys
import time
from datetime import UTC, datetime
from urllib.parse import urlsplit

SUCCESS = {"applied", "unchanged"}
RETRY_HTTP = {429, 502, 503, 504}


class RolloutError(Exception):
    pass


def call(origin, method, path, headers):
    for attempt in range(3):
        connection = http.client.HTTPSConnection(origin.hostname, origin.port, timeout=8)
        try:
            connection.request(method, path, headers=headers)
            result = connection.getresponse()
            if result.status not in RETRY_HTTP:
                payload = result.read(256 * 1024 + 1)
                if len(payload) > 256 * 1024:
                    raise RolloutError(f"{path} returned an oversized response")
                try:
                    data = json.loads(payload)
                except ValueError:
                    data = {}
                return result.status, data if isinstance(data, dict) else {}
        except (OSError, http.client.HTTPException):
            pass
        finally:
            connection.close()
        if attempt < 2:
            time.sleep(2)
    raise RolloutError(f"{path} is unavailable after 3 attempts")


def poll(origin, token, request_id, timeout):
    deadline = time.monotonic() + timeout
    previous = None
    while time.monotonic() < deadline:
        try:
            status, data = call(origin, "GET", "/deploy/status", {"Authorization": f"Bearer {token}"})
        except RolloutError as error:
            raise RolloutError(f"Notification accepted, deployment status unavailable: {error}") from error
        if status != 200:
            raise RolloutError(f"Notification accepted, status endpoint returned HTTP {status}")
        if (data.get("request") or {}).get("request_id") != request_id:
            print("Notification accepted and superseded by another request.")
            return
        targets = data.get("targets") or {}
        if not targets:
            raise RolloutError("Notification accepted, but the server has no registered targets")
        states = {name: details.get("status") for name, details in targets.items()}
        if states != previous:
            for name, target_status in sorted(states.items()):
                details = targets[name]
                context = " ".join(str(details[key]) for key in ("phase", "error_code") if key in details)
                print(f"{name}: {target_status} {context}".rstrip(), flush=True)
            previous = states
        if set(states.values()) <= SUCCESS:
            return
        if "failed" in states.values() and all(
            state in SUCCESS or state == "failed" for state in states.values()
        ):
            raise RolloutError("Notification accepted, one or more deployment targets failed")
        time.sleep(3)
    if previous and "failed" in previous.values():
        raise RolloutError("Deployment target failed; timed out waiting for the remaining targets")
    raise RolloutError("Notification accepted, timed out waiting for deployment results")


def main():
    origin = urlsplit(os.environ.get("DEPLOY_URL", ""))
    if (origin.scheme != "https" or not origin.hostname or origin.path not in ("", "/")
            or origin.netloc.find("@") != -1 or origin.query or origin.fragment):
        raise RolloutError("DEPLOY_URL must be an HTTPS origin")
    signing_key = os.environ.get("DEPLOY_SIGNING_KEY", "")
    token = os.environ.get("DEPLOY_STATUS_TOKEN", "")
    if min(len(signing_key), len(token)) < 32:
        raise RolloutError("Set DEPLOY_SIGNING_KEY and DEPLOY_STATUS_TOKEN in GitHub Actions")
    sha = os.environ["GITHUB_SHA"].lower()
    if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", sha):
        raise RolloutError("Invalid commit SHA")
    timeout = int(os.environ.get("DEPLOY_TIMEOUT_SECONDS", "600"))
    if not 1 <= timeout <= 600:
        raise RolloutError("DEPLOY_TIMEOUT_SECONDS must be between 1 and 600")
    issued = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    message = f"{issued}\n{sha}".encode()
    request_id = hashlib.sha256(message).hexdigest()
    try:
        status, data = call(origin, "POST", "/deploy", {
            "X-Deploy-Sha": sha,
            "X-Deploy-Time-UTC": issued,
            "X-Deploy-Signature": hmac.digest(signing_key.encode(), message, "sha256").hex(),
        })
    except RolloutError as error:
        raise RolloutError(f"Notification was not confirmed: {error}") from error
    if status == 409 and data.get("error") == "superseded":
        print("A newer notification already exists on the server.")
        return
    if status != 202 or data.get("request_id") != request_id:
        raise RolloutError(f"Notification was not confirmed by the webhook (HTTP {status})")
    print(f"Notification accepted for {sha}", flush=True)
    poll(origin, token, request_id, timeout)
    print("Rollout status check completed.")


if __name__ == "__main__":
    try:
        main()
    except (RolloutError, ValueError, KeyError) as error:
        sys.exit(f"::error::{error}")
