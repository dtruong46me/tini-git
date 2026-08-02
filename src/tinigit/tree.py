"""Directory snapshots: recursively encode/decode a directory as a tree object."""
# src/tinigit/tree.py

import os
from tinigit.repository import Repository
from tinigit import objects

FILE_MODE = "100644"
TREE_MODE = "40000"

TreeEntry = tuple[str, str, str]  # (mode, name, sha)


def _sort_key(entry: TreeEntry) -> str:
    """
    Sort key that matches real Git's tree entry ordering: directory names are
    compared as if they had a trailing "/", so that e.g. a file "foo.txt"
    always sorts after a subdirectory "foo/" rather than before it.

    Args:
        entry (TreeEntry): A single `(mode, name, sha)` tree entry.
    Returns:
        str: `name` for files, `name + "/"` for subdirectories.
    """
    mode, name, _sha = entry
    return name + "/" if mode == TREE_MODE else name


def write_tree(repo: Repository, path: str) -> str:
    """
    Recursively snapshot the directory at `path` as a tree object: every file
    becomes a blob entry, every subdirectory becomes a nested tree entry
    (`.tinigit/` itself is skipped).

    Args:
        repo (Repository): The repository to write blobs/trees into.
        path (str): Absolute path of the directory to snapshot.
    Returns:
        str: The 40-character hex SHA-1 digest of the written tree object.
    """
    entries: list[TreeEntry] = []

    for name in os.listdir(path):
        if name == Repository.GITDIR_NAME:
            continue

        full_path = os.path.join(path, name)

        if os.path.isdir(full_path):
            sha = write_tree(repo, full_path)
            entries.append((TREE_MODE, name, sha))
        else:
            with open(full_path, "rb") as f:
                data = f.read()
            sha = objects.write_object(repo, data, "blob")
            entries.append((FILE_MODE, name, sha))

    entries.sort(key=_sort_key)

    data = b"".join(
        f"{mode} {name}\0".encode() + bytes.fromhex(sha)
        for mode, name, sha in entries
    )

    return objects.write_object(repo, data, "tree")


def read_tree(repo: Repository, sha: str) -> list[TreeEntry]:
    """
    Read the tree object stored at `sha` and parse it back into its entries.

    Args:
        repo (Repository): The repository to read from.
        sha (str): The 40-character hex SHA-1 digest of the tree object.
    Returns:
        list[TreeEntry]: `[(mode, name, sha), ...]` in the order stored on
        disk (name-sorted, per `write_tree`).
    """
    _obj_type, data = objects.read_object(repo, sha)

    entries: list[TreeEntry] = []
    i = 0
    while i < len(data):
        space = data.index(b" ", i)
        mode = data[i:space].decode()

        null = data.index(b"\0", space + 1)
        name = data[space + 1:null].decode()

        entry_sha = data[null + 1:null + 21].hex()

        entries.append((mode, name, entry_sha))
        i = null + 21

    return entries
