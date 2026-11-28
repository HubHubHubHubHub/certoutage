"""Install exactly one locally built wheel and its test dependencies."""
from pathlib import Path
import subprocess
import sys


def main():
    wheels = sorted(Path("wheelhouse").glob("certoutage-*.whl"))
    if len(wheels) != 1:
        raise SystemExit("Expected exactly one certoutage wheel in wheelhouse/")
    subprocess.run([sys.executable, "-m", "pip", "install", str(wheels[0].resolve()) + "[test]"], check=True)


if __name__ == "__main__":
    main()
