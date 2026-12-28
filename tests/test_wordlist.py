"""Tests of the wordlist scan, using wordlist files written into a temporary directory."""

import pytest

import main


@pytest.fixture
def wordlists(tmp_path, monkeypatch):
    """Runs the test from a temporary directory holding an empty wordlists folder."""

    monkeypatch.chdir(tmp_path)
    directory = tmp_path / "wordlists"
    directory.mkdir()
    return directory


def write_wordlist(directory, name: str, content):
    """Writes one wordlist file, bytes content is written exactly as given."""

    path = directory / name
    path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
    return path


def test_scan_wordlist_file_reports_the_file_and_line_number_of_a_match(wordlists):
    write_wordlist(wordlists, "list.txt", "first\nchecked-value\nlast\n")

    matches = main.scanWordlistFile(str(wordlists / "list.txt"), "checked-value")

    assert matches == [{"file": "list.txt", "line": 2, "text": "checked-value"}]


def test_scan_wordlist_file_stops_at_the_first_hit_in_a_file(wordlists):
    write_wordlist(wordlists, "list.txt", "checked-value\nother\nchecked-value\n")

    matches = main.scanWordlistFile(str(wordlists / "list.txt"), "checked-value")

    assert len(matches) == 1
    assert matches[0]["line"] == 1


def test_scan_wordlist_file_only_matches_whole_lines(wordlists):
    write_wordlist(wordlists, "list.txt", "checked-value!\nxchecked-value\n")

    assert not main.scanWordlistFile(str(wordlists / "list.txt"), "checked-value")


def test_scan_wordlist_file_ignores_surrounding_whitespace_and_carriage_returns(wordlists):
    write_wordlist(wordlists, "list.txt", b"  checked-value  \r\n")

    matches = main.scanWordlistFile(str(wordlists / "list.txt"), "checked-value")

    assert matches[0]["line"] == 1
    assert matches[0]["text"] == "checked-value"


def test_scan_wordlist_file_matches_a_byte_order_mark_prefixed_first_line(wordlists):
    write_wordlist(wordlists, "list.txt", b"\xef\xbb\xbfchecked-value\n")

    matches = main.scanWordlistFile(str(wordlists / "list.txt"), "checked-value")

    assert matches[0]["line"] == 1
    assert matches[0]["text"] == "checked-value"


def test_scan_wordlist_file_matches_a_latin1_encoded_entry(wordlists):
    write_wordlist(wordlists, "list.txt", b"caf\xe9\n")

    matches = main.scanWordlistFile(str(wordlists / "list.txt"), "café")

    assert len(matches) == 1
    assert matches[0]["line"] == 1
    assert matches[0]["text"] == "caf\ufffd"


def test_scan_wordlist_file_matches_a_utf8_encoded_entry(wordlists):
    write_wordlist(wordlists, "list.txt", b"caf\xc3\xa9\n")

    matches = main.scanWordlistFile(str(wordlists / "list.txt"), "café")

    assert matches[0]["text"] == "café"


def test_scan_wordlist_file_matches_a_value_latin1_cannot_encode(wordlists):
    write_wordlist(wordlists, "list.txt", b"\xe2\x82\xacuro\n")

    matches = main.scanWordlistFile(str(wordlists / "list.txt"), "€uro")

    assert matches[0]["text"] == "€uro"


def test_scan_wordlist_file_keeps_scanning_past_an_illegal_byte_sequence(wordlists):
    write_wordlist(wordlists, "rockyou.txt", b"caf\xe9\nchecked-value\n")

    matches = main.scanWordlistFile(str(wordlists / "rockyou.txt"), "checked-value")

    assert matches == [{"file": "rockyou.txt", "line": 2, "text": "checked-value"}]


def test_scan_wordlist_file_returns_no_matches_for_an_unreadable_file(tmp_path):
    assert not main.scanWordlistFile(str(tmp_path / "missing.txt"), "checked-value")


def test_scan_wordlist_returns_none_when_the_directory_is_missing(wordlists):
    wordlists.rmdir()

    assert main.scanWordlist("checked-value") is None


def test_scan_wordlist_returns_none_when_the_directory_has_no_files(wordlists):
    assert main.scanWordlist("checked-value") is None


def test_scan_wordlist_ignores_subdirectories(wordlists):
    inner = wordlists / "old"
    inner.mkdir()
    write_wordlist(inner, "list.txt", "checked-value\n")

    assert main.scanWordlist("checked-value") is None


def test_scan_wordlist_reports_one_hit_from_every_file(wordlists):
    write_wordlist(wordlists, "john.txt", "test\nchecked-value\n")
    write_wordlist(wordlists, "rockyou.txt", "checked-value\nother\n")

    matches = main.scanWordlist("checked-value")

    found = [(match["file"], match["line"]) for match in matches]
    assert found == [("john.txt", 2), ("rockyou.txt", 1)]


def test_scan_wordlist_returns_an_empty_list_when_no_file_holds_the_value(wordlists):
    write_wordlist(wordlists, "john.txt", "test\nadmin\n")

    assert main.scanWordlist("checked-value") == []


def test_scan_wordlist_only_reads_the_directory_named_wordlists(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    other_name = tmp_path / "wordlist"
    other_name.mkdir()
    write_wordlist(other_name, "list.txt", "checked-value\n")

    assert main.scanWordlist("checked-value") is None
