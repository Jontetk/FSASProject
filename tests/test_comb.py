"""Tests for the COMB check, driven by canned api responses."""

import pytest
import requests

import main
from conftest import COMB_URL


@pytest.mark.parametrize(
    ("lines", "expected"),
    [
        # one line is the input itself, two others merely contain it
        (
            [
                "alice@example.com:password123",
                "password123",
                "bob@example.com:password123!",
                "unrelated@example.com:secret",
            ],
            (1, 2),
        ),
        # no line matches at all
        (["abc", "def"], (0, 0)),
        # the api returned no lines
        ([], (0, 0)),
        # an exact line is not also counted as a close one
        (["password123"], (1, 0)),
        # a line containing the input twice still counts once
        (["a:password123:password123"], (0, 1)),
        # matching is case sensitive
        (["PASSWORD123"], (0, 0)),
    ],
)
def test_check_comb_counts_exact_and_close_matches(api, fake_response, lines, expected):
    api.add(COMB_URL, fake_response(json_data={"lines": lines}))

    assert main.checkComb("password123") == expected


def test_check_comb_sends_the_expected_request(api, fake_response):
    api.add(COMB_URL, fake_response(json_data={"lines": []}))

    main.checkComb("someone@example.com")

    (call,) = api.calls
    assert call["url"] == COMB_URL
    assert call["params"] == {"query": "someone@example.com", "start": 0, "limit": 15}
    assert call["timeout"] == 10


def test_check_comb_returns_negative_counts_when_the_api_errors(api, fake_response):
    api.add(COMB_URL, fake_response(status_code=503))

    assert main.checkComb("password123") == (-1, -1)


def test_check_comb_returns_negative_counts_when_the_request_times_out(api, monkeypatch):
    def time_out(*args, **kwargs):
        raise requests.Timeout("the request timed out")

    monkeypatch.setattr(main.requests, "get", time_out)

    assert main.checkComb("password123") == (-1, -1)


def test_check_comb_returns_negative_counts_when_the_connection_fails(api, monkeypatch):
    def refuse(*args, **kwargs):
        raise requests.ConnectionError("could not connect")

    monkeypatch.setattr(main.requests, "get", refuse)

    assert main.checkComb("password123") == (-1, -1)


def test_check_comb_returns_negative_counts_on_a_malformed_payload(api, fake_response):
    api.add(COMB_URL, fake_response(json_data={"error": "unknown query"}))

    assert main.checkComb("password123") == (-1, -1)
