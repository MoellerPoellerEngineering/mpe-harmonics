from io import BytesIO
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from custom_selection_ui import (
    ACTIVE_RULE_KEY,
    LIBRARY_KEY,
    custom_case_selection_key,
    custom_case_widget_key,
)


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"
WORKBOOK_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _synthetic_workbooks() -> list[tuple[str, bytes, str]]:
    mapping_buffer = BytesIO()
    cases = pd.DataFrame(
        {
            "Case number": ["A.0", "B.0"],
            "Group": ["Intact", "Intact"],
            "Description": ["Group Red reference", "Group Blue reference"],
        }
    )
    conditions = pd.DataFrame(columns=["Token", "Description"])
    with pd.ExcelWriter(mapping_buffer, engine="openpyxl") as writer:
        cases.to_excel(writer, sheet_name="Cases", index=False)
        conditions.to_excel(writer, sheet_name="Conditions", index=False)

    result_buffer = BytesIO()
    results = pd.DataFrame(
        {
            "Harmonic Order": [2, 3, 4],
            "A.0": [0.2, 0.4, 0.6],
            "B.0": [0.1, 0.3, 0.5],
        }
    )
    with pd.ExcelWriter(result_buffer, engine="openpyxl") as writer:
        results.to_excel(writer, sheet_name="Location A", index=False)

    return [
        ("Cases_description_synthetic.xlsx", mapping_buffer.getvalue(), WORKBOOK_MIME),
        ("Total distortion_synthetic.xlsx", result_buffer.getvalue(), WORKBOOK_MIME),
    ]


def test_saved_selection_filters_uploaded_synthetic_cases_and_charts():
    app = AppTest.from_file(str(APP_PATH), default_timeout=45).run()
    app.file_uploader[0].set_value(_synthetic_workbooks()).run()
    assert not app.exception

    app.checkbox(key="show_group_tabs").uncheck().run()
    app.button(key="custom_new_selection").click().run()
    app.text_input(key="custom_editor_name").set_value("Red cases").run()
    app.multiselect(key="custom_editor_all").set_value(["Group Red"]).run()
    app.button(key="custom_save_selection").click().run()

    dataset = app.session_state["result_dataset"].name
    location = app.session_state["result_location"]
    case_key = custom_case_widget_key(dataset, location)
    selection_key = custom_case_selection_key(dataset, location)

    assert app.session_state[ACTIVE_RULE_KEY] == app.session_state[LIBRARY_KEY][0]["id"]
    assert app.multiselect(key=case_key).value == ["A.0"]
    assert app.session_state[selection_key] == ["A.0"]
    assert not app.exception