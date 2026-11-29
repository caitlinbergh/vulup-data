# vulup-data

The live data behind the Vulup Fuel Price Forecast at https://vulup.co.za.

- `forecast.json`: the current forecast. The website checks this file every 15 minutes and publishes it if it passes its checks. If it doesn't pass, the site keeps the previous version.
- `TASK.md`: the instructions for the nightly Claude scheduled task that researches the latest CEF figures and updates `forecast.json`.
- `tools/check.py`: the same checks the website runs, so a bad file is caught before it is pushed.

Everything here is public on purpose: it only contains the forecast figures shown on the website. Never add passwords, keys or waitlist data to this repository.
