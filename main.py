import argparse


def main():
    # Parses the arguments
    offline = False
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    offline = args.offline

    pass_input = input("Enter the password, email or username to be checked")







if __name__ == "__main__":
    main()
