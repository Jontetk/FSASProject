"""Command line checker that reports how exposed a password or username already is."""

import os
import sys
import argparse
import hashlib
import secrets
import string
from concurrent.futures import ThreadPoolExecutor



def checkComb(pass_input: str):
    """
    Checks the proxynova comb api

    Args:
        str: An input to check against the api

    Returns:
        tuple: The matches containing the exact same string and the ones that the string is a
            part of, or (-1, -1) when the api could not be reached or answered with an error.
    """
    try:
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
    except Exception:  # pylint: disable=broad-exception-caught
        return -1, -1

    return exact_matches, near_matches

def checkHIBP(pass_input: str):
    """
    Checks the HaveIBeenPwned passwords api

    Args:
        str: An input to check against the api

    Returns:
        int: The amount of matches, 0 when the value is absent from the returned range and -1
            when the api could not be reached or answered with an error.
    """

    sha1_hash = hashlib.sha1(pass_input.encode("utf-8"), usedforsecurity=False).hexdigest().upper()
    prefix = sha1_hash[:5]
    suffix = sha1_hash[5:]
    try:
        response = requests.get(
            f"https://api.pwnedpasswords.com/range/{prefix}",
            timeout=10,
        )

        response.raise_for_status()

        for line in response.text.splitlines():
            split_line = line.split(":")
            if split_line[0] == suffix:
                return int(split_line[1])
    except Exception:  # pylint: disable=broad-exception-caught
        return -1

    return 0


def scanWordlistFile(file_path: str, pass_input: str):
    """
    Scans one wordlist file for the input and stops at the first line that is the same as it.

    The file is read as bytes because released wordlists mix utf-8 with
    legacy single byte encodings, which makes a text read raise on the first illegal byte
    sequence. The input is compared with its utf-8 and latin-1 encodings so both kinds of file
    are matched, and only a matching line is decoded for printing.

    Args:
        file_path (str): Path of the wordlist file to read.
        pass_input (str): The value to look for in the file.

    Returns:
        list: At most one dict with the file name, the line number and the matching line. The scan
            stops at the first hit in the file, since one hit already says the value is leaked and
            the files can be very large. An unreadable file returns an empty list instead of
            stopping the scan.
    """

    search_values = [pass_input.encode("utf-8")]
    try:
        latin1_value = pass_input.encode("latin-1")
    except UnicodeEncodeError:
        latin1_value = None
    if latin1_value is not None and latin1_value not in search_values:
        search_values.append(latin1_value)

    matches = []
    try:
        with open(file_path, "rb") as wordlist_file:
            for line_number, raw_line in enumerate(wordlist_file, start=1):
                stripped_line = raw_line.strip()
                if line_number == 1:
                    # Wordlist files frequently start with a byte order mark
                    stripped_line = stripped_line.removeprefix(b"\xef\xbb\xbf")
                if stripped_line in search_values:
                    matches.append(
                        {
                            "file": os.path.basename(file_path),
                            "line": line_number,
                            "text": stripped_line.decode("utf-8", errors="replace"),
                        }
                    )
                    return matches

    except OSError:
        return []

    return matches

def scanWordlist(pass_input: str):
    """
    Scans every file in the wordlist directory in parallel for the input.

    Args:
        pass_input (str): The value to look for in the wordlist files.

    Returns:
        list: At most one dict per scanned file with the file name, the line number and the
            matching line, sorted by file name and line number, or None when the wordlist
            directory is missing or contains no files to scan.
    """

    if not os.path.isdir("wordlists"):
        return None

    try:
        files = [entry.path for entry in os.scandir("wordlists") if entry.is_file()]
    except OSError:
        return None

    if not files:
        return None

    matches = []
    with ThreadPoolExecutor(max_workers=min(8, len(files))) as executor:
        for file_matches in executor.map(scanWordlistFile, files, [pass_input] * len(files)):
            matches.extend(file_matches)

    matches.sort(key=lambda match: (match["file"], match["line"]))
    return matches


def checkPasswordRequirements(pass_input: str):
    """
    Checks a password against the requested local composition rules.

    The password must be at least eight characters long and contain at least
    one number, one capital letter and one special character.

    Args:
        pass_input (str): The password to check.

    Returns:
        dict: The result of each password rule and the overall category.
    """

    min_len = len(pass_input) >= 8
    number = any(char.isdigit() for char in pass_input)
    capital = any(char.isupper() for char in pass_input)
    special = any(char in string.punctuation for char in pass_input)
    broken_rules = sum(not passed for passed in [min_len,number,capital,special])

    if broken_rules == 0:
        category = "PASS"
    elif broken_rules <= 2:
        category = "WARNING"
    else:
        category = "CRITICAL"

    results = {
    "minimum_length": min_len,
    "number": number,
    "capital_letter": capital,
    "special_character": special,
    "broken_rules":broken_rules,
    "category": category
    }

    return results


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
        gen_pass = "".join(secrets.choice(alphabet) for _ in range(pass_length))
        if all(any(char in group for char in gen_pass) for group in required_groups):
            return gen_pass

def print_web_results(comb_matches, no_comb, hibp_matches):
    """
    Prints the results from the COMB and HIBP web checks.

    Args:
        comb_matches (dict): Exact and near COMB match counts. A count of -1 means the api was
            unavailable and an unavailability note is printed instead of the counts.
        no_comb (bool): Whether the COMB check was disabled.
        hibp_matches (int): The HIBP occurrence count, or -1 when that api was unavailable.
    """

    print("\nAPI results")
    print("-" * 30)

    if not no_comb:
        if comb_matches["exact"] == -1:
            print("COMB was unavailable at this time, please try again later")
        else:
            print(f"{'COMB exact matches':20}: {comb_matches['exact']}")
            print(f"{'COMB close matches':20}: {comb_matches['near']}")
    if hibp_matches == -1:
        print("HIBP was unavailable at this time, please try again later")
    else:
        print(f"{'HIBP occurrences':20}: {hibp_matches}")
    print()

    if not no_comb:
        print("COMB looks at the first 15 lines returned by the API:")
        print("  exact: the whole 'email:password' line equals the input")
        print("  close: the input appears somewhere in the line")
    print("HIBP counts breaches where the checked password was exposed.")


def print_wordlist_results(wordlist_matches):
    """
    Prints the wordlist hits and the file each one was found in.

    Args:
        wordlist_matches (list): Matches returned by scanWordlist, each holding the file name,
            the line number and the matching line. None means the wordlist directory was missing
            or held no files, which is printed as a note instead of the hits.
    """

    print("\nWordlist results")
    print("-" * 30)

    if wordlist_matches is None:
        print("No wordlists available to scan")
        print()
        return

    if not wordlist_matches:
        print("No line in the wordlists files is the same as the checked value")
        print()
        return

    matching_files = {match["file"] for match in wordlist_matches}
    print(f"{'Wordlist matches':20}: {len(wordlist_matches)}")
    print(f"{'Matching files':20}: {len(matching_files)}")
    print()
    for match in wordlist_matches:
        print(f"{match['file']:24}: line {match['line']:>5}: {match['text']}")
    print()


def print_password_results(password_requirements):
    """
    Prints the password requirements check results.

    Args:
        password_requirements (dict): Results returned by
            checkPasswordRequirements.
    """

    rule_labels = {
        "minimum_length": "Minimum 8 characters",
        "number": "At least one number",
        "capital_letter": "At least one capital letter",
        "special_character": "At least one special character",
    }
    warnings = {
        "minimum_length": "Use at least 8 characters.",
        "number": "Add at least one number.",
        "capital_letter": "Add at least one capital letter.",
        "special_character": "Add at least one special character.",
    }

    print("\nPassword requirements")
    print("-" * 30)
    print("Length")
    print(
        f"{rule_labels['minimum_length']:30}: "
        f"{'PASS' if password_requirements['minimum_length'] else 'FAIL'}"
    )
    print("Character types")
    for rule in ("number", "capital_letter", "special_character"):
        print(
            f"{rule_labels[rule]:30}: "
            f"{'PASS' if password_requirements[rule] else 'FAIL'}"
        )

    broken_rules = password_requirements["broken_rules"]
    category = password_requirements["category"]
    print(
        f"{'Overall category':30}: "
        f"{category} ({broken_rules} of 4 rules broken)"
    )
    print()
    if broken_rules:
        print("Warnings")
        for rule in ("minimum_length", "number", "capital_letter", "special_character"):
            if not password_requirements[rule]:
                print(f"- {warnings[rule]}")
    else:
        print("All password requirements are met.")


def parseArguments():
    """
    Parses the command line arguments of the script.

    Returns:
        tuple: The offline flag and the no_comb flag.
    """

    parser = argparse.ArgumentParser(
        description=(
            "Check a password, email or username against breach APIs and "
            "local password requirements."
        )
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="skip all network checks and print only password requirements",
    )
    parser.add_argument(
        "--no-comb",
        action="store_true",
        help="skip the COMB check and run only the HIBP check",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="FSASProject version 1",
    )
    args = parser.parse_args()

    return args.offline, args.no_comb


def checkFailed(comb_matches, hibp_matches, wordlist_matches, password_requirements):
    """
    Reports whether any of the checks found a problem with the checked value.

    Args:
        comb_matches (dict): Exact and near COMB match counts, None when the run was offline and
            an empty dict when --no-comb disabled the COMB check. A count of -1 means the api was
            unavailable and is not treated as a failure.
        hibp_matches (int): The HIBP occurrence count, None when the run was offline and -1 when
            that api was unavailable.
        wordlist_matches (list): Matches returned by scanWordlist, None when no wordlist files
            were scanned.
        password_requirements (dict): Results returned by checkPasswordRequirements.

    Returns:
        bool: True when at least one source matched the value or a password rule was broken.
    """

    comb_hit = bool(comb_matches) and (comb_matches["exact"] > 0 or comb_matches["near"] > 0)
    hibp_hit = hibp_matches is not None and hibp_matches > 0
    wordlist_hit = bool(wordlist_matches)
    rules_broken = password_requirements["broken_rules"] > 0

    return comb_hit or hibp_hit or wordlist_hit or rules_broken


def askForRestart():
    """
    Asks the user whether to check another value after a run that did not pass all checks.

    Returns:
        bool: True when the checker should run again.
    """

    restart = None
    while restart is None:
        restart_input = input("Your password did not pass all checks, restart (Y/n)? ").lower()
        if restart_input in ("", "y"):
            restart = True
        elif restart_input == "n":
            restart = False

    return restart


def saveReport(save_results: str, offline: bool, no_comb: bool, generate: bool, results: dict):
    """
    Prints the results of a run to a file instead of to the terminal.

    Args:
        save_results (str): Name of the file to write the report to.
        offline (bool): Whether the run skipped the api checks.
        no_comb (bool): Whether the run skipped the COMB check.
        generate (bool): Whether the checked value was generated by the script.
        results (dict): The comb_matches, hibp_matches, wordlist_matches and password_requirements
            values of the run.
    """

    orig_stdout = sys.stdout
    with open(save_results, "w", encoding="utf-8") as sys.stdout:
        print("Results from password checker!")
        if no_comb:
            print("The checker was run with the --no-comb flag")
        if offline:
            print("The checker was run with the --offline flag")
        if generate:
            print("The checker generated a password")
        if not offline:
            print_web_results(results["comb_matches"], no_comb, results["hibp_matches"])
        print_wordlist_results(results["wordlist_matches"])
        print_password_results(results["password_requirements"])
    sys.stdout = orig_stdout


def main():
    """
    Main function that handles the script,

    It takes user input and sends it to the check functions, and repeats the run when the checked
    value did not pass all checks.
    """

    offline, no_comb = parseArguments()

    if not offline and not no_comb:
        print(
            "WARNING: the COMB check sends your input to the API in plaintext \n"
            "         Never enter a password you currently use anywhere.\n"
            "         Use --offline or --no-comb to disable the COMB check."
        )
    run = True
    while run:
        pass_input = input(
            "Enter the password, email or username to be checked, "
            "leave empty to generate new password: "
        )
        generate = False
        if not pass_input:
            generate = True
            pass_input = generate_password()
            print(f"Your generated password is: {pass_input}")
        password_requirements = checkPasswordRequirements(pass_input)
        comb_matches = None
        hibp_matches = None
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

            print_web_results(comb_matches, no_comb, hibp_matches)

        wordlist_matches = scanWordlist(pass_input)
        print_wordlist_results(wordlist_matches)
        print_password_results(password_requirements)

        save_results = input("If you want to save the results to file please enter file name: ")
        if save_results:
            saveReport(
                save_results,
                offline,
                no_comb,
                generate,
                {
                    "comb_matches": comb_matches,
                    "hibp_matches": hibp_matches,
                    "wordlist_matches": wordlist_matches,
                    "password_requirements": password_requirements,
                },
            )

        if checkFailed(comb_matches, hibp_matches, wordlist_matches, password_requirements):
            run = askForRestart()
        else:
            run = False

if __name__ == "__main__":
    if sys.version_info < (3, 9):
        print("This script requires python 3.9 or newer")
        sys.exit(1)
    try:
        import requests
    except ModuleNotFoundError:
        print("requests is required install it through pip!")
        sys.exit(1)

    main()
else:
    # If the script is imported by something else, don't exit just warn
    if sys.version_info < (3, 9):
        print("This script requires python 3.9 or newer")
        print("Use at your own risk!")
    try:
        import requests
    except ModuleNotFoundError:
        print("requests is required install it through pip!")
        print("Use without it at your own risk!")
