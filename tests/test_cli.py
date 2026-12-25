"""End to end tests of main(): flags, prompting and printed output, without network use."""

import hashlib
import string
from types import SimpleNamespace

import pytest

import main
from conftest import COMB_URL, GENERATE_PROMPT, HIBP_RANGE_URL, SPECIAL_PROMPT

PROMPT = (
    "Enter the password, email or username to be checked, "
    "leave empty to generate new password: "
)
CHECKED_VALUE = "password123"


@pytest.fixture
def run_cli(monkeypatch, capsys, api, fake_response):
    """Runs main() with canned api data and a piped in value.

    Returns a callable that takes the value and the command line arguments and gives
    back the printed output together with the prompts that were shown.
    """
    digest = hashlib.sha1(CHECKED_VALUE.encode("utf-8"), usedforsecurity=False).hexdigest().upper()
    suffix = digest[5:]
    api.add(
        COMB_URL,
        fake_response(
            json_data={
                "lines": [
                    "password123",
                    "a@example.com:password123",
                    "b@example.com:password123!",
                ]
            }
        ),
    )
    api.add(HIBP_RANGE_URL, fake_response(text=f"{suffix}:7\nAABBCCDD:1"))

    prompts = []

    def run(value: str = CHECKED_VALUE, argv: tuple = ()):
        answers = [value] if isinstance(value, str) else list(value)

        def fake_input(prompt=""):
            prompts.append(prompt)
            if not answers:
                raise AssertionError("the cli asked for more input than the test provided")
            return answers.pop(0)

        monkeypatch.setattr("builtins.input", fake_input)
        monkeypatch.setattr("sys.argv", ["main.py", *argv])
        main.main()

        return SimpleNamespace(out=capsys.readouterr().out, prompts=prompts)

    return run


def test_default_run_prints_the_results_of_both_checks(run_cli):
    result = run_cli()

    assert "Check results" in result.out
    assert "COMB exact matches  : 1" in result.out
    assert "COMB close matches  : 2" in result.out
    assert "HIBP occurrences    : 7" in result.out


def test_default_run_calls_both_apis(api, run_cli):
    run_cli()

    assert COMB_URL in api.urls()
    assert any(url.startswith(HIBP_RANGE_URL) for url in api.urls())


def test_default_run_warns_about_the_plaintext_comb_query(run_cli):
    result = run_cli()

    assert "WARNING" in result.out
    assert "plaintext" in result.out
    assert result.out.index("WARNING") < result.out.index("COMB exact matches")


def test_default_run_prompts_for_the_value_to_check(run_cli):
    result = run_cli()

    assert result.prompts == [PROMPT]


def test_checked_value_is_sent_to_both_checks(api, run_cli):
    run_cli(value="checked-value")

    comb_call = next(call for call in api.calls if call["url"] == COMB_URL)
    assert comb_call["params"]["query"] == "checked-value"

    expected_prefix = hashlib.sha1(b"checked-value", usedforsecurity=False).hexdigest().upper()[:5]
    assert any(url.endswith(f"/{expected_prefix}") for url in api.urls())


def test_no_comb_flag_skips_the_comb_check_and_its_warning(api, run_cli):
    result = run_cli(argv=("--no-comb",))

    assert COMB_URL not in api.urls()
    assert "COMB exact matches" not in result.out
    assert "HIBP occurrences    : 7" in result.out
    assert "WARNING" not in result.out
    assert "COMB looks at the first 15 lines" not in result.out
    assert "HIBP counts breaches" in result.out


def test_offline_flag_makes_no_requests_and_prints_no_results(api, run_cli):
    result = run_cli(argv=("--offline",))

    assert api.calls == []
    assert "Check results" not in result.out
    assert "WARNING" not in result.out
    assert result.prompts == [PROMPT]


def generated_password(out: str) -> str:
    """Pulls the printed generated password out of the cli output."""
    marker = "Your generated password is: "
    return next(line[len(marker):] for line in out.splitlines() if line.startswith(marker))


def test_empty_input_runs_the_generator_with_both_rules(run_cli):
    result = run_cli(value=("", "12", "n"))

    assert result.prompts == [PROMPT, GENERATE_PROMPT, SPECIAL_PROMPT]
    assert len(generated_password(result.out)) == 12


def test_generated_password_without_special_characters(run_cli):
    result = run_cli(value=("", "16", "n"))

    password = generated_password(result.out)
    assert all(char in string.ascii_letters + string.digits for char in password)


def test_generated_password_with_special_characters(run_cli):
    result = run_cli(value=("", "16", "y"))

    password = generated_password(result.out)
    assert any(char in string.punctuation for char in password)


def test_generated_password_is_checked_by_both_apis(api, run_cli):
    result = run_cli(value=("", "10", "y"))

    assert COMB_URL in api.urls()
    assert any(url.startswith(HIBP_RANGE_URL) for url in api.urls())
    assert "HIBP occurrences    : 0" in result.out
