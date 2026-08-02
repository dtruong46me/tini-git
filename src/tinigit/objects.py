"""Content-addressable object store: hashing, writing, and reading objects."""
# src/tinigit/objects.py

import hashlib
import os
import zlib
from typing import Literal, cast
from tinigit.repository import Repository

ObjectType = Literal["blob", "tree", "commit"]


def _encode(data: bytes, obj_type: ObjectType) -> bytes:
    """
    Prepend the Git-style header to `data`. This header+data byte string is
    what gets hashed (see `hash_object`) and, compressed, what gets stored
    on disk (see `write_object`) — never `data` alone.

    Args:
        data (bytes): The raw, uncompressed content of the object.
        obj_type (ObjectType): One of "blob", "tree", "commit".
    Returns:
        bytes: `f"{obj_type} {len(data)}\\0"` followed by `data`.
    """
    header = f"{obj_type} {len(data)}\0".encode()
    return header + data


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
    return hashlib.sha1(_encode(data, obj_type)).hexdigest()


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
    sha = hash_object(data, obj_type)
    path = repo.gitdir_path("objects", sha[:2], sha[2:])

    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(zlib.compress(_encode(data, obj_type)))

    return sha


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
    path = repo.gitdir_path("objects", sha[:2], sha[2:])

    if not os.path.exists(path):
        raise Exception(f"Object {sha} not found in {repo.gitdir}")

    with open(path, "rb") as f:
        raw = zlib.decompress(f.read())

    header, data = raw.split(b"\0", 1)
    obj_type, _size = header.decode().split(" ", 1)

    return cast(ObjectType, obj_type), data
