from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_dashboard_imports() -> None:
    app_path = Path(__file__).parents[2] / "paisaback" / "dashboard" / "app.py"
    app = AppTest.from_file(str(app_path))
    app.run(timeout=20)
    assert not app.exception
