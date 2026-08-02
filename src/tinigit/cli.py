import argparse
import sys
import os
import datetime
from tinigit.repository import Repository
from tinigit import objects
from tinigit import tree
from tinigit import commit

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

    # write-tree command
    subparsers.add_parser("write-tree", help="Snapshot the working directory as a tree and print its SHA.")

    # ls-tree command
    ls_tree_parser = subparsers.add_parser("ls-tree", help="List the entries of a tree object.")
    ls_tree_parser.add_argument("sha", help="SHA of the tree object to list.")

    # commit command
    commit_parser = subparsers.add_parser("commit", help="Write tree + commit, update the current branch.")
    commit_parser.add_argument("-m", "--message", required=True, help="Commit message.")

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

    elif args.command == "write-tree":
        try:
            repo = Repository.find(".")
            sha = tree.write_tree(repo, repo.worktree)
            print(sha)
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

    elif args.command == "ls-tree":
        try:
            repo = Repository.find(".")
            entries = tree.read_tree(repo, args.sha)
            for mode, name, entry_sha in entries:
                obj_type = "tree" if mode == tree.TREE_MODE else "blob"
                print(f"{mode} {obj_type} {entry_sha}\t{name}")
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

    elif args.command == "commit":
        try:
            repo = Repository.find(".")

            tree_sha = tree.write_tree(repo, repo.worktree)

            with open(repo.gitdir_path("HEAD")) as f:
                head_content = f.read().strip()

            if head_content.startswith("ref: "):
                ref_path = repo.gitdir_path(*head_content[len("ref: "):].split("/"))
            else:
                ref_path = None  # detached HEAD: HEAD itself holds a commit sha

            if ref_path is None:
                parent_sha = head_content
            elif os.path.exists(ref_path):
                with open(ref_path) as f:
                    parent_sha = f.read().strip()
            else:
                parent_sha = None  # first commit on this branch

            name = os.environ.get("GIT_AUTHOR_NAME", "tinigit")
            email = os.environ.get("GIT_AUTHOR_EMAIL", "tinigit@example.com")
            now = datetime.datetime.now().astimezone()
            author = f"{name} <{email}> {int(now.timestamp())} {now.strftime('%z')}"

            commit_sha = commit.write_commit(repo, tree_sha, parent_sha, author, args.message)

            target_path = ref_path if ref_path is not None else repo.gitdir_path("HEAD")
            with open(target_path, "w") as f:
                f.write(commit_sha + "\n")

            print(commit_sha)
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

if __name__ == "__main__":
    main()
