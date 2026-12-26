import threading
import urllib.error
import urllib.request
from datetime import date
from http.server import HTTPServer

import pytest

from src.cli import main as cli_main
from src.planner import Task
from src.web import Handler, render_page

TODAY = date(2026, 12, 1)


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
    tasks = [Task("<script>alert(1)</script>", "Math", date(2026, 12, 5))]
    page = render_page(tasks, TODAY)
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;" in page


def test_numbers_match_the_command_line_numbers():
    tasks = [Task("First", "A", date(2026, 12, 30)), Task("Second", "B", date(2026, 12, 2))]
    page = render_page(tasks, TODAY)
    assert "<td>2</td><td>Second</td>" in page


@pytest.fixture
def server(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def test_server_returns_the_page(server):
    cli_main(["add", "Lab report", "Physics", "2026-12-10"])
    with urllib.request.urlopen(server + "/") as response:
        assert response.status == 200
        assert "Lab report" in response.read().decode()


def test_server_returns_404_for_unknown_page(server):
    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(server + "/nothing")
    assert error.value.code == 404