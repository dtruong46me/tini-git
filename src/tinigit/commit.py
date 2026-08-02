"""Commit objects: link a tree snapshot to author/message/parent metadata."""
# src/tinigit/commit.py

from tinigit.repository import Repository
from tinigit import objects


def write_commit(repo: Repository, tree_sha: str, parent_sha: str | None, author: str, message: str) -> str:
    """
    Assemble a commit object linking a tree snapshot to its parent (if any)
    and author metadata, and write it to the object store.

    Args:
        repo (Repository): The repository to write into.
        tree_sha (str): 40-hex-char SHA of the root tree this commit snapshots.
        parent_sha (str | None): 40-hex-char SHA of the parent commit, or
            None for the first commit in the repo (the `parent` line is
            omitted entirely).
        author (str): Pre-formatted `<name> <email> <unix-timestamp> <tz-offset>`
            string, reused verbatim for both the `author` and `committer`
            lines (this project tracks no separate committer identity).
        message (str): The commit message, may span multiple lines.
    Returns:
        str: The 40-character hex SHA-1 digest of the written commit object.
    """
    lines = [f"tree {tree_sha}"]
    if parent_sha is not None:
        lines.append(f"parent {parent_sha}")
    lines.append(f"author {author}")
    lines.append(f"committer {author}")
    lines.append("")

    header = "\n".join(lines)
    data = f"{header}\n{message.rstrip()}\n".encode()
    return objects.write_object(repo, data, "commit")


def read_commit(repo: Repository, sha: str) -> dict:
    """
    Read the commit object stored at `sha` and parse it back into its fields.

    Args:
        repo (Repository): The repository to read from.
        sha (str): 40-hex-char SHA of the commit object.
    Returns:
        dict: keys `tree` (str), `parents` (list[str], possibly empty),
        `author` (str), `committer` (str), `message` (str).
    """
    _obj_type, data = objects.read_object(repo, sha)
    header_text, message = data.decode().split("\n\n", 1)

    result: dict = {"parents": []}
    for line in header_text.split("\n"):
        key, _, value = line.partition(" ")
        if key == "parent":
            result["parents"].append(value)
        else:
            result[key] = value

    result["message"] = message
    return result
