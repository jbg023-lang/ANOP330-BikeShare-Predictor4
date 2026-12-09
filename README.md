# Capital Bikeshare | Demand & Revenue Planner

**Analytics consultants:** Joshua Gomes and Valeria Lopez  
ANOP 330 | Fall 2026

[Launch the Streamlit application](https://anop330-bikeshare-predictor4-6jnzrsrzhh5urcctepmsm3.streamlit.app/)

## Project overview

Our consulting project helps Capital Bikeshare management anticipate hourly rental activity, plan bike availability and evaluate potential demand-based pricing strategies. We recommend validating the model on recent data before operational adoption and testing pricing changes through a controlled pilot.

## How to use the application

### 1. Select operating conditions

Choose the hour, month, day of week, public holiday status, temperature, humidity and weather. Working-day status is calculated automatically: Monday through Friday, excluding public holidays.

The app displays historical monthly temperature and humidity ranges and weather frequencies. These are historical observations, not physical limits. Warnings identify unusual inputs; individual ranges do not guarantee that a combination has been observed before. The Fahrenheit conversion is an estimate that needs verification.

The predicted hourly rentals represent estimated rental starts across the system, not the number of bikes simultaneously in use or the inventory required at a particular station. Use higher forecasts to prioritize availability and redistribution planning, alongside station-level information.

### 2. Compare historical demand

The table compares actual and predicted average rentals for historical test hours matching the conditions shown: hour, hour and month, hour and weekday, or hour and working-day status. Observed hours is the sample size for that row. The rows are overlapping summaries, not independent samples or exact matches to every selected input. Monthly weather ranges use the full historical dataset.

### 3. Evaluate pricing and revenue

The proposed pilot changes only the single-ride unlock fee; membership prices and per-minute rates remain unchanged.

| Forecast rentals per hour | Demand level | Proposed unlock fee |
|---|---|---:|
| Below 100 | Low | $0.50 |
| 100 to below 300 | Normal | $1.00 |
| 300 to below 500 | High | $1.25 |
| 500 or more | Peak | $1.50 |

These thresholds are illustrative, not optimized or existing Capital Bikeshare policy. The app uses a standard $1 unlock fee and assumed per-minute rates of $0.15 for classic bikes and $0.35 for e-bikes. Confirm rates before a real pilot.

Open **Revenue assumptions** to change the single-ride share (default 25%), average ride duration (20 minutes), e-bike share (30%) and assumed change in single-ride demand (0%). The app estimates revenue from single rides starting in the selected hour. It does not estimate membership revenue or predict price elasticity.

Open **Optional profit scenario** to enter an assumed variable cost per ride. Contribution equals estimated revenue minus variable costs. At zero cost, contribution equals revenue. This is not net profit: fixed costs and membership revenue are excluded.

## Data and model performance

Source: [UCI Bike Sharing Dataset](https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset), Capital Bikeshare, Washington, DC, 2011–2012. The hourly file contains 17,379 observations and 17 columns. The target is total hourly rentals (`cnt`). Casual and registered rental counts were excluded because their sum equals the target.

The final decision tree uses eight predictors: hour, month, working day, temperature, humidity, weather, weekday and holiday. It was selected using cross-validation MAE after comparing a naive mean baseline, linear regression, LASSO, polynomial regression and decision tree variants.

| Metric | Result |
|---|---:|
| Training MAE | 41.25 rentals |
| Cross-validation MAE | 51.63 rentals |
| Historical test MAE | 49.43 rentals |
| Naive baseline test MAE | 140.08 rentals |
| Reduction in test MAE vs baseline | 64.7% |

MAE is the average absolute difference between actual and predicted hourly rentals, not a guaranteed error bound. The test set contains 3,476 hours and was reused during refinement, so fresh independent validation is needed.

## Business benefits and limitations

- Underprediction can lead to bike shortages and missed rentals; overprediction can lead to idle bikes and unnecessary redistribution.
- Rush-hour errors are larger in absolute rental counts. Rain and snow are particularly challenging (relative MAE about 54.5%).
- The model reflects 2011–2012 recorded rentals, not current demand or unmet demand. It does not forecast station-level inventory, special events, customer price response or actual profit.
- Before adoption, retrain and validate on recent data, monitor weekly forecast errors by hour and weather, and track stockouts, redistribution costs, ridership, revenue and affordability during a controlled pricing pilot. Reassess the model when errors persistently increase.

## Repository files

| File | Purpose |
|---|---|
| `project.ipynb` | Data preparation, modeling, evaluation and exports |
| `app.py` | Streamlit interface and scenario calculations |
| `model.pkl` | Trained decision tree |
| `historical_test_summary.csv` | Aggregated historical comparisons and monthly weather statistics |
| `requirements.txt` | Python dependencies |
| `README.md` | Project and application guide |

To run locally, install the dependencies with `pip install -r requirements.txt`, then run `streamlit run app.py`. Keep the app, model and summary CSV in the same directory. The raw training dataset is not required for app deployment.
