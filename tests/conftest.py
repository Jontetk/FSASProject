"""Shared test fixtures: canned api responses so the suite never uses the network."""

import pytest
import requests

import main

COMB_URL = "https://api.proxynova.com/comb"
HIBP_RANGE_URL = "https://api.pwnedpasswords.com/range"
GENERATE_PROMPT = "Please enter a password length between 8 and 64: "
SPECIAL_PROMPT = "Do you want special characters (Y/n)? "


class FakeResponse:
    """Stand-in for a requests.Response built from canned api data."""

    def __init__(self, json_data=None, text="", status_code=200):
        self._json_data = json_data
        self.text = text
        self.status_code = status_code

    def json(self):
        return self._json_data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"server answered {self.status_code}")


class FakeApi:
    """Answers requests.get from canned responses and records every call made."""

    def __init__(self):
        self.calls = []
        self._responses = {}

    def add(self, url, response):
        """Registers the response used for url and for every url below it."""
        self._responses[url] = response

    def get(self, url, params=None, timeout=None, **kwargs):
        self.calls.append({"url": url, "params": params, "timeout": timeout})
        for known_url, response in self._responses.items():
            if url.startswith(known_url):
                return response
        raise AssertionError(f"no canned response for {url!r}")

    def urls(self):
        return [call["url"] for call in self.calls]


@pytest.fixture(autouse=True)
def block_live_network(monkeypatch):
    """A test that forgets to canned its response fails instead of calling an api."""

    def refuse(url, *args, **kwargs):
        raise AssertionError(f"live api call blocked in tests: {url!r}")

    monkeypatch.setattr(main.requests, "get", refuse)


@pytest.fixture
def api(monkeypatch):
    """The FakeApi that replaces requests.get for the duration of a test."""
    fake_api = FakeApi()
    monkeypatch.setattr(main.requests, "get", fake_api.get)
    return fake_api


@pytest.fixture
def fake_response():
    """Factory for FakeResponse objects."""
    return FakeResponse
