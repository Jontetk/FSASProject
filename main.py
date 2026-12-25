"""Command line checker that reports how exposed a password or username already is."""

import argparse
import hashlib
import secrets
import string
from concurrent.futures import ThreadPoolExecutor
import requests


def checkComb(pass_input: str):
    """
    Checks the proxynova comb api

    Args:
        str: An input to check against the api
    
    Returns:
        int: The matches containing the exact same string and the ones that the string is a part of
    """

    response = requests.get(
        "https://api.proxynova.com/comb",
        params={"query": pass_input, "start": 0, "limit": 15},
        timeout=10,
    )
    response.raise_for_status()

    lines = response.json()["lines"]
    exact_matches = sum(line == pass_input for line in lines)
    near_matches = sum(
        line != pass_input and pass_input in line
        for line in lines
    )

    return exact_matches, near_matches

def checkHIBP(pass_input: str):
    """
    Checks the HaveIBeenPwned passwords api

    Args:
        str: An input to check against the api
    
    Returns:
        int: The amount of matches
    """

    sha1_hash = hashlib.sha1(pass_input.encode("utf-8"), usedforsecurity=False).hexdigest().upper()
    prefix = sha1_hash[:5]
    suffix = sha1_hash[5:]
    response = requests.get(
        f"https://api.pwnedpasswords.com/range/{prefix}",
        timeout=10,
    )
    response.raise_for_status()

    for line in response.text.splitlines():
        split_line = line.split(":")
        if split_line[0] == suffix:
            return int(split_line[1])

    return 0


def generate_password():
    """
    Generates a password with the secrets module (cryptographically secure randomness)

    The password follows the two rules asked of the user: its length and whether it
    may contain special characters. It is always built from lower case letters,
    upper case letters and digits, and contains at least one of every character
    class it was allowed to use.

    Returns:
        str: The generated password
    """

    print("\n------Generating password------")

    # Rule 1: the length of the password
    pass_length = None
    while pass_length is None:
        length_answer = input("Please enter a password length between 8 and 64: ")
        try:
            length = int(length_answer)
        except ValueError:
            continue

        if 8 <= length <= 64:
            pass_length = length

    # Rule 2: whether special characters are allowed
    special_characters = None
    while special_characters is None:
        special_answer = input("Do you want special characters (Y/n)? ").lower()
        if special_answer in ("", "y"):
            special_characters = True
        elif special_answer == "n":
            special_characters = False

    alphabet = string.ascii_letters + string.digits
    required_groups = [string.ascii_lowercase, string.ascii_uppercase, string.digits]
    if special_characters:
        alphabet += string.punctuation
        required_groups.append(string.punctuation)

    # Draw the whole password from secrets.choice and redraw it until every allowed
    # character class is represented in it
    while True:
        password = "".join(secrets.choice(alphabet) for _ in range(pass_length))
        if all(any(char in group for char in password) for group in required_groups):
            return password


def main():
    """
    Main function that handles the script,

    It takes user input and sends it to the api functions
    
    """

    # Parses the arguments
    offline = False
    no_comb = False
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--no-comb", action="store_true",)
    args = parser.parse_args()
    offline = args.offline
    no_comb = args.no_comb

    if not offline and not no_comb:
        print(
            "WARNING: the COMB check sends your input to the API in plaintext \n"
            "         Never enter a password you currently use anywhere.\n"
            "         Use --offline or --no-comb to disable the COMB check."
        )
    pass_input = input(
        "Enter the password, email or username to be checked, "
        "leave empty to generate new password: "
    )
    if pass_input == "":
        pass_input = generate_password()
        print(f"Your generated password is: {pass_input}")

    if not offline:
        with ThreadPoolExecutor(max_workers=2) as executor:
            comb_future = None
            if not no_comb:
                comb_future = executor.submit(checkComb, pass_input)

            hibp_future = executor.submit(checkHIBP, pass_input)
            comb_matches = {}
            if comb_future is not None:
                comb_matches["exact"], comb_matches["near"] = comb_future.result()
            hibp_matches = hibp_future.result()


        print("\nCheck results")
        print("-" * 30)
        if not offline:
            if not no_comb:
                print(f"{'COMB exact matches':20}: {comb_matches['exact']}")
                print(f"{'COMB close matches':20}: {comb_matches['near']}")
            print(f"{'HIBP occurrences':20}: {hibp_matches}")
        print()
        if not offline:
            if not no_comb:
                print("COMB looks at the first 15 lines returned by the API:")
                print("  exact: the whole 'email:password' line equals the input")
                print("  close: the input appears somewhere in the line")
            print("HIBP counts breaches where the checked password was exposed.")










if __name__ == "__main__":
    main()
