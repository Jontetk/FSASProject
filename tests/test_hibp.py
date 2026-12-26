"""Tests for the HaveIBeenPwned check, driven by canned range responses."""

import hashlib

import requests

import main
from conftest import HIBP_RANGE_URL


def hibp_parts(value: str):
    """Splits a value into the sha-1 prefix and suffix the HIBP api works with."""
    digest = hashlib.sha1(value.encode("utf-8"), usedforsecurity=False).hexdigest().upper()
    return digest[:5], digest[5:]


def test_check_hibp_returns_the_count_of_the_matching_suffix(api, fake_response):
    _, suffix = hibp_parts("password123")
    api.add(HIBP_RANGE_URL, fake_response(text=f"AABBCCDD:12\n{suffix}:1234\nZZZZZZZZ:9"))

    assert main.checkHIBP("password123") == 1234


def test_check_hibp_returns_zero_when_the_suffix_is_absent(api, fake_response):
    api.add(HIBP_RANGE_URL, fake_response(text="AABBCCDD:1\nEEFF0011:2"))

    assert main.checkHIBP("never-pwned-value") == 0


def test_check_hibp_returns_zero_for_an_empty_range(api, fake_response):
    api.add(HIBP_RANGE_URL, fake_response(text=""))

    assert main.checkHIBP("password123") == 0


def test_check_hibp_skips_blank_lines_and_a_trailing_newline(api, fake_response):
    _, suffix = hibp_parts("password123")
    api.add(HIBP_RANGE_URL, fake_response(text=f"AABBCCDD:1\n\n{suffix}:2\n"))

    assert main.checkHIBP("password123") == 2


def test_check_hibp_uses_the_first_count_when_a_suffix_is_repeated(api, fake_response):
    _, suffix = hibp_parts("password123")
    api.add(HIBP_RANGE_URL, fake_response(text=f"{suffix}:1\n{suffix}:2"))

    assert main.checkHIBP("password123") == 1


def test_check_hibp_sends_only_the_five_character_prefix(api, fake_response):
    prefix, suffix = hibp_parts("password123")
    api.add(HIBP_RANGE_URL, fake_response(text=f"{suffix}:42\nAABBCCDD:1"))

    assert main.checkHIBP("password123") == 42

    (call,) = api.calls
    assert call["url"] == f"{HIBP_RANGE_URL}/{prefix}"
    assert len(call["url"].rsplit("/", 1)[1]) == 5
    assert "password123" not in call["url"]
    assert call["timeout"] == 10


def test_check_hibp_returns_minus_one_when_the_api_errors(api, fake_response):
    api.add(HIBP_RANGE_URL, fake_response(status_code=429))

    assert main.checkHIBP("password123") == -1


def test_check_hibp_returns_minus_one_when_the_request_times_out(api, monkeypatch):
    def time_out(*args, **kwargs):
        raise requests.Timeout("the request timed out")

    monkeypatch.setattr(main.requests, "get", time_out)

    assert main.checkHIBP("password123") == -1


def test_check_hibp_returns_minus_one_when_the_connection_fails(api, monkeypatch):
    def refuse(*args, **kwargs):
        raise requests.ConnectionError("could not connect")

    monkeypatch.setattr(main.requests, "get", refuse)

    assert main.checkHIBP("password123") == -1


def test_check_hibp_returns_minus_one_on_a_malformed_count(api, fake_response):
    _, suffix = hibp_parts("password123")
    api.add(HIBP_RANGE_URL, fake_response(text=f"{suffix}:not-a-number"))

    assert main.checkHIBP("password123") == -1
