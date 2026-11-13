from io import BytesIO
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"
WORKBOOK_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _synthetic_result_workbook() -> bytes:
    buffer = BytesIO()
    results = pd.DataFrame(
        {
            "Harmonic Order": [2, 3, 4],
            "A.0": [0.2, 0.4, 0.6],
            "A.1": [0.1, 0.3, 0.5],
        }
    )
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        results.to_excel(writer, sheet_name="Location A", index=False)
    return buffer.getvalue()


def test_dashboard_starts_without_local_workbooks():
    app = AppTest.from_file(str(APP_PATH), default_timeout=45).run()

    assert not app.exception
    assert app.header[0].value == "MPE Harmonic Analysis Dashboard"


def test_uploaded_synthetic_result_workbook_renders_analysis():
    app = AppTest.from_file(str(APP_PATH), default_timeout=45).run()
    app.file_uploader[0].set_value(
        [("Total distortion_synthetic.xlsx", _synthetic_result_workbook(), WORKBOOK_MIME)]
    ).run()

    assert not app.exception
    assert app.header[0].value == "MPE Harmonic Analysis Dashboard"
    assert app.radio(key="result_location").value == "Location A"
    assert app.get("plotly_chart")