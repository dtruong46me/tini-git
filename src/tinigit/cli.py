import argparse
import sys
import os
from tinigit.repository import Repository
from tinigit import objects

def main():
    parser = argparse.ArgumentParser(description="tini-git: A tiny git implementation")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # init command
    init_parser = subparsers.add_parser("init", help="Initialize a new, empty repository.")
    init_parser.add_argument("path", nargs="?", default=".", help="Where to create the repository.")

    # hash-object command
    hash_object_parser = subparsers.add_parser("hash-object", help="Store a file's content as a blob and print its SHA.")
    hash_object_parser.add_argument("file", help="Path to the file to store.")

    # cat-file command
    cat_file_parser = subparsers.add_parser("cat-file", help="Print the decoded content of an object.")
    cat_file_parser.add_argument("-p", dest="sha", required=True, metavar="sha", help="SHA of the object to print.")

    args = parser.parse_args()

    if args.command == "init":
        repo_path = os.path.abspath(args.path)
        try:
            repo = Repository.init(repo_path)
            print(f"Initialized empty tini-git repository in {repo.gitdir}")
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

    elif args.command == "hash-object":
        try:
            repo = Repository.find(".")
            with open(args.file, "rb") as f:
                data = f.read()
            sha = objects.write_object(repo, data, "blob")
            print(sha)
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

    elif args.command == "cat-file":
        try:
            repo = Repository.find(".")
            _, content = objects.read_object(repo, args.sha)
            sys.stdout.buffer.write(content)
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

if __name__ == "__main__":
    main()
