import argparse
import requests


def checkComb(pass_input: str):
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



def main():
    # Parses the arguments
    offline = False
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    offline = args.offline

    pass_input = input("Enter the password, email or username to be checked: ")
    print(checkComb(pass_input))








if __name__ == "__main__":
    main()
