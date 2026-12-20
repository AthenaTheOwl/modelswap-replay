from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest


def test_paired_designs_keep_missing_results_out_and_show_intervals_only_for_tuned():
    app = AppTest.from_file(str(Path(__file__).parents[1] / "streamlit_app.py"), default_timeout=25).run()
    assert not app.exception
    app.radio[0].set_value("Compare the paper’s agents").run()
    assert app.metric[0].value == "4 of 7"
    assert "95% interval" not in app.dataframe[0].value
    teams = app.dataframe[0].value.Team.copy()
    app.radio[2].set_value("Tuned agent").run()
    assert app.metric[0].value == "0 of 7"
    assert teams.equals(app.dataframe[0].value.Team)
    assert "95% interval" in app.dataframe[0].value
    app.radio[1].set_value("Automated survey").run()
    assert app.metric[0].value == "3 of 8"
    assert "no reported team score" in app.info[0].value
    assert any("2 paired intervals" in line.value for line in app.markdown)
    app.radio[2].set_value("Starting agent").run()
    assert app.metric[0].value == "6 of 8"
    app.radio[0].set_value("Review a route").run()
    assert not app.exception
