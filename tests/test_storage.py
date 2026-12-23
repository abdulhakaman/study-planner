from datetime import date

import pytest

from src.cli import load_tasks, save_tasks
from src.planner import Task


# Test 1: the "round trip". Save tasks, load them back, and check
# that nothing changed. The second task is marked done=True to make
# sure that field is saved too.
def test_saved_tasks_load_back_unchanged(tmp_path):
    path = tmp_path / "tasks.json"  # tmp_path is a temporary folder from pytest
    tasks = [
        Task("Lab report", "Physics", date(2026, 12, 1), 4),
        Task("Essay", "History", date(2026, 12, 10), 2, done=True),
    ]
    save_tasks(tasks, path)
    assert load_tasks(path) == tasks


# Test 2: a file that doesn't exist yet (first time the app runs)
# should give an empty list, not an error.
def test_missing_file_gives_empty_list(tmp_path):
    assert load_tasks(tmp_path / "does-not-exist.json") == []


# Test 3: an empty task list should also survive saving and loading.
def test_empty_list_round_trips(tmp_path):
    path = tmp_path / "tasks.json"
    save_tasks([], path)
    assert load_tasks(path) == []


# Test 4: damaged files. The same test runs once for each content
# value below (4 runs), so this function counts as 4 tests in the result.
@pytest.mark.parametrize(
    "content",
    [
        "this is not json",
        '[{"title": "A", "course": "B"}]',  # missing the due date
        '[{"title": "A", "course": "B", "due": "2026-13-45"}]',  # impossible date
        '{"title": "A"}',  # wrong shape: not a list
    ],
)
def test_damaged_file_exits_with_message(tmp_path, content):
    path = tmp_path / "tasks.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(SystemExit) as error:  # the app should exit cleanly...
        load_tasks(path)
    assert "damaged" in str(error.value)  # ...with a message that says why