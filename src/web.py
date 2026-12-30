"""Web interface for the Student Task and Study Planner.

Run with:
    python -m src.web

Then open:
    http://127.0.0.1:8000
"""

import argparse
from datetime import date
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import List, Optional
from urllib.parse import parse_qs

from src.cli import (
    load_tasks,
    save_tasks,
    parse_date,
    clean_text,
    difficulty_type,
)
from src.planner import Task, priority_score, sort_tasks


MAX_REQUEST_SIZE = 10_000


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">

<title>Study Planner</title>

<style>
  body {{
    font-family: Arial, sans-serif;
    max-width: 800px;
    margin: 2rem auto;
    padding: 0 1rem;
    color: #222;
  }}

  h1 {{
    color: #103d2c;
  }}

  table {{
    width: 100%;
    border-collapse: collapse;
  }}

  th, td {{
    padding: .6rem;
    border-bottom: 1px solid #ddd;
    text-align: left;
  }}

  th {{
    background: #103d2c;
    color: #fff;
  }}

  .high {{
    color: #b00020;
    font-weight: bold;
  }}

  .note {{
    color: #666;
  }}

  input, select {{
    padding: 8px;
    width: 100%;
    max-width: 400px;
    box-sizing: border-box;
    margin-top: 5px;
  }}

  button {{
    background: #103d2c;
    color: white;
    padding: 10px 20px;
    border: none;
    border-radius: 5px;
    cursor: pointer;
  }}

  button:hover {{
    background: #176747;
  }}

  form {{
    margin-bottom: 25px;
  }}

  .table-container {{
    overflow-x: auto;
  }}
</style>

</head>

<body>

<h1>Study Planner</h1>

<h2>Add New Task</h2>

<form method="POST" action="/add">

    <label for="title">Task Title:</label><br>
    <input
        type="text"
        id="title"
        name="title"
        required
    >

    <br><br>

    <label for="course">Course:</label><br>
    <input
        type="text"
        id="course"
        name="course"
        required
    >

    <br><br>

    <label for="due">Due Date:</label><br>
    <input
        type="date"
        id="due"
        name="due"
        required
    >

    <br><br>

    <label for="difficulty">Difficulty:</label><br>

    <select id="difficulty" name="difficulty">
        <option value="1">1 - Easy</option>
        <option value="2">2</option>
        <option value="3" selected>3 - Medium</option>
        <option value="4">4</option>
        <option value="5">5 - Hard</option>
    </select>

    <br><br>

    <button type="submit">Add Task</button>

</form>

<hr>

<h2>Your Tasks</h2>

<p class="note">
Unfinished tasks, highest priority first.
Today is {today}.
</p>

<div class="table-container">
{body}
</div>

</body>
</html>
"""


def render_page(
    tasks: List[Task],
    today: Optional[date] = None
) -> str:
    """Return the HTML page listing unfinished tasks by priority."""

    today = today or date.today()

    pending = sort_tasks(tasks, today)

    if not pending:
        body = "<p>No tasks to show.</p>"

    else:
        rows = []

        # Preserve the original task numbers used by the CLI.
        task_numbers = {
            id(task): number
            for number, task in enumerate(tasks, 1)
        }

        for task in pending:

            number = task_numbers[id(task)]
            score = priority_score(task, today)

            css = ' class="high"' if score >= 12 else ""

            rows.append(
                f"<tr>"
                f"<td>{number}</td>"
                f"<td>{escape(task.title)}</td>"
                f"<td>{escape(task.course)}</td>"
                f"<td>{task.due}</td>"
                f"<td>{task.difficulty}</td>"
                f"<td{css}>{score}</td>"
                f"</tr>"
            )

        body = (
            "<table>"
            "<thead>"
            "<tr>"
            "<th>#</th>"
            "<th>Task</th>"
            "<th>Course</th>"
            "<th>Due</th>"
            "<th>Difficulty</th>"
            "<th>Priority</th>"
            "</tr>"
            "</thead>"
            "<tbody>"
            + "".join(rows)
            + "</tbody>"
            "</table>"
        )

    return PAGE.format(today=today, body=body)


class Handler(BaseHTTPRequestHandler):

    def do_GET(self) -> None:
        """Display the Study Planner page."""

        if self.path not in ("/", "/index.html"):
            self.send_error(404, "Page not found")
            return

        try:
            tasks = load_tasks()
            html = render_page(tasks)

        except SystemExit as error:
            self.send_error(500, str(error))
            return

        data = html.encode("utf-8")

        self.send_response(200)

        self.send_header(
            "Content-Type",
            "text/html; charset=utf-8"
        )

        self.send_header(
            "Content-Length",
            str(len(data))
        )

        self.end_headers()

        self.wfile.write(data)

    def do_POST(self) -> None:
        """Receive and save a new task."""

        if self.path != "/add":
            self.send_error(404, "Page not found")
            return

        # Accept standard HTML form submissions.
        content_type = self.headers.get(
            "Content-Type", ""
        ).split(";")[0].strip().lower()

        if content_type != "application/x-www-form-urlencoded":
            self.send_error(
                415,
                "Unsupported form format"
            )
            return

        # Limit request size.
        try:
            length = int(
                self.headers.get("Content-Length", "0")
            )

        except ValueError:
            self.send_error(
                400,
                "Invalid request size"
            )
            return

        if length <= 0 or length > MAX_REQUEST_SIZE:
            self.send_error(
                413,
                "Invalid request size"
            )
            return

        try:
            raw_data = self.rfile.read(length)

            data = raw_data.decode("utf-8")

            fields = parse_qs(
                data,
                keep_blank_values=True,
                strict_parsing=True
            )

            def get_field(name: str) -> str:
                values = fields[name]

                if len(values) != 1:
                    raise ValueError(
                        f"Invalid field: {name}"
                    )

                return values[0]

            # Validate submitted information.
            title = clean_text(
                get_field("title"),
                "title"
            )

            course = clean_text(
                get_field("course"),
                "course"
            )

            due = parse_date(
                get_field("due")
            )

            difficulty = difficulty_type(
                get_field("difficulty")
            )

        except (
            UnicodeDecodeError,
            KeyError,
            ValueError,
            SystemExit,
            argparse.ArgumentTypeError
        ):
            self.send_error(
                400,
                "Invalid task information"
            )
            return

        # Load existing tasks.
        try:
            tasks = load_tasks()

        except SystemExit as error:
            self.send_error(500, str(error))
            return

        # Create the new task.
        new_task = Task(
            title=title,
            course=course,
            due=due,
            difficulty=difficulty
        )

        tasks.append(new_task)

        # Save to tasks.json.
        try:
            save_tasks(tasks)

        except OSError:
            self.send_error(
                500,
                "Could not save task"
            )
            return

        # Redirect to the updated task list.
        self.send_response(303)

        self.send_header(
            "Location",
            "/"
        )

        self.send_header(
            "Content-Length",
            "0"
        )

        self.end_headers()


def main(port: int = 8000) -> None:
    """Start the local Study Planner web server."""

    server = HTTPServer(
        ("127.0.0.1", port),
        Handler
    )

    print(
        f"Open http://127.0.0.1:{port} "
        "(press Ctrl+C to stop)"
    )

    try:
        server.serve_forever()

    except KeyboardInterrupt:
        print("\nStopped.")

    finally:
        server.server_close()


if __name__ == "__main__":
    main()