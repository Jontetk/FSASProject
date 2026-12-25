"""Tests for generate_password(): the length rule, the special character rule and the drawing."""

import string
from types import SimpleNamespace

import pytest

import main
from conftest import GENERATE_PROMPT, SPECIAL_PROMPT

LETTERS_AND_DIGITS = string.ascii_letters + string.digits


@pytest.fixture
def answer_prompts(monkeypatch):
    """Feeds canned answers to input() and records the prompts that were shown."""

    def feed(*answers):
        queue = list(answers)
        prompts = []

        def fake_input(prompt=""):
            prompts.append(prompt)
            if not queue:
                raise AssertionError("the generator asked for more input than the test provided")
            return queue.pop(0)

        monkeypatch.setattr("builtins.input", fake_input)
        return SimpleNamespace(prompts=prompts)

    return feed


def test_length_rule_sets_the_password_length(answer_prompts):
    answer_prompts("12", "n")

    assert len(main.generate_password()) == 12


@pytest.mark.parametrize("length", ["8", "64"])
def test_both_ends_of_the_length_range_are_accepted(answer_prompts, length):
    answer_prompts(length, "n")

    assert len(main.generate_password()) == int(length)


@pytest.mark.parametrize("bad_length", ["", "abc", "7", "65", "-4"])
def test_invalid_lengths_are_asked_again(answer_prompts, bad_length):
    prompts = answer_prompts(bad_length, "10", "n")
    password = main.generate_password()

    assert len(password) == 10
    assert prompts.prompts == [GENERATE_PROMPT, GENERATE_PROMPT, SPECIAL_PROMPT]


def test_declined_special_characters_keep_them_out_of_the_password(answer_prompts):
    answer_prompts("20", "n")

    password = main.generate_password()
    assert all(char in LETTERS_AND_DIGITS for char in password)
    assert not any(char in string.punctuation for char in password)


@pytest.mark.parametrize("answer", ["y", "Y", ""])
def test_requested_special_characters_appear_in_the_password(answer_prompts, answer):
    answer_prompts("20", answer)

    password = main.generate_password()
    assert any(char in string.punctuation for char in password)


def test_password_uses_every_allowed_character_class(answer_prompts):
    answer_prompts("8", "y")

    password = main.generate_password()
    assert any(char in string.ascii_lowercase for char in password)
    assert any(char in string.ascii_uppercase for char in password)
    assert any(char in string.digits for char in password)
    assert any(char in string.punctuation for char in password)


def test_special_answers_are_asked_again_until_valid(answer_prompts):
    prompts = answer_prompts("10", "maybe", "no", "n")
    password = main.generate_password()

    assert len(password) == 10
    assert prompts.prompts == [GENERATE_PROMPT, SPECIAL_PROMPT, SPECIAL_PROMPT, SPECIAL_PROMPT]


def test_draws_come_from_the_secrets_module(monkeypatch, answer_prompts):
    drawn = []
    real_choice = main.secrets.choice

    def recording_choice(alphabet):
        char = real_choice(alphabet)
        drawn.append((alphabet, char))
        return char

    monkeypatch.setattr(main.secrets, "choice", recording_choice)
    answer_prompts("10", "n")
    password = main.generate_password()

    assert len(drawn) >= 10
    assert {alphabet for alphabet, _ in drawn} == {LETTERS_AND_DIGITS}
    assert all(char in alphabet for alphabet, char in drawn)
    assert len(password) == 10


def test_two_generated_passwords_differ(answer_prompts):
    answer_prompts("20", "y")
    first = main.generate_password()
    answer_prompts("20", "y")
    second = main.generate_password()

    assert first != second
