"""Exercise navigation and scenario controls through Streamlit's app runner."""

from pathlib import Path

import numpy as np
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"


def test_navigation_and_forecast_controls() -> None:
    """Every view renders, including an empty selection and manual SES."""
    app = AppTest.from_file(str(APP), default_timeout=90).run()
    assert not app.exception
    assert app.metric[2].value == "9,994"
    app.multiselect(key="trend_categories").set_value([]).run()
    assert not app.exception
    assert app.info
    app.radio(key="page").set_value("Peramalan").run()
    assert not app.exception
    app.selectbox(key="forecast_mode").set_value("SES dengan alpha manual").run()
    app.slider(key="forecast_alpha").set_value(0.8).run()
    assert not app.exception
    assert any("SES (alpha=0.8)" in caption.value for caption in app.caption)
    app.radio(key="page").set_value("Korelasi & SAW").run()
    assert not app.exception
    assert app.success


def test_scenario_identity_and_intervention() -> None:
    """Unchanged scenarios reproduce baseline; controls change computed results."""
    app = AppTest.from_file(str(APP), default_timeout=90).run()
    app.radio(key="page").set_value("Simulasi what-if").run()
    assert not app.exception
    original = app.dataframe[0].value.copy()
    assert (original["Naik peringkat"] == 0).all()
    np.testing.assert_allclose(original["SAW_Score_Baseline"], original["SAW_Score_Skenario"])
    app.slider(key="reduction").set_value(25).run()
    assert not app.exception
    changed = app.dataframe[0].value.set_index("Sub-Category")
    assert changed.loc["Tables", "SAW_Score_Skenario"] > changed.loc["Tables", "SAW_Score_Baseline"]
    app.checkbox(key="margin_effect").check().run()
    assert not app.exception
    app.toggle(key="sim_ses").set_value(True).run()
    app.selectbox(key="policy").set_value("Bobot manual").run()
    app.slider(key="weight_Forecast_Sales").set_value(100).run()
    assert not app.exception
    scores = app.dataframe[0].value["SAW_Score_Skenario"]
    assert scores.between(0, 1).all()
    assert not np.allclose(scores, original["SAW_Score_Baseline"])
    app.selectbox(key="policy").set_value("Bobot rata").run()
    app.multiselect(key="targets").set_value([]).run()
    assert not app.exception
