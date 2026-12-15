# Rental-Bikes-count-Prediction
Based on the environmental and seasonal data, we have to predict the total count of bikes to be rented on a particular day.

## Running

`Bike Rental Python.ipynb` needs `Day.csv` (731 rows, 16 columns:
`instant, dteday, season, yr, mnth, holiday, weekday, workingday, weathersit, temp, atemp, hum, windspeed, casual, registered, cnt`)
placed next to the notebook. `Day.csv` is not in this repo; download
it from the UCI Bike Sharing Dataset
(https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip).
The zip contains `day.csv` (lowercase) and `hour.csv`: copy `day.csv`
(not `hour.csv`) next to the notebook renamed to `Day.csv` — the
capitalised name matters on case-sensitive filesystems (Linux/macOS).
Dependencies:
pandas, numpy, matplotlib, seaborn, scikit-learn, statsmodels,
graphviz (plus the Graphviz `dot` binary for the decision-tree cell).

Run all cells top to bottom. The saved cell outputs predate the
seeded splits in `CHANGES-EMBER.md`, so treat them as history, not
as results of the current code, until the notebook is re-run.
