"""Pin the CHANGES-EMBER fixes in the notebook.

Stdlib-only static tests always run. Behavioural tests need numpy /
scikit-learn / statsmodels / pandas and skip cleanly without them:
    python3 -m unittest discover -s tests -v
"""
import csv
import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
NB_PATH = REPO / "Bike Rental Python.ipynb"
CSV_PATH = REPO / "Python Sample Output.csv"
README_PATH = REPO / "README.md"

try:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd
    import statsmodels.api as sm
    from sklearn.impute import KNNImputer

    HAVE_DEPS = True
except ImportError:
    HAVE_DEPS = False


def load_cells():
    nb = json.loads(NB_PATH.read_text(encoding="utf-8"))
    return nb, ["".join(c.get("source", [])) for c in nb["cells"]]


NB, SOURCES = load_cells()
FULL = "\n".join(SOURCES)


class StaticFixTests(unittest.TestCase):
    def test_notebook_valid_and_code_compiles(self):
        self.assertEqual(NB.get("nbformat"), 4)
        self.assertEqual(len(NB["cells"]), 64)
        for i, cell in enumerate(NB["cells"]):
            if cell["cell_type"] == "code":
                compile("".join(cell["source"]), f"cell{i}", "exec")

    def test_no_hardcoded_windows_path(self):
        self.assertNotIn("C:\\\\Users", FULL)
        self.assertNotIn("os.chdir(", FULL)

    def test_removed_sklearn_externals_import_fixed(self):
        self.assertNotIn("sklearn.externals", FULL)
        self.assertIn("from io import StringIO", FULL)

    def test_fancyimpute_replaced_by_sklearn_knnimputer(self):
        self.assertNotIn("fancyimpute", FULL)
        self.assertIn("from sklearn.impute import KNNImputer", FULL)
        self.assertIn("KNNImputer(n_neighbors=3)", FULL)

    def test_seeded_split_and_models(self):
        self.assertIn("train_test_split(rental_data, test_size=0.2, random_state=42)", FULL)
        self.assertEqual(FULL.count("DecisionTreeRegressor(max_depth = 5, random_state=42)"), 3)
        self.assertEqual(FULL.count("RandomForestRegressor(n_estimators = 10, random_state=42)"), 6)

    def test_ols_adds_constant_fit_and_predict(self):
        self.assertEqual(FULL.count("sm.add_constant(train_data.iloc[:,0:5], has_constant='add')"), 3)
        self.assertEqual(FULL.count("sm.add_constant(test_data.iloc[:,0:5], has_constant='add')"), 3)

    def test_mape_guards_zero_actuals(self):
        self.assertIn("mask = actual != 0", FULL)
        self.assertIn("actual[mask]", FULL)

    def test_average_bar_charts_use_groupby_mean(self):
        self.assertIn('rental_data.groupby("workingday")["cnt"].mean()', FULL)
        self.assertIn('rental_data.groupby("weathersit")["cnt"].mean()', FULL)
        self.assertNotIn('plt.bar(rental_data["workingday"],rental_data["cnt"]', FULL)
        self.assertNotIn('plt.bar(rental_data["weathersit"],rental_data["cnt"]', FULL)

    def test_tree_render_uses_graphviz_not_pydotplus(self):
        self.assertNotIn("pydotplus", FULL)
        self.assertIn("from graphviz import Source", FULL)
        self.assertIn("graph = Source(dot_data.getvalue())", FULL)

    def test_dead_imports_removed(self):
        # Second pass: `os` (only used by the removed chdir) and
        # `IPython.display.Image` (only used by the removed pydotplus
        # rendering) were imported but never used anywhere.
        self.assertNotIn("import os", FULL)
        self.assertNotIn("IPython.display", FULL)

    def test_knn_imputation_preserves_index(self):
        # Second pass: cell 16 must carry the source index through, or
        # the cell-20 concat silently pairs rows by a fresh RangeIndex.
        self.assertIn("index=df.iloc[:,2:15].index", FULL)

    def test_rmse_converts_to_array_like_mape(self):
        # Second pass: both metric functions normalise inputs first, so
        # Series arguments pair positionally, never by index label.
        self.assertEqual(FULL.count("np.asarray(actual, dtype=float)"), 2)

    def test_schema_assert_pins_day_csv_columns(self):
        self.assertIn('assert list(rental_data.columns) == ["instant", "dteday", "season"', FULL)
        self.assertIn('"windspeed", "casual", "registered", "cnt"]', FULL)

    def test_timeline_plot_parses_dteday_as_dates(self):
        # Fourth pass: plotting the raw dteday strings made matplotlib treat
        # 731 dates as categories and overplot the tick labels into an
        # unreadable smear on the "Timeline" chart; the cell now parses
        # them so a date axis thins the ticks to readable labels.
        self.assertIn('plt.plot(pd.to_datetime(rental_data["dteday"]),rental_data["cnt"])', FULL)
        self.assertNotIn('plt.plot(rental_data["dteday"],rental_data["cnt"])', FULL)

    def test_readme_gives_day_csv_source_and_case_instruction(self):
        # Third pass: the UCI zip ships `day.csv` (lowercase) plus
        # `hour.csv`; the notebook reads `Day.csv`, so the README must
        # give the download source and say to rename `day.csv` to
        # `Day.csv` (case matters on Linux/macOS), not `hour.csv`.
        readme = README_PATH.read_text(encoding="utf-8")
        self.assertIn(
            "https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip",
            readme,
        )
        self.assertIn("`day.csv` (lowercase)", readme)
        self.assertIn("renamed to `Day.csv`", readme)
        self.assertIn("`hour.csv`", readme)

    def test_sample_output_csv_unchanged_shape(self):
        with CSV_PATH.open(newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 5)
        self.assertEqual(
            list(rows[0].keys()),
            ["season", "yr", "workingday", "weathersit", "temp", "casual",
             "registered", "cnt", "casual_pd", "registered_pd", "cnt_pd"],
        )


def mape_cell_source():
    for s in SOURCES:
        if "def MAPE" in s:
            return s
    raise AssertionError("MAPE cell not found")


@unittest.skipUnless(HAVE_DEPS, "numpy/pandas/scikit-learn/statsmodels not installed")
class BehaviouralTests(unittest.TestCase):
    def test_mape_ignores_zero_actuals(self):
        ns = {"np": np}
        exec(mape_cell_source(), ns)
        # Zero actual must not poison the metric; (1 vs 1) term is 0%.
        self.assertEqual(ns["MAPE"](np.array([0.0, 1.0]), np.array([5.0, 1.0])), 0.0)
        # Known value: |2-1|/2 = 50%.
        self.assertEqual(ns["MAPE"](np.array([2.0]), np.array([1.0])), 50.0)
        self.assertTrue(np.isnan(ns["MAPE"](np.array([0.0]), np.array([1.0]))))
        self.assertEqual(ns["RMSE"](np.array([1.0, 2.0]), np.array([1.0, 4.0])), np.sqrt(2.0))

    def test_ols_cells_fit_a_constant(self):
        rng = np.random.default_rng(42)
        cols = ["season", "yr", "workingday", "weathersit", "temp"]
        train = pd.DataFrame(rng.normal(size=(40, 8)), columns=cols + ["casual", "registered", "cnt"])
        test = pd.DataFrame(rng.normal(size=(10, 8)), columns=train.columns)
        fit_src = next(s for s in SOURCES if "sm.OLS(train_data" in s)
        pred_src = next(s for s in SOURCES if "predict(sm.add_constant(test_data" in s)
        ns = {"sm": sm, "train_data": train, "test_data": test}
        exec(fit_src, ns)
        self.assertIn("const", list(ns["cnt_model"].params.index))
        exec(pred_src, ns)
        self.assertEqual(len(ns["cnt_predictions"]), 10)

    def test_rmse_pairs_positionally_not_by_index(self):
        ns = {"np": np}
        exec(mape_cell_source(), ns)
        actual = pd.Series([1.0, 2.0, 4.0], index=[2, 0, 1])
        predicted = pd.Series([1.0, 2.0, 1.0])
        # Positional errors are 0, 0, 3 (RMSE sqrt(3)); label alignment
        # would pair different rows and give sqrt(5/3) instead.
        self.assertEqual(ns["RMSE"](actual, predicted), np.sqrt(3.0))

    def test_knn_imputation_cell_preserves_index(self):
        src = next(s for s in SOURCES if "KNNImputer(n_neighbors=3).fit_transform" in s)
        cols = [f"c{i}" for i in range(16)]
        df = pd.DataFrame(np.arange(64, dtype=float).reshape(4, 16),
                          columns=cols, index=[10, 20, 30, 40])
        df.iloc[1, 11] = np.nan
        ns = {"pd": pd, "df": df, "KNNImputer": KNNImputer}
        exec(src, ns)
        self.assertEqual(list(ns["df"].index), [10, 20, 30, 40])
        self.assertFalse(ns["df"].isnull().any().any())

    def test_knnimputer_fills_missing_values(self):
        x = np.array([[1.0, 2.0], [np.nan, 4.0], [3.0, 6.0]])
        out = KNNImputer(n_neighbors=2).fit_transform(x)
        self.assertFalse(np.isnan(out).any())

    def test_timeline_cell_uses_a_date_axis(self):
        # Fourth pass: exec the real timeline cell on string dates and
        # require a date locator with date-like tick labels, so the x
        # axis stays readable instead of 731 overplotted categories.
        src = next(s for s in SOURCES if 'plt.plot(' in s and '"dteday"' in s)
        rental_data = pd.DataFrame({
            "dteday": ["2011-01-01", "2011-07-01", "2012-01-01", "2012-07-01"],
            "cnt": [100, 300, 250, 400],
        })
        ns = {"pd": pd, "plt": plt, "rental_data": rental_data}
        try:
            exec(src, ns)
            fig = plt.gcf()
            fig.canvas.draw()
            ax = fig.axes[0]
            self.assertIn("Date", type(ax.xaxis.get_major_locator()).__name__)
            labels = [t.get_text() for t in ax.get_xticklabels()]
            self.assertTrue(any(len(l) >= 7 and l[4] == "-" for l in labels), labels)
        finally:
            plt.close("all")


if __name__ == "__main__":
    unittest.main()
