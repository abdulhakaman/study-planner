"""Simple web page that lists unfinished tasks by priority.

Run with:
    python -m src.web
then open http://127.0.0.1:8000 in a browser.
"""

from datetime import date
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import List, Optional

from src.cli import load_tasks
from src.planner import Task, priority_score, sort_tasks

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Study Planner</title>
<style>
  body {{ font-family: Arial, sans-serif; max-width: 800px; margin: 2rem auto; padding: 0 1rem; color: #222; }}
  h1 {{ color: #103d2c; }}
  table {{ width: 100%; border-collapse: collapse; }}
  th, td {{ padding: .6rem; border-bottom: 1px solid #ddd; text-align: left; }}
  th {{ background: #103d2c; color: #fff; }}
  .high {{ color: #b00020; font-weight: bold; }}
  .note {{ color: #666; }}
</style>
</head>
<body>
<h1>Study Planner</h1>
<p class="note">Unfinished tasks, highest priority first. Today is {today}.</p>
{body}
</body>
</html>
"""


def render_page(tasks: List[Task], today: Optional[date] = None) -> str:
    """Return the HTML page listing unfinished tasks by priority."""
    today = today or date.today()
    if not any(not t.done for t in tasks):
        body = "<p>No tasks to show.</p>"
    else:
        rows = []
        for t in sort_tasks(tasks, today):
            number = next(i for i, x in enumerate(tasks, 1) if x is t)
            score = priority_score(t, today)
            css = ' class="high"' if score >= 12 else ""
            rows.append(
                f"<tr><td>{number}</td><td>{escape(t.title)}</td>"
                f"<td>{escape(t.course)}</td><td>{t.due}</td>"
                f"<td>{t.difficulty}</td><td{css}>{score}</td></tr>"
            )
        body = (
            "<table><thead><tr><th>#</th><th>Task</th><th>Course</th>"
            "<th>Due</th><th>Difficulty</th><th>Priority</th></tr></thead>"
            "<tbody>" + "".join(rows) + "</tbody></table>"
        )
    return PAGE.format(today=today, body=body)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path not in ("/", "/index.html"):
            self.send_error(404, "Page not found")
            return
        try:
            html = render_page(load_tasks())
        except SystemExit as error:  # damaged tasks.json
            self.send_error(500, str(error))
            return
        data = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main(port: int = 8000) -> None:
    server = HTTPServer(("127.0.0.1", port), Handler)
    print(f"Open http://127.0.0.1:{port}  (press Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()