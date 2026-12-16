# CHANGES-EMBER — Bike-Rental perfecting pass

Scope: the repo in `Bike-Rental/` (`Bike Rental Python.ipynb`, 64 cells;
`Project Report - Bike Rental.docx`; `Python Sample Output.csv`, 5 rows;
`README.md`, 2 lines). The whole repo was read as if new: every notebook
cell source and saved output, the report text extracted from the docx,
the CSV values, and the README. No commit, push, or remote was touched.
No emulator was started. No credentials exist in the tree.

Verification environment (throwaway venv in `/tmp`, nothing installed
into the tree): Python 3.14.4, pandas 3.1.2, numpy 2.5.5,
scikit-learn 1.10.0, statsmodels 0.15.0, seaborn 0.13.2,
matplotlib 3.11.2, graphviz 0.21, nbconvert 7.18.0, ipykernel 7.4.0,
Graphviz `dot` 14.1.2. The system `python3` on this machine has none of
the scientific packages, so system-python test runs skip the
behavioural tests (exact counts below).

## Fixes applied

Notebook edits are source-only in 14 cells (1, 3, 6, 16, 32, 34, 35, 38,
40, 44, 45, 51, 57, 59). Cell outputs, execution counts, and metadata in
the tree notebook are byte-preserved from the original (verified by
JSON comparison against a pre-edit copy). No files were deleted.

1. **Broken import: `sklearn.externals.six`** (cell 1).
   `from sklearn.externals.six import StringIO` raises
   `ModuleNotFoundError` on every scikit-learn since 0.23 (confirmed
   here), so the notebook died at import. Replaced with
   `from io import StringIO`, the stdlib class the code actually uses.

2. **Unmaintained imputer: `fancyimpute.KNN`** (cells 1, 16).
   `fancyimpute` is unmaintained and did not finish installing here
   (60 s probe timed out mid-tree in its cvxpy dependencies), while
   scikit-learn is already a dependency. Replaced
   `KNN(k=3).fit_transform(...)` with
   `KNNImputer(n_neighbors=3).fit_transform(...)` from
   `sklearn.impute`: same algorithm, same k, same uniform weighting
   default. See "unverified" for the equivalence caveat.

3. **Hardcoded Windows path** (cell 3).
   `os.chdir("C:\\Users\\admin\\Desktop\\Aravi\\...")` made the notebook
   fail on every other machine. Removed; the cell now states that
   `Day.csv` must sit next to the notebook, which is how the two
   existing `read_csv("Day.csv")` calls (cells 5, 54) already work.

4. **Schema pin** (cell 6). The notebook uses positional `iloc` slices
   in 63 places, which silently compute wrong results if the CSV
   column order changes. Added an assertion of the full 16-column
   `Day.csv` order (`instant` … `cnt`, per report Table 1.3) so a
   wrong file fails loudly at load instead of silently downstream.
   The `iloc` code itself was not rewritten (see found-not-fixed).

5. **Non-reproducible, incomparable model comparison** (cells 34, 35,
   40, 51). `train_test_split` and both tree ensembles had no
   `random_state`, and the saved execution counts prove the printed
   metrics came from different runs (split at count 89, decision-tree
   metrics at 22, random-forest at 90–92, linear regression at 75–77),
   so the "Random Forest is best" conclusion (cell 49) compared models
   on different test sets. Added `random_state=42` to the split, all
   three decision trees, and all six random forests (fit and final).
   On one shared seeded split the conclusion still holds for `cnt`
   (MAPE: decision tree 18.46, random forest 15.53, linear 21.28;
   RMSE: 0.118, 0.093, 0.110). Full numbers under Verification.

6. **OLS fitted without an intercept** (cells 44, 45).
   `sm.OLS(y, X)` does not add a constant, so all three linear models
   were forced through the origin; the saved summary confirms no
   `const` row and an uncentred R-squared of 0.966. Both fit and
   predict now wrap features in
   `sm.add_constant(..., has_constant='add')`. With the constant, the
   `cnt` model on the seeded split has `const = 0.0847` and a
   (centred, comparable) R-squared of 0.779.

7. **MAPE divided by zero** (cell 32). Targets are min–max normalised
   in cell 29, so the minimum row has `actual == 0` and the old MAPE
   returned inf/nan whenever that row landed in the test set. MAPE now
   averages over non-zero actuals and returns `nan` only if every
   actual is zero. RMSE is unchanged.

8. **"Average Count" bar charts plotted every raw row** (cells 57, 59).
   `plt.bar(rental_data["workingday"], rental_data["cnt"])` draws 731
   overlapping bars at x = 0/1 (same for `weathersit`), not the
   averages the ylabel and the interpreting markdown (cells 58, 60)
   describe. Both charts now plot
   `rental_data.groupby(...)[ "cnt"].mean()`, keeping the original
   labels and bar width.

9. **Decision-tree rendering broken on current libraries** (cells 1,
   38). First end-to-end run failed only here:
   `TypeError: sequence item 1: expected str instance, ParseResults
   found` from unmaintained `pydotplus` against modern pyparsing.
   Replaced `import pydotplus as pdp` +
   `pdp.graph_from_dot_data(...)` / `graph.write_png(...)` /
   `Image(graph.create_png())` with `from graphviz import Source` +
   `Source(dot_data.getvalue())` + `graph.render("DT", format="png")`.
   Same DOT input, same exported `DT.png`, same displayed tree.

10. **README gave no run instructions** (`README.md`).
    Original two lines kept verbatim; added a short Running section:
    `Day.csv` is required and is not in the repo, its 16 columns, the
    dependency list (with `graphviz` replacing `pydotplus`), and the
    warning that saved outputs predate the seeded code.

## Tests added

`tests/test_notebook_fixes.py` (stdlib `unittest`; no test harness
existed in this repo). 11 static tests pin every fix above against the
notebook JSON (no hardcoded path, both import swaps, all seed counts,
`add_constant` fit+predict counts, MAPE mask, both `groupby(...).mean()`
charts, schema assert, graphviz rendering, all code cells compile,
sample CSV shape unchanged). 3 behavioural tests exec the actual
notebook MAPE cell (zero-actual and known-value cases) and the actual
OLS fit/predict cells on synthetic frames (asserts a `const`
coefficient exists), and smoke-test `KNNImputer`; they skip when the
scientific stack is absent.

Exact results:

- System python3 (no pandas/numpy/sklearn): `Ran 14 tests ... OK
  (skipped=3)` — 11 passed, 3 skipped.
- Venv python (stack above): `Ran 14 tests ... OK` — 14 passed,
  0 skipped.

## End-to-end verification

The fixed notebook was copied to `/tmp/bike-test/run/` with the real
UCI day file as `Day.csv` (731 rows; first rows match the report's
sample tables exactly) and executed top-to-bottom with
`jupyter nbconvert --execute --allow-errors`. Result: execution counts
1–38 sequential for the 38 code cells, **zero error outputs**, no
stderr warnings, `DT.png` produced in `/tmp`. A second execution
reproduced identical metrics, confirming the seeds work. Metrics on
the shared seeded split (test size 0.2):

| Model | Casual MAPE / RMSE | Registered MAPE / RMSE | Cnt MAPE / RMSE |
|---|---|---|---|
| Decision tree | 46.32 / 0.1452 | 18.53 / 0.1139 | 18.46 / 0.1181 |
| Random forest | 43.91 / 0.1550 | 15.20 / 0.0932 | 15.53 / 0.0932 |
| Linear regression | 62.95 / 0.1398 | 21.10 / 0.1065 | 21.28 / 0.1098 |

Nothing from this run was copied back into the tree: `Day.csv`,
`DT.png`, regenerated outputs, and the executed notebook exist only
under `/tmp/bike-test/`. The tree `Python Sample Output.csv` is
byte-unchanged (its shape is pinned by test).

## Found, not fixed

- **`Day.csv` is missing from the repo** (notebook cells 5 and 54 read
  it). Mechanism: the fresh clone cannot run at all. Not fixed by
  adding the file, because fabricating or vendoring 731 rows was out
  of scope for a minimal pass; the code now looks for it next to the
  notebook and the README says where it comes from (UCI Bike Sharing
  day-level file). Supplying the file is the owner's step.
- **Saved notebook outputs are stale and internally inconsistent.**
  Execution counts run 53, 2, 3, …, 89, 90–92, 75–83, 93, 100, 102–116
  out of order, and every source fix above changes results, so the
  displayed numbers (e.g. old MAPE/RMSE tables, OLS R-squared 0.966)
  no longer correspond to the code beside them. Left in place for a
  minimal diff; the README instructs readers to re-run all cells.
  Clearing or regenerating them in-tree was deliberately not done,
  since regeneration requires the missing `Day.csv`.
- **Sample output predictions are in normalised units, not bike
  counts, and `cnt_pd ≠ casual_pd + registered_pd`.** Mechanism: cell
  29 min–max normalises each target with its own range, then three
  independent models predict each normalised target, so the identity
  `cnt = casual + registered` (true in raw counts, report Table 1.3)
  breaks in normalised space. Measured on the committed CSV:
  `cnt − (casual + registered)` is −0.417, −0.322, −0.128, −0.175,
  −0.163 per row, and `cnt_pd − (casual_pd + registered_pd)` is
  −0.404, −0.329, −0.154, −0.183, −0.201. Inverse-transforming needs
  the per-target min/max from a full re-run, so the CSV was left
  untouched and this is disclosed instead. A re-run also changes the
  predictions anyway (first row `casual_pd`: committed 0.474158 vs
  re-run 0.553280 on the seeded code).
- **Normalisation leakage** (cell 29). Min/max are computed on the
  full dataset before the split (cell 34), so test rows influence the
  training scale. The effect is small for min/max scaling, but the
  proper fix restructures cells 29/34 and invalidates the sample
  output; not done in a minimal pass.
- **Positional `iloc` throughout** (63 uses). Correct only while the
  `Day.csv` column order matches the report; mitigated by the new
  schema assert (fix 4), not rewritten to column names, which would
  be a large unverifiable churn without the dataset in-tree.
- **Report docx not edited.** `Project Report - Bike Rental.docx` is
  a 27-page (per document properties) binary Word file; it contains
  no hardcoded path or library names in its text, but its table of
  contents lists References at p. 45, which cannot be right for the
  stored page count, and its numbers describe the pre-fix pipeline.
  Editing binary Word content safely was not feasible here; listed
  for the owner. Page-by-page rendering was not verified.
- **Cosmetic leftover:** the markdown above cell 3 still says "To set
  the working directory, the following statement is used," now
  followed by a comment-only cell. Harmless; left to keep the diff
  minimal.
- **Checked, not a defect:** `sns.diverging_palette(1000, 10,
  as_cmap=True)` (cell 25) still works in seaborn 0.13.2 with no
  warning, so it was left unchanged.

## Unverified, plainly

- The tree notebook's saved outputs were **not** regenerated in-tree;
  end-to-end success was demonstrated only on the `/tmp` copy with a
  downloaded `Day.csv` on the modern stack listed above. Results on
  the original Python 3.6.4 / 2019-era stack cannot be reproduced
  here and were not attempted.
- Bit-for-bit equivalence between `KNNImputer` and the old
  `fancyimpute` KNN was not verified (the old library was not
  installed); both are k = 3 neighbour-mean imputers, but neighbour
  tie-breaking and weighting details may differ slightly, which can
  move imputed training values. The five sample-input feature values
  were identical between the committed CSV and the re-run, because
  those rows were not themselves imputed.
- The docx report was verified by extracted text only, not by
  rendered pages, images, or equations.
- No `requests`/`requirements.txt` existed or was added; dependency
  versions above are whatever `uv` resolved latest today, pinned
  nowhere in the repo.

## Removals disclosed

Removed lines: the `os.chdir("C:\\Users\\admin\\...")` call,
`from fancyimpute import KNN`, `import pydotplus as pdp`,
`from sklearn.externals.six import StringIO`,
`pdp.graph_from_dot_data(...)`, `graph.write_png("DT.png")`, and
`Image(graph.create_png())`. No files were deleted. The committed
`Python Sample Output.csv` and the docx report are unchanged.

---

# Second fresh-eyes pass (appended)

Scope: same tree, re-read cell by cell as if new. Pass-one fixes above
were verified in place, not redone. No commit, push, or remote was
touched. No emulator was started. No credentials exist in the tree.

Verification environment (throwaway venv `/tmp/bike2-venv`, nothing
installed into the tree): Python 3.14.4, pandas 3.1.2, numpy 2.5.5,
scikit-learn 1.10.0, statsmodels 0.15.0, seaborn 0.13.2,
matplotlib 3.11.2, graphviz 0.21, nbconvert 7.18.0, ipykernel 7.4.0,
Graphviz `dot` 14.1.2 — the same resolved versions as pass one. The
system `python3` has none of the scientific packages.

## Fixes applied (second pass)

Notebook edits are source-only in 3 cells (1, 16, 32). Verified by
JSON deep comparison against the pre-edit tree: only those three
cells' `source` arrays differ; all outputs, execution counts, and
metadata are unchanged. No files were deleted.

1. **Dead imports left behind by pass-one removals** (cell 1).
   `import os` was used only by the removed `os.chdir(...)` call
   (0 `os.` uses remain in code cells, grepped fresh) and
   `from IPython.display import Image` was used only by the removed
   pydotplus `Image(graph.create_png())` line (its sole remaining
   occurrence was the import itself). Both lines removed. Side
   benefit: the notebook no longer needs IPython importable for a
   headless run, so the README dependency list is now exact.

2. **KNN-imputation cell silently reset the row index** (cell 16).
   `pd.DataFrame(KNNImputer(...).fit_transform(...), columns=...)`
   builds a fresh `RangeIndex`, discarding the source index. Cell 20
   then reattaches `instant`/`dteday` with `pd.concat(axis=1)`, which
   aligns on index labels — so the imputed rows pair with the right
   identifiers today only because `read_csv` yields a `RangeIndex`
   and nothing upstream filters rows. Any upstream row filtering
   would mis-pair or NaN-fill rows silently, with no error. Fix:
   pass `index=df.iloc[:,2:15].index` through, one argument. Venv
   probe of the old form on a frame indexed `[10, 20, 30, 40]`
   returned index `[0, 1, 2, 3]`; the fixed cell preserves
   `[10, 20, 30, 40]` (pinned by test below). Companion fragility
   left as found-not-fixed: cell 20's `reset_index(drop=True)` on the
   left concat operand is a no-op only while that index is a
   `RangeIndex`; removing it was left out to keep this pass minimal.

3. **`RMSE` paired Series by index label, unlike `MAPE`** (cell 32).
   Pass one made `MAPE` convert with `np.asarray(...)`, but `RMSE`
   still subtracted raw inputs. Series-minus-Series aligns on index
   labels, so if predictions were ever a Series (today they are
   sklearn ndarrays, which pair positionally and correctly), rows
   would pair wrongly and silently. Fix: mirror the `MAPE`
   conversion in `RMSE`. Venv probe: old form on shuffled-index
   Series inputs returned 1.2910 (label-aligned) where positional
   pairing gives sqrt(3) = 1.7321 (pinned by test below). No change
   at current call sites; end-to-end metrics are identical.

## Tests added (second pass)

`tests/test_notebook_fixes.py` extended from 14 to 19 tests: 3 new
static tests (dead imports gone, cell-16 `index=` pin, both metric
functions converting — `np.asarray(actual, dtype=float)` count now
2) and 2 new behavioural tests (exec the real cell 32 and assert
positional RMSE on shuffled-index Series; exec the real cell 16 on
a non-default-index frame and assert the index survives with no
NaNs left). The two behavioural pins were probe-checked against
reconstructed old-form snippets in the venv: both fail on the old
forms (values above) and pass on the fixed cells.

Exact results:

- System python3 (no pandas/numpy/sklearn): `Ran 19 tests ... OK
  (skipped=5)` — 14 passed, 5 skipped.
- Venv python (stack above): `Ran 19 tests ... OK` — 19 passed,
  0 skipped.

## End-to-end re-verification (second pass)

The fixed notebook was copied to `/tmp/bike2-test/run/` with the
real UCI day file as `Day.csv` (downloaded to `/tmp` only; 731 rows)
and executed top-to-bottom with `jupyter nbconvert --execute
--allow-errors`. Result: execution counts 1–38 sequential for the
38 code cells, **zero error outputs**, no stderr streams, `DT.png`
produced in `/tmp`. Metrics on the shared seeded split match the
pass-one table exactly (cnt MAPE/RMSE: decision tree 18.46/0.1181,
random forest 15.53/0.0932, linear 21.28/0.1098), confirming the
three second-pass fixes change no results on the current pipeline.
Nothing was copied back into the tree: `Day.csv`, `DT.png`, the
executed notebook, and the regenerated sample CSV exist only under
`/tmp/bike2-test/`. Fresh cross-check of the stale-outputs finding:
regenerated first-row `casual_pd` is 0.553280 vs committed
0.474158, the same gap pass one measured.

## Found, not fixed (second pass; restated)

Everything in pass one's "Found, not fixed" still stands, rechecked
fresh where cheap: `Day.csv` still absent from the tree (supplied
in `/tmp` only for the verification above); saved outputs still
stale and internally inconsistent (execution counts out of order,
displayed numbers predate the seeded code — README already warns);
sample predictions still in normalised units with
`cnt_pd ≠ casual_pd + registered_pd` (fresh stdlib recomputation:
`cnt − (casual + registered)` = −0.417, −0.322, −0.128, −0.175,
−0.163; predictions row −0.404, −0.329, −0.154, −0.183, −0.201);
normalisation leakage (min/max fit on all rows before the split,
cell 29 before cell 34) stands, as does the by-design full-data fit
behind the sample-output demo in cell 51 (comment says the model is
built on the complete dataset, so those five predictions are
in-sample); positional `iloc` throughout (64 occurrences in code
cells by fresh count) still guarded only by the cell-6 schema
assert; the docx report still unedited (fresh check: document
properties still say 27 pages, no hardcoded path, library names, or
`Day.csv` string in its text, so the pass-one TOC page-number
concern stands); the markdown above cell 3 still says a statement
sets the working directory (now a comment-only cell) — text frozen
by the no-content-changes rule for this pass; still no
`requirements.txt`, versions pinned nowhere (today's resolved set
listed above); notebook metadata still advertises Python 3.6.4
(harmless). Checked fresh and not defects: cell 8's
`iloc[:,1:15]` slice matches its comment; cell 24's correlation
slice is all-numeric; `sns.diverging_palette(1000, 10, ...)` still
runs warning-free on seaborn 0.13.2 (zero stderr end-to-end);
cell 55's string-date timeline plot executes clean on matplotlib
3.11.2.

## Unverified, plainly (second pass)

- Tree notebook saved outputs were again **not** regenerated
  in-tree; end-to-end success is demonstrated only on the `/tmp`
  copy with a downloaded `Day.csv` on the modern stack above. The
  original Python 3.6.4 / 2019-era stack was not reproduced.
- Bit-for-bit equivalence between `KNNImputer` and the old
  `fancyimpute` KNN remains unverified (carry-over from pass one).
- The docx was verified by extracted text and document properties
  only, not by rendered pages, images, or equations.
- There is no package build in this repo to run; verification is
  `unittest` plus `nbconvert --execute`, both reported above with
  exact counts. Anything beyond that (e.g. rendering the docx) was
  not feasible here and was not faked.

## Removals disclosed (second pass)

Removed lines: `import os` and `from IPython.display import Image`
(cell 1). No files were deleted. The committed
`Python Sample Output.csv`, the docx report, and the README are
unchanged by this pass.

---

# Third pass — targeted (appended)

Scope: targeted themes only — clean-checkout buildability, README
accuracy, and correctness a user could hit. Pass-one and pass-two
fixes above were verified in place, not redone. The notebook itself
is unchanged by this pass (md5 `79f3f025e9d94af4a311c7351f0308d2`,
identical to the pre-pass copy); only `README.md`, the test file,
and this log changed. No commit, push, or remote was touched. No
emulator was started. No credentials exist in the tree (grepped).
Nothing was copied back into the tree from `/tmp` verification runs.

Verification environments: system `python3` 3.14.4 (no scientific
packages); `/tmp/bike2-venv` (Python 3.12.16, pandas 3.1.2,
numpy 2.5.5, scikit-learn 1.10.0, statsmodels 0.15.0,
seaborn 0.13.2, matplotlib 3.11.2, graphviz 0.21, Graphviz `dot`
present); and a fresh `/tmp/bike3-venv` created this pass with
`uv` installing only the README dependency list, unpinned — it
resolved to exactly the same versions above. The UCI zip was
downloaded to `/tmp` only for the checks below.

## Fixes applied (third pass)

1. **README gave no way to obtain `Day.csv`, and hid a filename-case
   trap** (`README.md`). The notebook reads `Day.csv` (cells 5, 54),
   but the UCI zip ships the file as lowercase `day.csv` alongside
   `hour.csv`. Evidence before the fix: in a clean `/tmp` copy of
   the tree with only lowercase `day.csv` present (the exact name
   inside the zip), execution failed at cell 5 with
   `FileNotFoundError: 'Day.csv'` and every downstream code cell
   errored in cascade. The README now gives the exact download URL
   (`https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip`,
   fetched and verified this pass), states that the zip contains
   `day.csv` (lowercase) and `hour.csv`, and instructs the reader to
   copy `day.csv` next to the notebook renamed to `Day.csv`. No
   other README claim needed changing: the 731-row count and the
   16-column list were rechecked byte-for-byte against the UCI
   header (exact match), and the dependency list matches the
   notebook imports 1:1 (`graphviz`, `io`, `matplotlib`, `numpy`,
   `pandas`, `seaborn`, `sklearn`, `statsmodels`).

## Tests added (third pass)

One static test added (19 → 20 tests total), pinning the README
source URL, the lowercase-`day.csv` wording, the rename-to-`Day.csv`
instruction, and the `hour.csv` warning. It fails on the pre-fix
README, which contained none of those strings.

Exact results:

- System python3 (no scientific stack): `Ran 20 tests ... OK
  (skipped=5)` — 15 passed, 5 skipped.
- `/tmp/bike2-venv` python: `Ran 20 tests ... OK` — 20 passed.
- Fresh `/tmp/bike3-venv` python (README deps only): `Ran 20
  tests ... OK` — 20 passed.

## End-to-end re-verification (third pass)

In a clean copy under `/tmp/bike3-clean`: with only lowercase
`day.csv`, the failure described in fix 1 reproduces (cell 5
`FileNotFoundError`, cascade downstream). With the file correctly
named `Day.csv` (byte-identical to a fresh UCI download, md5
`fc9dd35812a1ee180fe17e6ef72a4121`), `jupyter nbconvert --execute`
ran all 38 code cells with sequential counts 1–38, zero error
outputs, zero stderr streams, and `DT.png` produced. Metrics match
passes one and two exactly (cnt MAPE/RMSE: decision tree
18.46/0.1181, random forest 15.53/0.0932, linear 21.28/0.1098).
All cells were also executed in the fresh deps-only
`/tmp/bike3-venv` (no Jupyter installed there; cells exec'd
directly with the Agg backend) with identical metrics, confirming
the README dependency list is sufficient for the code itself.
Checked fresh and not defects: the interpretive markdown claims
match the real data directionally (workingday mean cnt 4585 vs
weekend 4330; weathersit 3 mean 1803 vs 4877 for situation 1;
temp–cnt correlation 0.627 vs hum −0.101); no absolute paths,
credentials, or saved error outputs remain in the tree; the tests
pass from both the repo root and the `tests/` directory.

## Found, not fixed (third pass; restated)

Everything in the pass-one/two "Found, not fixed" lists still
stands; mechanisms are recorded there and are not repeated at
length here. Restated briefly for this targeted pass: `Day.csv`
is still absent from the tree — supplying it remains the owner's
step (passes one and two decided this deliberately, and this pass
does not reverse that); the README now makes the file obtainable
in one download with the correct name, and the md5 above lets the
owner verify their copy. Saved notebook outputs are still stale;
sample predictions are still in normalised units with
`cnt_pd ≠ casual_pd + registered_pd`; normalisation leakage and
positional `iloc` throughout stand (guarded by the cell-6 schema
assert, which also rejects `hour.csv`); the docx report is still
unedited; the markdown above cell 3 still describes a statement
that no longer exists. There is still no `requirements.txt`:
this pass found no evidence it is needed today, because a fresh
unpinned install of the README list resolved to the verified
versions above and ran clean — pinning remains an owner choice,
not a demonstrated defect.

## Unverified, plainly (third pass)

- Tree notebook saved outputs were again **not** regenerated
  in-tree; end-to-end success is demonstrated only on `/tmp`
  copies with the downloaded UCI file, on Linux, headless
  (`nbconvert --execute` and direct cell exec). Opening the
  notebook in a GUI Jupyter/VS Code session, and on Windows/macOS,
  was not tested here.
- Only today's unpinned dependency resolution was verified;
  future latest versions may drift (the same caveat as pass two).
- Bit-for-bit equivalence between `KNNImputer` and the old
  `fancyimpute` KNN remains unverified (carry-over from pass one).
- The docx report was not rechecked this pass; the pass-two
  text-only findings carry over.

## Removals disclosed (third pass)

None. No lines were removed from code, no files were deleted, and
no data file was added. The notebook, the docx report, and the
committed `Python Sample Output.csv` are unchanged by this pass.

---

# Fourth pass — performance and accessibility only (appended)

Scope: NEW themes only — measurable performance waste and
accessibility defects a user could actually hit. Passes one to
three above were read and verified in place, not redone. No commit,
push, or remote was touched. No emulator was started. No
credentials exist in the tree. Every candidate below was measured
or viewed before any edit; candidates that did not clear the bar
were left unchanged and are recorded with their numbers instead of
being "optimised" for show.

Verification environments: system `python3` 3.14.4 (no scientific
packages); `/tmp/bike2-venv` from passes two/three (Python 3.12.16;
pandas 3.1.2 and scikit-learn 1.10.0 re-verified this pass, the rest
as recorded in pass three); `/tmp/bike3-venv` (pass-three
deps-only venv). Profiling and figure renders ran on copies under
`/tmp/bike2-test/run` (its `Day.csv` and venv predate this pass);
nothing from those runs was copied into the tree except the two
fixes below. The docx edit used a throwaway `python-docx` 1.2.0
install in a scratch venv outside the tree, removed after use; the
transformation is mechanical and is pinned by stdlib tests (below),
so it can be re-run or audited without that install.

## Performance findings: measured, nothing cleared the bar

Per-cell timing (fixed notebook exec'd cell by cell on the `/tmp`
copy, Agg backend): **total 2.97 s**, of which cell 1 imports are
1.97 s. The rest is ~1.0 s across 37 cells. Slowest cells:
cell 38 decision-tree PNG render 398 ms (the `dot` subprocess the
cell exists to run), cell 25 correlation heatmap 227 ms (14×12
annotated figure), cell 51 random-forest refit on the full data
61 ms (by design — comment and cell-50 markdown say the sample
model is built on the complete dataset; already disclosed in
pass two), cell 40 random-forest fits 55 ms, cell 55 timeline
plot 50 ms. Every cell-1 import is used (`sns.` ×2 for the
heatmap/palette, all others ≥2 call sites by fresh grep), so
there is no dead import weight left to lift; deferring imports
would not shorten a top-to-bottom run.

Specific waste candidates, benchmarked (medians, bike2-venv):

| Candidate | Saving if "fixed" | Verdict |
|---|---|---|
| Hoist repeated `sm.add_constant` (cells 44/45 call it 3× each on the same frame; 1.21 ms train / 1.24 ms test per call) | ~4.9 ms of 2,970 ms (0.16%) | Not perceptible; rejected as padding |
| Cell 54 re-reads `Day.csv` (1.8 ms in situ, 1.16 ms median) | ~1–2 ms | Rejected: load-bearing, not waste — cell 27 dropped `dteday`, cell 29 normalised `cnt`, and cells 55–61 need the raw columns; no pristine copy survives in memory, so the re-read *is* the recovery mechanism |
| Cache `min()`/`max()` in cell 29 (builtin called 2× each per column) | ~0.27 ms over 3 columns (241 µs → 152 µs each) | Rejected: sub-millisecond |
| `sns.diverging_palette(1000, 10)` in cell 25 | 2.9 ms once | Rejected: inherent to the chosen palette |
| Repeated `iloc[:,0:5]` slices | 0.13 ms each | Rejected: hoisting dozens of slices is churn for milliseconds |

Notebook file size was also checked as a "performance" surface:
1,011,300 bytes pre-pass, JSON parse 3.4 ms, of which 971,033
bytes are saved-output payloads (27 PNGs). Stripping outputs
would save ~3 ms of parse time and ~1 MB of download while
destroying the historical record passes one–three deliberately
preserved. Rejected; the stale-outputs disclosure in passes
one–three stands ("do not redo").

**No performance change was applied.** Any edit here would have
been below the evidence bar in the plan ("only measurable waste a
user could hit").

## Accessibility findings: two defects fixed

The notebook has no interactive controls at all (zero widget
mentions by grep; no HTML, links, or images in markdown), so there
is no keyboard-reachability surface in the notebook itself. Its
figures are raster PNGs with no text alternative — inherent to
saved notebook outputs — but every figure's finding is narrated
in adjacent markdown (cells 26, 56, 58, 60, 62, plus the EDA
prose). Saved and freshly rendered figures were viewed this pass:
the heatmap is fully legible (every cell annotated numerically,
variable names on both axes, colourbar present — colour is never
the only carrier), boxplots name the variable with values ticked
on the y-axis, and scatter/bar cells set both axis labels in
code. The decision tree fills 59 nodes by colour and all 59 also
carry `value = …` text (DOT checked), so colour is redundant
encoding there too. Two real defects did clear the bar:

1. **Timeline chart x-axis was an unreadable smear** (notebook
   cell 55). `plt.plot(rental_data["dteday"], …)` plots 731 date
   *strings* as categories; viewed renders (saved output and a
   fresh modern-stack render) both show a solid black bar where
   the dates should be — no date can be read off the axis at all.
   Fix (one line, source only): wrap in `pd.to_datetime(...)` so
   matplotlib uses a date axis. Fresh render viewed: quarterly
   ticks `2011-01` … `2013-01`, each legible. The plotted data,
   labels, and downstream cells are untouched; end-to-end metrics
   are identical (below). Old form probe: locator is
   `StrCategoryLocator`; fixed form: `AutoDateLocator` (pinned).

2. **Docx report images announced local file paths; no heading
   navigation existed** (`Project Report - Bike Rental.docx`).
   Fresh evidence (passes one–three extracted body text only and
   missed image metadata): all 40 images carry `wp:docPr/@descr`
   alt text, of which **27 are raw
   `C:\Users\admin\AppData\Local\Microsoft\Windows\INetCache\…`
   paths** a screen reader reads aloud verbatim, **10 are empty**,
   and only 3 are meaningful. `word/styles.xml` defines **no
   Heading styles at all** (23 styles; body uses `ListParagraph`
   and direct formatting), and 0 paragraphs carried an outline
   level, so heading navigation was unreachable in the 27-page
   report. Fix (accessibility metadata only; no body text,
   formatting, or images changed):
   - Alt text: the 27 path descriptions and 10 empties now carry
     the document's own nearest preceding `Fig …` caption
     (suffixed `(image k of m)` inside multi-image figures), or
     the list label for the three section-3.1 screenshots
     (`Decision Tree output`, `Random Forest output`,
     `Linear Regression output`). The 3 pre-existing meaningful
     descriptions are byte-identical to before.
   - Headings: the 31 heading paragraphs mirroring the report's
     own Contents hierarchy (Contents/Chapters/References at
     level 0 through 3.3.x subsections at level 3 and the three
     `Implementation` sub-subsections at level 4) now carry
     `w:outlineLvl`. Visual formatting is unchanged (the styles
     are manual direct formatting; only the outline level that
     screen-reader heading keys use was added).
   Verification gates on the edited file (stdlib + python-docx
   reopen, both independent routes): zip integrity OK; same 56
   parts; **all 619 paragraph texts identical** to the original;
   same 23 style ids; footer/core/settings/numbering texts
   identical; 0 path-like or empty descriptions remain; 40 images
   / 368 paragraphs / 5 tables on reopen; `outlineLvl` sits in
   schema order (`spacing, outlineLvl, rPr` spot-checked). Nine
   XML parts were re-serialised by the editing library (bytes
   differ, semantics verified identical above); media parts are
   byte-identical. Docx md5: `ade8a057835fc262de309523dc4bbd14`
   → `8848cef0cbafab1b52bfa8bca813d3e8` (750,261 → 713,998 bytes,
   recompression).

## Tests added (fourth pass)

20 → **25 tests**. Two pin the timeline fix (1 static:
`pd.to_datetime(rental_data["dteday"])` present, raw-string plot
absent; 1 behavioural: exec the real cell 55 on string dates,
assert a `Date` locator and date-shaped tick labels — fails on
the old form per the probe above, `StrCategoryLocator`). Three
new stdlib-only tests in `tests/test_docx_accessibility.py` pin
the docx fix (40 images all described with no `INetCache`/backslash
paths; caption-derived alt spot checks including the 3 kept
descriptions; the 31 `(text, outlineLvl)` headings in order) —
all three fail on the pre-fix docx (27 garbage + 10 empty
descriptions, 0 outline levels, probed). The behavioural guard now
also requires matplotlib (Agg), so skips are unchanged in meaning.

Exact results:

- System python3 (no scientific stack): `Ran 25 tests ... OK
  (skipped=6)` — 19 passed, 6 skipped.
- `/tmp/bike2-venv` python: `Ran 25 tests ... OK` — 25 passed.
- `/tmp/bike3-venv` python: `Ran 25 tests ... OK` — 25 passed.

## End-to-end re-verification (fourth pass)

The fixed notebook (tree md5 `074e5873912c44f014a9039cee447de7`;
vs the pass-two copy md5 `79f3f025e9d94af4a311c7351f0308d2` the
only difference is the one cell-55 source line, +16 bytes —
verified by diff and by JSON deep comparison showing only that
cell's `source` changed, outputs/counts/metadata untouched) was
executed top-to-bottom in `/tmp/bike2-test/run` with
`jupyter nbconvert --execute --allow-errors`: execution counts
1–38 sequential, **zero error outputs, zero stderr streams**,
`DT.png` produced. Metrics match passes one–three exactly (cnt
MAPE/RMSE: decision tree 18.46/0.1181, random forest
15.53/0.0932, linear 21.28/0.1098), confirming the timeline fix
changes no results. The fixed cell-55 figure was also rendered
standalone and viewed (legible quarterly date axis, above).
Nothing from `/tmp` runs was copied into the tree; tree
`Day.csv`/`DT.png` do not exist. `Python Sample Output.csv`
(md5 `8b5ea0ec69fe9a21c30550dfbedb05ac`) and `README.md` are
unchanged by this pass.

## Found, not fixed (fourth pass)

Performance: everything in the table above — real but
sub-perceptible (≤5 ms on a 2.97 s run) or load-bearing/by-design.
Recorded with numbers so a future pass does not re-derive them.

Accessibility, notebook: saved figures remain raster-only (no
alt-text channel exists for `image/png` outputs); conclusions
remain reachable through the adjacent markdown narration, which
is why no per-plot titles were added — titles would not give a
screen reader the chart data and would churn 11 cells for sighted
cosmetics. Remaining nits deliberately left: boxplots carry the
variable name on `xlabel` with unticked-name y-values (legible
as rendered, viewed); the first heading is `###` with no
h1/h2 (screen-reader heading navigation still works; renumbering
is content churn); cell 38's tree and cell 25's heatmap have no
`plt.title` (axis/annotations carry the information).

Accessibility, docx: alt text is caption-level by design — it
identifies each figure but does not restate per-image values
(e.g. which histogram is which variable); those readings live in
the body prose around each figure (unchanged). No Heading
*styles* were added (styles.xml defines none); outline levels
were the smallest correct change, and whether Word's Navigation
Pane (as opposed to screen-reader heading keys and outline view)
picks up outline levels without heading styles could not be
tested here — no Word/LibreOffice exists on this machine.

Everything in passes one–three "Found, not fixed" still stands
and was not redone: `Day.csv` absent from the tree, stale saved
outputs, normalised-unit sample predictions, normalisation
leakage, positional `iloc` (64 uses), the docx body text and its
numbers (including the p.45 Contents entry), no
`requirements.txt`. The docx body is now the *only* tree file
whose bytes changed besides the notebook line, tests, and this
log — its text is verified identical (above).

## Unverified, plainly (fourth pass)

- The edited docx was **not opened in Word or LibreOffice**
  (neither exists here); verification is zip/XML/schema-order
  checks, full-text identity, and python-docx reopen parity.
  Rendering, pagination, and Navigation Pane behaviour in Word
  are unconfirmed. The pre-edit file is recoverable from the
  owner's GitHub history (md5 `ade8a057…` recorded above).
- Tree notebook saved outputs were again **not** regenerated
  in-tree — cell 55's saved figure still shows the old smear
  until the owner re-runs the notebook (README already instructs
  this). The fix was verified on `/tmp` renders only, viewed
  directly, on Linux/headless modern stack.
- Timing numbers are single-machine medians on the `/tmp` copy;
  absolute milliseconds will differ elsewhere, but the two
  orders of magnitude separating candidates (≤5 ms) from the run
  total (2.97 s) carry the conclusion.
- Bit-for-bit `KNNImputer` equivalence and the 2019-era stack
  remain unverified (carry-overs from passes one–three).

## Removals disclosed (fourth pass)

Notebook: the raw-string plot call
`plt.plot(rental_data["dteday"],rental_data["cnt"])` replaced by
the `pd.to_datetime(...)` form; no other source line changed.
Docx: 27 local-path alt descriptions and 10 empty ones replaced
(the paths themselves are gone from the file); visual content,
body text, tables, and all 40 media parts untouched. No files
were deleted; no data file was added. The committed
`Python Sample Output.csv` and `README.md` are unchanged by this
pass.
