# Rental-Bikes-count-Prediction
Based on the environmental and seasonal data, we have to predict the total count of bikes to be rented on a particular day.

## Running

`Bike Rental Python.ipynb` needs `Day.csv` (731 rows, 16 columns:
`instant, dteday, season, yr, mnth, holiday, weekday, workingday, weathersit, temp, atemp, hum, windspeed, casual, registered, cnt`)
placed next to the notebook. `Day.csv` is not in this repo; it is the
day-level file from the UCI Bike Sharing Dataset. Dependencies:
pandas, numpy, matplotlib, seaborn, scikit-learn, statsmodels,
graphviz (plus the Graphviz `dot` binary for the decision-tree cell).

Run all cells top to bottom. The saved cell outputs predate the
seeded splits in `CHANGES-EMBER.md`, so treat them as history, not
as results of the current code, until the notebook is re-run.
