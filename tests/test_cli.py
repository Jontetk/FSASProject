"""End to end tests of main(): flags, prompting and printed output, without network use."""

import hashlib
import string
from types import SimpleNamespace

import pytest
import requests

import main
from conftest import COMB_URL, GENERATE_PROMPT, HIBP_RANGE_URL, SPECIAL_PROMPT

PROMPT = (
    "Enter the password, email or username to be checked, "
    "leave empty to generate new password: "
)
SAVE_PROMPT = "If you want to save the results to file please enter file name: "
RESTART_PROMPT = "Your password did not pass all checks, restart (Y/n)? "
CHECKED_VALUE = "password123"
CLEAN_VALUE = "Abcdef1!"


@pytest.fixture
def run_cli(monkeypatch, capsys, api, fake_response):
    """Runs main() with canned api data and a piped in value.

    Returns a callable that takes the value and the command line arguments and gives
    back the printed output together with the prompts that were shown. The wordlist scan is
    replaced by a stub that returns the given matches, so the tests never read the repository's
    own wordlists folder, and the restart prompt is answered with "n" unless the test asks for
    other answers.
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
    scanned_values = []

    def run(
        value: str = CHECKED_VALUE,
        argv: tuple = (),
        save="",
        answers: tuple = ("n",),
        wordlist=None,
    ):
        queued = [value] if isinstance(value, str) else list(value)
        queued.extend([save, *answers])

        def fake_input(prompt=""):
            prompts.append(prompt)
            if not queued:
                raise AssertionError("the cli asked for more input than the test provided")
            return queued.pop(0)

        def fake_scan_wordlist(checked_value):
            scanned_values.append(checked_value)
            return wordlist

        monkeypatch.setattr("builtins.input", fake_input)
        monkeypatch.setattr("sys.argv", ["main.py", *argv])
        monkeypatch.setattr(main, "scanWordlist", fake_scan_wordlist)
        exit_code = 0
        try:
            main.main()
        except SystemExit as error:
            exit_code = error.code

        return SimpleNamespace(
            out=capsys.readouterr().out,
            prompts=prompts,
            exit_code=exit_code,
            scanned_values=scanned_values,
        )

    return run


def test_default_run_prints_the_results_of_both_checks(run_cli):
    result = run_cli()

    assert "API results" in result.out
    assert "COMB exact matches  : 1" in result.out
    assert "COMB close matches  : 2" in result.out
    assert "HIBP occurrences    : 7" in result.out
    assert "Wordlist results" in result.out
    assert "Password requirements" in result.out
    assert "WARNING (2 of 4 rules broken)" in result.out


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

    assert result.prompts == [PROMPT, SAVE_PROMPT, RESTART_PROMPT]


def test_help_flag_prints_information_and_exits_before_prompting(api, run_cli):
    result = run_cli(argv=("--help",))

    assert result.exit_code == 0
    assert "Check a password, email or username" in result.out
    assert "--offline" in result.out
    assert "--no-comb" in result.out
    assert "--version" in result.out
    assert result.prompts == []
    assert api.calls == []


def test_version_flag_prints_version_and_exits_before_prompting(api, run_cli):
    result = run_cli(argv=("--version",))

    assert result.exit_code == 0
    assert result.out.strip() == "FSASProject version 1"
    assert result.prompts == []
    assert api.calls == []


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
    assert "WARNING: the COMB check" not in result.out
    assert "COMB looks at the first 15 lines" not in result.out
    assert "HIBP counts breaches" in result.out


def test_comb_unavailability_is_reported_instead_of_counts(api, fake_response, run_cli):
    api.add(COMB_URL, fake_response(status_code=503))

    result = run_cli()

    assert "COMB was unavailable at this time, please try again later" in result.out
    assert "COMB exact matches" not in result.out
    assert "COMB close matches" not in result.out
    assert "HIBP occurrences    : 7" in result.out
    assert "Password requirements" in result.out


def test_hibp_unavailability_is_reported_instead_of_counts(api, fake_response, run_cli):
    api.add(HIBP_RANGE_URL, fake_response(status_code=429))

    result = run_cli()

    assert "HIBP was unavailable at this time, please try again later" in result.out
    assert "HIBP occurrences" not in result.out
    assert "COMB exact matches  : 1" in result.out
    assert "Password requirements" in result.out


def test_both_sources_unavailable_still_prints_password_results(api, fake_response, run_cli):
    api.add(COMB_URL, fake_response(status_code=503))
    api.add(HIBP_RANGE_URL, fake_response(status_code=429))

    result = run_cli()

    assert "COMB was unavailable at this time, please try again later" in result.out
    assert "HIBP was unavailable at this time, please try again later" in result.out
    assert "WARNING (2 of 4 rules broken)" in result.out


def test_unreachable_apis_are_reported_as_unavailable(api, monkeypatch, run_cli):
    def refuse(*args, **kwargs):
        raise requests.ConnectionError("could not connect")

    monkeypatch.setattr(main.requests, "get", refuse)

    result = run_cli()

    assert "COMB was unavailable at this time, please try again later" in result.out
    assert "HIBP was unavailable at this time, please try again later" in result.out
    assert "COMB exact matches" not in result.out
    assert "HIBP occurrences" not in result.out
    assert "Password requirements" in result.out


def test_saved_report_records_unavailable_sources(tmp_path, api, fake_response, run_cli):
    save_path = tmp_path / "unavailable-results.txt"
    api.add(HIBP_RANGE_URL, fake_response(status_code=429))

    run_cli(save=str(save_path))

    output = save_path.read_text()
    assert "HIBP was unavailable at this time, please try again later" in output
    assert "HIBP occurrences" not in output
    assert "COMB exact matches  : 1" in output


def test_offline_flag_makes_no_requests_but_prints_password_results(api, run_cli):
    result = run_cli(argv=("--offline",))

    assert api.calls == []
    assert "API results" not in result.out
    assert "Password requirements" in result.out
    assert "WARNING: the COMB check" not in result.out
    assert result.prompts == [PROMPT, SAVE_PROMPT, RESTART_PROMPT]


def generated_password(out: str) -> str:
    """Pulls the printed generated password out of the cli output."""
    marker = "Your generated password is: "
    return next(line[len(marker):] for line in out.splitlines() if line.startswith(marker))


def test_empty_input_runs_the_generator_with_both_rules(run_cli):
    result = run_cli(value=("", "12", "n"))

    assert result.prompts == [PROMPT, GENERATE_PROMPT, SPECIAL_PROMPT, SAVE_PROMPT, RESTART_PROMPT]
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


def test_save_results_writes_web_and_password_results(tmp_path, run_cli):
    save_path = tmp_path / "results.txt"

    run_cli(save=str(save_path))

    output = save_path.read_text()
    assert "Results from password checker!" in output
    assert "The checker was run with the --no-comb flag" not in output
    assert "API results" in output
    assert "HIBP occurrences    : 7" in output
    assert "Wordlist results" in output
    assert "Password requirements" in output
    assert "WARNING (2 of 4 rules broken)" in output
    assert "The checker generated a password" not in output
    assert "The checker was run with the --offline flag" not in output


def test_save_results_records_when_a_password_was_generated(tmp_path, run_cli):
    save_path = tmp_path / "generated-results.txt"

    run_cli(value=("", "12", "n"), save=str(save_path))

    output = save_path.read_text()
    assert "The checker generated a password" in output


def test_save_results_records_when_offline_flag_is_used(tmp_path, run_cli):
    save_path = tmp_path / "offline-results.txt"

    run_cli(argv=("--offline",), save=str(save_path))

    output = save_path.read_text()
    assert "The checker was run with the --offline flag" in output


def wordlist_hit(name: str, line: int, text: str) -> dict:
    """Builds one match in the shape returned by scanWordlist."""
    return {"file": name, "line": line, "text": text}


def test_wordlist_hits_are_printed_with_their_file_and_line(run_cli):
    result = run_cli(wordlist=[wordlist_hit("rockyou.txt", 42, CHECKED_VALUE)])

    assert "Wordlist results" in result.out
    assert "Wordlist matches    : 1" in result.out
    assert "Matching files      : 1" in result.out
    assert "rockyou.txt             : line    42: password123" in result.out


def test_wordlist_hits_are_printed_after_the_api_results_and_before_the_rules(run_cli):
    result = run_cli(wordlist=[wordlist_hit("rockyou.txt", 42, CHECKED_VALUE)])

    assert result.out.index("HIBP occurrences") < result.out.index("Wordlist results")
    assert result.out.index("Wordlist results") < result.out.index("Password requirements")


def test_missing_wordlist_directory_is_reported(run_cli):
    result = run_cli(wordlist=None)

    assert "Wordlist results" in result.out
    assert "No wordlists available to scan" in result.out
    assert "Wordlist matches" not in result.out


def test_scanned_wordlists_without_a_hit_are_reported(run_cli):
    result = run_cli(wordlist=[])

    assert "No line in the wordlists files is the same as the checked value" in result.out
    assert "Wordlist matches" not in result.out


def test_wordlist_scan_runs_when_offline(api, run_cli):
    result = run_cli(argv=("--offline",), wordlist=[wordlist_hit("john", 234, CHECKED_VALUE)])

    assert api.calls == []
    assert "john                    : line   234: password123" in result.out


def test_wordlist_scan_is_given_the_checked_value(run_cli):
    result = run_cli(value="checked-value")

    assert result.scanned_values == ["checked-value"]


def test_generated_password_is_scanned_in_the_wordlists(run_cli):
    result = run_cli(value=("", "12", "n"))

    assert result.scanned_values == [generated_password(result.out)]


def test_saved_report_records_wordlist_hits(tmp_path, run_cli):
    save_path = tmp_path / "wordlist-results.txt"

    run_cli(save=str(save_path), wordlist=[wordlist_hit("rockyou.txt", 42, CHECKED_VALUE)])

    output = save_path.read_text()
    assert "Wordlist results" in output
    assert "rockyou.txt             : line    42: password123" in output


def test_a_run_that_passes_every_check_does_not_ask_for_a_restart(run_cli):
    result = run_cli(value=CLEAN_VALUE, wordlist=[])

    assert "PASS (0 of 4 rules broken)" in result.out
    assert result.prompts == [PROMPT, SAVE_PROMPT]


def test_a_wordlist_hit_alone_asks_for_a_restart(run_cli):
    result = run_cli(
        value=CLEAN_VALUE,
        argv=("--offline",),
        wordlist=[wordlist_hit("john", 7, CLEAN_VALUE)],
    )

    assert "PASS (0 of 4 rules broken)" in result.out
    assert result.prompts == [PROMPT, SAVE_PROMPT, RESTART_PROMPT]


def test_restart_answer_runs_the_checks_again(run_cli):
    result = run_cli(value=CHECKED_VALUE, answers=("y", "second-value", "", "n"))

    assert result.prompts == [
        PROMPT,
        SAVE_PROMPT,
        RESTART_PROMPT,
        PROMPT,
        SAVE_PROMPT,
        RESTART_PROMPT,
    ]
    assert result.out.count("Password requirements") == 2
    assert result.scanned_values == [CHECKED_VALUE, "second-value"]


def test_restart_answer_n_ends_the_run(run_cli):
    result = run_cli()

    assert result.prompts == [PROMPT, SAVE_PROMPT, RESTART_PROMPT]
    assert result.out.count("Password requirements") == 1
    assert result.exit_code == 0
