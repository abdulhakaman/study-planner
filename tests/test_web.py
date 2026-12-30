import threading
import urllib.error
import urllib.request

from datetime import date
from http.server import HTTPServer
from urllib.parse import urlencode

import pytest

from src.cli import main as cli_main, load_tasks
from src.planner import Task
from src.web import Handler, render_page


TODAY = date(2026, 12, 1)


# ==========================================
# EXISTING WEB TESTS
# ==========================================

def test_empty_list_shows_message():
    assert "No tasks to show." in render_page([], TODAY)


def test_tasks_are_listed_by_priority_and_done_are_hidden():
    tasks = [
        Task("Far", "Math", date(2026, 12, 30)),
        Task("Finished", "Art", date(2026, 12, 2), done=True),
        Task("Near", "Physics", date(2026, 12, 2)),
    ]

    page = render_page(tasks, TODAY)

    assert page.index("Near") < page.index("Far")
    assert "Finished" not in page


def test_html_in_titles_is_escaped():
    tasks = [
        Task(
            "<script>alert(1)</script>",
            "Math",
            date(2026, 12, 5),
        )
    ]

    page = render_page(tasks, TODAY)

    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;" in page


def test_numbers_match_the_command_line_numbers():
    tasks = [
        Task("First", "A", date(2026, 12, 30)),
        Task("Second", "B", date(2026, 12, 2)),
    ]

    page = render_page(tasks, TODAY)

    assert "<td>2</td><td>Second</td>" in page


# ==========================================
# TEST SERVER FIXTURE
# ==========================================

@pytest.fixture
def server(tmp_path, monkeypatch):
    """Start a temporary HTTP server for testing."""

    monkeypatch.chdir(tmp_path)

    httpd = HTTPServer(
        ("127.0.0.1", 0),
        Handler,
    )

    thread = threading.Thread(
        target=httpd.serve_forever,
        daemon=True,
    )

    thread.start()

    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}"

    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def test_server_returns_the_page(server):
    cli_main([
        "add",
        "Lab report",
        "Physics",
        "2026-12-10",
    ])

    with urllib.request.urlopen(server + "/") as response:
        assert response.status == 200

        html = response.read().decode("utf-8")

        assert "Lab report" in html


def test_server_returns_404_for_unknown_page(server):
    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(server + "/nothing")

    assert error.value.code == 404


# ==========================================
# HELPER FUNCTION
# ==========================================

def submit_task(server, **overrides):
    """Submit a task through the web interface."""

    fields = {
        "title": "Study Python",
        "course": "Programming",
        "due": "2027-01-15",
        "difficulty": "3",
    }

    fields.update(overrides)

    data = urlencode(fields).encode("utf-8")

    request = urllib.request.Request(
        server + "/add",
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/x-www-form-urlencoded"
        },
    )

    return urllib.request.urlopen(request)


# ==========================================
# NEW ADD TASK TESTS
# ==========================================

def test_web_add_saves_task(server):
    """A valid task should be saved successfully."""

    with submit_task(server) as response:
        assert response.status == 200

    tasks = load_tasks()

    assert len(tasks) == 1
    assert tasks[0].title == "Study Python"
    assert tasks[0].course == "Programming"
    assert tasks[0].due == date(2027, 1, 15)
    assert tasks[0].difficulty == 3


def test_web_add_rejects_invalid_date(server):
    """Invalid dates should be rejected."""

    with pytest.raises(urllib.error.HTTPError) as error:
        submit_task(
            server,
            due="2027-13-45",
        )

    assert error.value.code == 400
    assert load_tasks() == []


def test_web_add_rejects_invalid_difficulty(server):
    """Difficulty must be between 1 and 5."""

    with pytest.raises(urllib.error.HTTPError) as error:
        submit_task(
            server,
            difficulty="9",
        )

    assert error.value.code == 400
    assert load_tasks() == []


def test_web_add_rejects_empty_title(server):
    """Empty task titles should be rejected."""

    with pytest.raises(urllib.error.HTTPError) as error:
        submit_task(
            server,
            title="   ",
        )

    assert error.value.code == 400
    assert load_tasks() == []


def test_web_add_redirects_to_task_list(server):
    """After adding a task, redirect to the task list."""

    with submit_task(server) as response:

        assert response.status == 200

        assert response.geturl() == server + "/"

        html = response.read().decode("utf-8")

        assert "Study Python" in html