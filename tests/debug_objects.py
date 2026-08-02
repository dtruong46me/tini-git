"""Quick manual debug script for objects.py — not a pytest test, just run it directly:
    python tests/debug_objects.py
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from tinigit.repository import Repository
from tinigit import objects

with tempfile.TemporaryDirectory() as tmp:
    repo = Repository.init(tmp)

    data = b"hello tinigit\n"
    print("data:", data)

    sha = objects.hash_object(data, "blob")
    print("hash_object ->", sha)

    sha2 = objects.write_object(repo, data, "blob")
    print("write_object ->", sha2)
    print("same sha:", sha == sha2)

    on_disk_path = repo.gitdir_path("objects", sha[:2], sha[2:])
    print("on-disk path:", on_disk_path)
    with open(on_disk_path, "rb") as f:
        print("raw bytes on disk (compressed):", f.read())

    # writing the same content again should not error, and should return the same sha
    sha3 = objects.write_object(repo, data, "blob")
    print("write_object again ->", sha3)

    obj_type, content = objects.read_object(repo, sha)
    print("read_object ->", obj_type, content)
    print("roundtrip matches original data:", content == data)

    try:
        objects.read_object(repo, "0" * 40)
    except Exception as e:
        print("read_object on missing sha raised:", e)

    # a different obj_type for the same bytes must hash differently
    tree_sha = objects.hash_object(data, "tree")
    print("same bytes, obj_type=tree ->", tree_sha)
    print("differs from blob sha:", tree_sha != sha)
