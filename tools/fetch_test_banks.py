"""Populate the test cache explicitly, using a local deposit when supplied."""
import os

from certoutage import fetch_banks


def main():
    directory = os.environ.get("CERTOUTAGE_BANKS_DIRECTORY") or None
    rows = fetch_banks(8, 64, directory=directory)
    print(f"Verified {len(rows)} banks for N=8 and N=64")


if __name__ == "__main__":
    main()
