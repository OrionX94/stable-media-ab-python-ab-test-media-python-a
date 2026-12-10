"""Stable media experiment assignment and creator delivery."""

from __future__ import annotations

import argparse
import json
import os
import time
from dataclasses import asdict, dataclass
from typing import Any, Protocol

import requests


class InfraiError(RuntimeError):
    """A decoded Infrai business response with a useful status code."""

    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class ExperimentClient(Protocol):
    def flag_value(self, key: str, user_id: str) -> str: ...

    def user(self, user_id: str) -> dict[str, Any]: ...


class InfraiClient:
    """Small REST client shared by the two capability calls."""

    # The two concrete calls are flags.get_value and auth.user.get.

    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc") -> None:
        self.api_key = api_key
        self.base_url = base_url

    def _call(self, method: str, path: str, *, params: dict[str, str] | None = None) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        for attempt in range(4):
            response = requests.request(method, f"{self.base_url}{path}", params=params, headers=headers, timeout=30)
            envelope = response.json()
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, response.status_code)
            if response.status_code == 429:
                delay = float(response.headers.get("Retry-After", 2**attempt))
                time.sleep(delay)
                continue
            return envelope.get("data") or {}
        raise RuntimeError("request retry budget exhausted")

    def flag_value(self, key: str, user_id: str) -> str:
        data = self._call("GET", f"/v1/flags/get_value/{key}", params={"user_id": user_id})
        return str(data.get("value", data.get("default_value", "A"))).upper()

    def user(self, user_id: str) -> dict[str, Any]:
        return self._call("GET", f"/v1/auth/user/get/{user_id}")


@dataclass(frozen=True)
class MediaAsset:
    asset_id: str
    source_url: str


@dataclass(frozen=True)
class ProcessingJob:
    asset_id: str
    profile: str
    variant: str


@dataclass(frozen=True)
class CreatorDelivery:
    asset_id: str
    user_id: str
    variant: str
    job: ProcessingJob


def build_delivery(client: ExperimentClient, flag_key: str, user_id: str, asset: MediaAsset) -> CreatorDelivery:
    """Assign once for this user and carry the decision through processing."""
    variant = client.flag_value(flag_key, user_id)
    profiles = {"A": ("standard", "control"), "B": ("high-bitrate", "treatment")}
    profile, label = profiles.get(variant, profiles["A"])
    creator = client.user(user_id)
    stable_user_id = str(creator.get("id", user_id))
    job = ProcessingJob(asset.asset_id, profile, label)
    return CreatorDelivery(asset.asset_id, stable_user_id, label, job)


def main() -> None:
    parser = argparse.ArgumentParser(description="Plan a stable media experiment delivery")
    parser.add_argument("--flag-key", required=True)
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--asset-id", required=True)
    parser.add_argument("--source-url", required=True)
    args = parser.parse_args()
    api_key = os.environ["INFRAI_API_KEY"]
    result = build_delivery(InfraiClient(api_key), args.flag_key, args.user_id, MediaAsset(args.asset_id, args.source_url))
    print(json.dumps(asdict(result), indent=2))


if __name__ == "__main__":
    main()
