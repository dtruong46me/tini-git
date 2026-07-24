import argparse
import sys
import os
from tinigit.repository import Repository

def main():
    parser = argparse.ArgumentParser(description="tini-git: A tiny git implementation")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # init command
    init_parser = subparsers.add_parser("init", help="Initialize a new, empty repository.")
    init_parser.add_argument("path", nargs="?", default=".", help="Where to create the repository.")

    args = parser.parse_args()

    if args.command == "init":
        repo_path = os.path.abspath(args.path)
        try:
            repo = Repository.init(repo_path)
            print(f"Initialized empty tini-git repository in {repo.gitdir}")
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

if __name__ == "__main__":
    main()
