# GHP Recurrence Risk Calculator (Data S1)

Web calculator for the predicted risk of recurrence at the first surveillance endoscopy after endoscopic resection of gastric hyperplastic polyps (GHPs ≥5 mm). This repository accompanies the manuscript:

> Guo Y, Huang S, Chen C, Lü Y. Recurrence after resection of gastric hyperplastic polyps: development and temporal validation of a prediction model. *Journal of Gastroenterology and Hepatology* (submitted).

## Use the calculator

Open the calculator in your browser (no installation required):

- **Online:** https://liucong1994.github.io/ghp-recurrence-web-calculator/
- **Offline:** download `Data_S1_web_calculator_v1.1.html` and open it locally in any modern browser.

The calculator presents the bootstrap-shrunken development model (ten predictors: male sex, body mass index, alcohol drinking, hypertension, dyslipidemia, proton pump inhibitor use, anticoagulant use, antral/angular location, surface erosion or white coating, and lobulation) together with the estimate recalibrated on the temporal validation cohort.

**Research use only — not validated for clinical decision-making.** Discrimination fell at temporal validation (AUC 0.682, 95% CI 0.595–0.770) and the calibration slope was 0.60 (0.30–0.91); external validation is required before any clinical use.

## Repository contents

| Path | Description |
|---|---|
| `docs/index.html` | Calculator as served on GitHub Pages (identical to Data S1) |
| `Data_S1_web_calculator_v1.1.html` | Archived copy of the calculator submitted as Data S1 (v1.1) |
| `Code/` | Analysis code (see below) |
| `README.md` | This file |

## Analysis code (`Code/`)

Complete analysis pipeline for the manuscript (26 scripts):

- **R** (`01_select.R`, `02_main.R`, `03_sens.R`, `05_lassopath.R`, `06_nomogram.R`, `06b_nomogram_dev.R`, `09_period.R`, `12_fullboot.R`, `13_extra.R`, `14_app_ref.R`, `16_review_analyses.R`, `17_review_extra.R`, `18_review_nb.R`, `19_recal_exact.R`): data preparation, LASSO with bootstrap stability selection, model fitting and shrinkage, internal and temporal validation, calibration, decision curve analysis, sensitivity and subgroup analyses, nomograms, and reviewer-requested analyses.
- **Python** (`prep.py`, `04_tables.py`, `07_figs.py`, `07b_flow.py`, `08_tables_docx.py`, `15_jgh_figs.py`, `docx_util.py`, `jgh_common.py`, `jgh_build.py`, `jgh_text.py`, `ms_text.py`): table and figure generation and assembly of the submission documents.
- **Verification** (`verify_calculator.js`): Node.js script that extracts the model from the calculator HTML and checks its predictions against the R reference predictions for all 946 analysed patients (`node verify_calculator.js <calculator.html> <validation_reference_predictions.csv>`).

Expected layout: the raw data workbook in `input/`, intermediate results in `out/`, figures in `fig/` and `fig_jgh/`, and deliverables in `deliver/`. De-identified data are available from the corresponding author on reasonable request, subject to institutional approval.

## Version and verification

- **v1.1** (2026-12): predictions for the 946 analysed patients agree with the R implementation to a maximum absolute difference of 1.2×10⁻¹⁵ (see the manuscript, Supporting Information).

## Citation

If you use this calculator, please cite the manuscript above. The journal citation and DOI will be added upon publication.

## License

MIT (see [LICENSE](LICENSE)).

## Disclaimer

This tool is provided for research purposes only. It has not been externally validated and must not be used to guide patient care. Predictions for patients using anticoagulants should be interpreted with particular caution.
