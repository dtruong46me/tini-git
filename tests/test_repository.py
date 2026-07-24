import os
import shutil
import pytest
from tinigit.repository import Repository

def test_init_repository(tmp_path):
    # tmp_path is a built-in pytest fixture providing a temporary directory for tests
    repo_dir = tmp_path / "my_repo"
    repo_dir.mkdir()
    
    # Test initialization
    repo = Repository.init(str(repo_dir))
    
    # Assert that .tinigit folder was created
    assert os.path.exists(repo.gitdir)
    assert repo.gitdir == os.path.join(str(repo_dir), ".tinigit")
    
    # Assert that necessary subdirectories and files exist
    assert os.path.exists(repo.gitdir_path("objects"))
    assert os.path.exists(repo.gitdir_path("refs", "heads"))
    assert os.path.exists(repo.gitdir_path("HEAD"))
    
    # Assert HEAD content
    with open(repo.gitdir_path("HEAD"), "r") as f:
        content = f.read()
        assert content == "ref: refs/heads/master\n"

def test_init_existing_repository(tmp_path):
    repo_dir = tmp_path / "my_repo"
    repo_dir.mkdir()
    
    Repository.init(str(repo_dir))
    
    # Trying to initialize again should raise an Exception
    with pytest.raises(Exception, match="Repository already exists"):
        Repository.init(str(repo_dir))

def test_find_repository(tmp_path):
    repo_dir = tmp_path / "my_repo"
    repo_dir.mkdir()
    
    repo = Repository.init(str(repo_dir))
    
    # Create a nested directory
    nested_dir = repo_dir / "src" / "nested"
    nested_dir.mkdir(parents=True)
    
    # Find should discover the repository from the nested directory
    found_repo = Repository.find(str(nested_dir))
    assert found_repo.worktree == str(repo_dir)
