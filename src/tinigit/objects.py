"""Content-addressable object store: hashing, writing, and reading objects."""
# src/tinigit/objects.py

from typing import Literal
from tinigit.repository import Repository

ObjectType = Literal["blob", "tree", "commit"]


def hash_object(data: bytes, obj_type: ObjectType) -> str:
    """
    Compute the SHA-1 object id for `data`, without touching disk.

    The id is computed over a Git-style header (`f"{obj_type} {len(data)}\\0"`)
    prepended to `data` — never over `data` alone. See SPEC.md #2.

    Args:
        data (bytes): The raw, uncompressed content of the object.
        obj_type (ObjectType): One of "blob", "tree", "commit".
    Returns:
        str: The 40-character hex SHA-1 digest.
    """
    raise NotImplementedError


def write_object(repo: Repository, data: bytes, obj_type: ObjectType) -> str:
    """
    Hash `data`, zlib-compress the header+data, and write it under
    `.tinigit/objects/<sha[:2]>/<sha[2:]>` if it isn't already stored.

    Args:
        repo (Repository): The repository to write into.
        data (bytes): The raw, uncompressed content of the object.
        obj_type (ObjectType): One of "blob", "tree", "commit".
    Returns:
        str: The 40-character hex SHA-1 digest of the written object.
    """
    raise NotImplementedError


def read_object(repo: Repository, sha: str) -> tuple[ObjectType, bytes]:
    """
    Read and zlib-decompress the object stored at `sha`, and split it back
    into its type and raw content by parsing the header.

    Args:
        repo (Repository): The repository to read from.
        sha (str): The 40-character hex SHA-1 digest of the object.
    Returns:
        tuple[ObjectType, bytes]: The object's type and its raw content
        (header stripped).
    Raises:
        Exception: If no object with this `sha` exists in `repo`.
    """
    raise NotImplementedError
