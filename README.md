# MPE Harmonic Analysis Dashboard

An independent Streamlit tool for reviewing harmonic results and total harmonic distortion against supplied limit series. The app supports interactive case and location selection, plot customisation, saved case selections and chart-set downloads.

## Open the app

- [Harmonic Analysis Dashboard](https://mpe-harmonics.streamlit.app/)
- [MPE Engineering Tools](https://mpe-engineering-tools.streamlit.app/) — landing page for all three dashboards.

The dashboard and landing page are separate public Streamlit Community Cloud apps.

## Input files

- Required result workbooks: .xlsx files whose worksheets contain a Harmonic Order column and case columns.
- Optional case mapping workbook: a Cases_description*.xlsx file with Cases and Conditions worksheets.
- Optional limits workbooks: .xlsx files named with a Limits_ prefix.
- Workbooks can be uploaded individually or together in a ZIP archive.

The parser identifies workbooks by filename prefix. Uploaded workbooks are kept in the current session; ZIP members are read without extracting them. Do not include client workbooks in this public repository.

## Run locally

Create the dedicated Conda environment and start the app from this repository directory:

    conda env create -f environment.yml
    conda activate mpe-harmonics
    streamlit run app.py

Run the test suite in this environment with:

    python -m pytest -q

## Review and limitations

The app plots supplied result and limit data; it does not calculate harmonic results. Confirm the workbook mapping, harmonic-order coverage and limit series, and have a competent engineer review results before engineering use.

## Deployment

Deploy app.py from the main branch of this repository in Streamlit Community Cloud. Dependencies are listed in requirements.txt.
