"""Provider-specific credentials and a terminal-only onboarding flow."""

import getpass
import os
import sys
import warnings
from dataclasses import dataclass

import httpx
from pydantic import TypeAdapter

from .evidence import Name


@dataclass(frozen=True)
class Provider:
    base: str
    env: str
    prefix: str


PROVIDERS = {
    "openai": Provider("https://api.openai.com/v1", "OPENAI_API_KEY", "gpt-"),
    "claude": Provider("https://api.anthropic.com/v1", "ANTHROPIC_API_KEY", "claude-"),
    "gemini": Provider(
        "https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY", "gemini-"
    ),
}


def checked(key):
    if not key or not key.isascii() or not key.isprintable() or any(c.isspace() for c in key):
        raise ValueError("Missing or invalid key")
    return key


def get_secret(provider):
    key = os.getenv(PROVIDERS[provider].env)
    if key:
        return checked(key)
    if not sys.stdin.isatty():
        raise ValueError("Interactive terminal required")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        return checked(getpass.getpass(f"{provider} API key (hidden): "))


def discover(provider, key):
    spec = PROVIDERS[provider]
    url = spec.base + "/models"
    headers = {"Authorization": "Bearer " + checked(key)}
    if provider == "claude":
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
    elif provider == "gemini":
        url = "https://generativelanguage.googleapis.com/v1beta/models?pageSize=100"
        headers = {"x-goog-api-key": key}
    with httpx.Client(trust_env=False, follow_redirects=False, timeout=15) as client:
        response = client.get(url, headers=headers)
        response.raise_for_status()
        result = response.json()
    ids = []
    if provider == "gemini":
        ids = [
            m["name"].removeprefix("models/")
            for m in result["models"]
            if "generateContent" in m.get("supportedGenerationMethods", [])
        ]
    else:
        ids = [m["id"] for m in result["data"]]
    valid = set()
    for name in ids:
        if isinstance(name, str) and name.startswith(spec.prefix):
            try:
                valid.add(TypeAdapter(Name).validate_python(name))
            except ValueError:
                continue
    return sorted(valid)


def choose(provider, key):
    names = discover(provider, key)
    print("Provider catalog (first page). Choose a text model supporting Chat Completions.")
    print("Verify pricing in the provider console. Listing does not establish free usage.")
    for index, name in enumerate(names, 1):
        print(f"{index:>3}  {name}")
    value = input("Model number or exact model ID: ").strip()
    if value.isdecimal():
        if not 1 <= int(value) <= len(names):
            raise ValueError("Invalid selection")
        value = names[int(value) - 1]
    if not value.startswith(PROVIDERS[provider].prefix):
        raise ValueError("Wrong model family")
    return TypeAdapter(Name).validate_python(value)
