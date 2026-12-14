import pytest

from src.cli import load_tasks, main


@pytest.fixture(autouse=True)
def in_temp_folder(tmp_path, monkeypatch):
    """Run every test in an empty folder so tasks.json is never shared."""
    monkeypatch.chdir(tmp_path)


@pytest.mark.parametrize("bad_date", ["2026-13-45", "tomorrow", "2026-1-5", "2026-02-30"])
def test_add_rejects_bad_dates(bad_date, capsys):
    with pytest.raises(SystemExit) as error:
        main(["add", "Lab report", "Physics", bad_date])
    assert "Invalid date" in str(error.value)
    assert load_tasks() == []


@pytest.mark.parametrize("bad_difficulty", ["0", "6", "-1", "hard"])
def test_add_rejects_bad_difficulty(bad_difficulty, capsys):
    with pytest.raises(SystemExit):
        main(["add", "Lab report", "Physics", "2026-12-01", "--difficulty", bad_difficulty])
    assert "Difficulty must be a number from 1 to 5" in capsys.readouterr().err
    assert load_tasks() == []


@pytest.mark.parametrize("title, course", [("", "Physics"), ("   ", "Physics"),
                                           ("Lab report", ""), ("Lab report", "  ")])
def test_add_rejects_empty_title_or_course(title, course):
    with pytest.raises(SystemExit) as error:
        main(["add", title, course, "2026-12-01"])
    assert "cannot be empty" in str(error.value)
    assert load_tasks() == []


def test_add_trims_extra_spaces():
    main(["add", "  Lab report ", " Physics  ", "2026-12-01"])
    task = load_tasks()[0]
    assert (task.title, task.course) == ("Lab report", "Physics")


def test_edit_rejects_bad_values_and_keeps_the_task():
    main(["add", "Lab report", "Physics", "2026-12-01"])
    with pytest.raises(SystemExit):
        main(["edit", "1", "--due", "not-a-date"])
    with pytest.raises(SystemExit):
        main(["edit", "1", "--difficulty", "9"])
    with pytest.raises(SystemExit):
        main(["edit", "1", "--title", "  "])
    task = load_tasks()[0]
    assert (task.title, str(task.due), task.difficulty) == ("Lab report", "2026-12-01", 3)


def test_valid_input_still_works():
    main(["add", "Essay", "History", "2026-12-10", "--difficulty", "5"])
    task = load_tasks()[0]
    assert (task.title, task.difficulty) == ("Essay", 5)