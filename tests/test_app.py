from pathlib import Path

from streamlit.testing.v1 import AppTest


APP = Path(__file__).parents[1] / "streamlit_app.py"


def test_app_renders_command_centre() -> None:
    app = AppTest.from_file(APP, default_timeout=15).run()

    assert not app.exception
    assert app.title[0].value == "AgriTantra Content OS"
    assert len(app.metric) == 4
    assert len(app.echarts_chart) == 2


def test_app_switches_to_operating_plan() -> None:
    app = AppTest.from_file(APP, default_timeout=15).run()
    app.segmented_control(key="workspace_view").set_value("Operating plan").run()

    assert not app.exception
    assert app.header[0].value == "One-year operating plan"
    assert len(app.table) == 2
    assert "Adobe Express" in app.table[1].value.to_string()

