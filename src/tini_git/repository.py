"""Git repository management."""
# src/tini_git/repository.py

import os

class Repository:
    GITDIR_NAME = ".tinigit"

    def __init__(self, worktree: str):
        """
        worktree (str): The path to the working tree of the repository.
        """
        self.worktree = os.path.abspath(worktree)
        self.gitdir = os.path.join(self.worktree, self.GITDIR_NAME)

    def gitdir_path(self, *parts: str) -> str:
        """
        Return the path to a file or directory in the .tinigit/ directory.
        e.g. repo.gitdir_path("refs", "heads", "master") => .../<worktree>/.tinigit/refs/heads/master

        Args:
            *parts (str): The path components to join with the .tinigit/ directory.
        Returns:
            str: The full path to the specified file or directory in the .tinigit/ directory.
        """
        return os.path.join(self.gitdir, *parts)


    @classmethod
    def init(cls, path: str) -> "Repository":
        """
        Initialize a new repository at the given path.

        Args:
            path (str): The path to the working tree of the repository.
        Returns:
            Repository: The initialized repository object.
        """
        repo = cls(path)

        if os.path.exists(repo.gitdir):
            raise Exception(f"Repository already exists at {repo.gitdir}")

        os.makedirs(repo.gitdir_path("objects"))
        os.makedirs(repo.gitdir_path("refs", "heads"))

        with open(repo.gitdir_path("HEAD"), "w") as f:
            f.write("ref: refs/heads/master\n")

        return repo


    @classmethod
    def find(cls, path: str) -> "Repository":
        """
        Find the repository containing the given path.

        Args:
            path (str): The path to search for a repository.
        Returns:
            Repository: The found repository object.
        Raises:
            Exception: If no repository is found in the given path or its parent directories.
        """
        current_path = os.path.abspath(path)

        while True:
            candidate = os.path.join(current_path, cls.GITDIR_NAME)
            if os.path.isdir(candidate):
                return cls(current_path)

            parent = os.path.dirname(current_path)
            if parent == current_path:
                # Reached the filesystem root (/) if no repository is found
                raise Exception(f"No repository found in {path} or its parent directories.")

            current_path = parent