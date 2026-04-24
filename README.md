# MLB Live Game Predictor + Historical Backtester

A sophisticated multi-agent system for MLB game prediction combining real-time game analysis with historical validation.

## Architecture Overview

### Phase 1: Live Game Prediction (6 Parallel Agents)

The system deploys 6 independent analysis agents that run concurrently:

1. **Game State Monitor** — Current score, inning, leverage, live win probability
2. **Pitcher Analyzer** — Starter metrics (ERA, FIP, xFIP, pitch mix, splits)
3. **Lineup Analyzer** — All 18 batters (hot/cold detection, platoon splits, career vs pitcher)
4. **Bullpen Analyzer** — Team bullpen strength, closer profile, availability tiers
5. **Situational Context** — H2H records, park factors, weather, umpire tendencies
6. **Sabermetrics Analyzer** — Expected stats (xwOBA, xBA, xERA), regression risk

**Aggregator** combines all scores using weighted model and produces:
- Win probability
- Predicted final score
- Confidence level (50-95%)
- Key swing factors
- Upset risk assessment

### Phase 2: Historical Backtest (50-100 Historical Games)

Validates the Phase 1 model by:

1. Fetching 50-100 completed MLB games with pre-game data
2. Running the same analysis on each (no spoilers)
3. Computing accuracy metrics:
   - Overall accuracy
   - Calibration curve (predicted confidence vs actual win rate)
   - Brier score (proper scoring rule)
   - Accuracy by confidence tier
   - Over/Under accuracy
   - P&L simulation at -110 juice

4. Weight optimization using grid search or Bayesian optimization
5. Generating comprehensive report with failure analysis

## Installation

```bash
# Clone repository
git clone <repo>
cd mlb-predictor

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Configuration

Edit `config.yaml` to customize:

```yaml
weights:
  pitching: 0.20
  batting: 0.20
  bullpen: 0.15
  matchups: 0.10
  situational: 0.15
  advanced: 0.20

backtest:
  num_historical_games: 50
  parallel_workers: 10
  optimize_weights: true
  optimization_method: "grid_search"
```

## Usage

### 1. Generate Live Predictions

```bash
# Predict today's games
python mlb_predictor.py predict

# Predict games on specific date
python mlb_predictor.py predict --date 2026-04-07

# Predict specific game
python mlb_predictor.py predict --game-id mlb_20260407_001
```

Output: `./data/results/live_prediction.json`

### 2. Run Historical Backtest

```bash
# Basic backtest on 50 games
python mlb_predictor.py backtest

# Backtest on 100 games with weight optimization
python mlb_predictor.py backtest --games 100 --optimize

# Use Bayesian optimization instead of grid search
python mlb_predictor.py backtest --games 100 --optimize --optimize-method bayesian
```

Output files:
- `historical_dataset.json` — All game records
- `backtest_predictions.json` — Model predictions vs actuals
- `backtest_report.md` — Full accuracy analysis
- `optimization_result.json` — Optimized weights
- `pnl_simulation.csv` — Daily P&L

### 3. Optimize Weights

```bash
# Optimize weights for existing predictions
python mlb_predictor.py optimize --predictions ./data/results/backtest_predictions.json

# Use Bayesian optimization
python mlb_predictor.py optimize --predictions ./data/results/backtest_predictions.json --method bayesian
```

### 4. Full Pipeline

```bash
# Backtest → Optimize → Generate Reports (all in one)
python mlb_predictor.py pipeline --games 100
```

This runs:
- Historical backtest on 100 games
- Grid search weight optimization
- P&L simulation
- Calibration curve plot
- Factor analysis
- Comprehensive report

## Key Outputs

### Live Prediction JSON
```json
{
  "game_id": "mlb_20260407_001",
  "away_team": "NYY",
  "home_team": "BAL",
  "predicted_winner": "home",
  "win_probability_away": 0.42,
  "win_probability_home": 0.58,
  "confidence": 0.58,
  "predicted_final_score": {
    "away": 3,
    "home": 5,
    "total": 8
  },
  "composite_scores": {
    "away": 4.2,
    "home": 5.8
  },
  "factor_scores": {
    "away": {"pitching": 4.0, "batting": 4.5, "bullpen": 3.8, ...},
    "home": {"pitching": 5.5, "batting": 6.0, "bullpen": 5.8, ...}
  }
}
```

### Backtest Report
Contains:
- Overall accuracy
- Accuracy by confidence tier (crucial for edge detection)
- Calibration analysis
- Worst predictions (highest confidence + wrong)
- P&L simulation results
- Weight optimization recommendations

## Backtest Metrics Explained

### Critical: Accuracy by Confidence Tier

The most important validation:

| Confidence | Accuracy |
|-----------|----------|
| 50-60%    | 48%      |
| 60-70%    | 54%      |
| 70-80%    | 62%      |
| 80-90%    | 71%      |
| 90%+      | 75%      |

**Good model:** Higher confidence picks have higher win rates (upward trend)
**Bad model:** All tiers ~50% (no predictive power)

### Calibration Error

Measures if predicted confidence matches actual win rate:
- Perfect: 0.0
- Good: <0.10
- Poor: >0.15

Example: If model says "75% confidence" on 100 picks, it should win ~75 of them.

### Brier Score

Proper scoring rule for probabilistic predictions:
- Better: Closer to 0
- Random guess: 0.25
- Excellent model: <0.15

## Factor Weights

Default weights (adjust in `config.yaml`):

| Factor | Weight | Description |
|--------|--------|-------------|
| Pitching | 0.20 | Starter quality, ERA, FIP, recent form |
| Batting | 0.20 | Lineup strength, hot batters, platoon splits |
| Bullpen | 0.15 | Team bullpen ERA, availability, recent usage |
| Matchups | 0.10 | Historical H2H, pitcher vs batter records |
| Situational | 0.15 | Home/away, park factors, weather, records |
| Advanced | 0.20 | Expected stats, regression risk, clutch metrics |

Weights are auto-optimized during backtest if `optimize_weights: true` in config.

## Data Sources

The system fetches data from:

- **ESPN** — Live game state, scores, lineups
- **Baseball Reference** — Historical game logs, stats
- **FanGraphs** — Advanced metrics (xwOBA, xERA, FIP, etc.)
- **Baseball Savant/Statcast** — Pitch-level data, expected stats
- **Local Cache** — Cached data (24-hour TTL)

*Note: Current implementation uses stub data. To use live data, replace data_fetcher functions with actual web scraping/API calls.*

## Project Structure

```
mlb-predictor/
├── src/
│   ├── agents/
│   │   ├── base_agent.py
│   │   ├── game_state_monitor.py
│   │   ├── pitcher_analyzer.py
│   │   ├── lineup_analyzer.py
│   │   ├── bullpen_analyzer.py
│   │   ├── situational_context.py
│   │   └── sabermetrics_analyzer.py
│   ├── aggregator.py          # Phase 1: Combines agents
│   ├── backtest.py            # Phase 2: Historical validation
│   ├── optimizer.py           # Weight optimization
│   ├── reporting.py           # Reports, P&L, plots
│   ├── data_fetcher.py        # Web scraping, APIs, cache
│   ├── utils.py               # Logging, config, helpers
│   └── main.py                # CLI entry point
├── data/
│   ├── live_games/
│   ├── historical/
│   ├── results/
│   └── .cache/
├── config.yaml                # Configuration
├── requirements.txt           # Dependencies
├── mlb_predictor.py           # CLI script
└── README.md
```

## Workflow Example

### Day 1: Setup & Backtest

```bash
# Install and configure
pip install -r requirements.txt

# Run full pipeline (backtest + optimize + reports)
python mlb_predictor.py pipeline --games 100
```

Results show:
- Backtest accuracy: 58%
- Confidence tiers are well-calibrated
- Optimized weights improve accuracy to 61%

### Day 2: Live Predictions

```bash
# Generate predictions for today's games
python mlb_predictor.py predict --date 2026-04-07
```

Output includes:
- 15 games with predictions
- 73% average confidence
- Key swing factors for each

### Day 3: Real-Time Validation

Compare predictions from Day 2 against actual outcomes.
Update model if needed.

## Performance Targets

### Backtest Accuracy
- **Coinflip (no edge):** 50%
- **Weak edge:** 52-54%
- **Usable edge:** 55-58%
- **Strong edge:** 59-62%
- **Excellent edge:** 63%+

### P&L Simulation

At -110 juice with 100 picks:
- **55% accuracy = -5% ROI** (break-even after fees)
- **57% accuracy = +5% ROI** (modest edge)
- **60% accuracy = +10% ROI** (strong edge)
- **65% accuracy = +20% ROI** (excellent edge)

## Extending the Model

### Add New Factors

1. Create new agent in `src/agents/`
2. Inherit from `BaseAgent`
3. Implement `analyze()` method
4. Add to `Aggregator.agents` list
5. Update weight in `config.yaml`

Example:

```python
class InjuryAnalyzer(BaseAgent):
    def analyze(self, game_data):
        # Score injury impact
        return {
            "name": self.name,
            "away_score": score_injuries(game_data),
            "home_score": score_injuries(game_data),
        }
```

### Integrate Live Data

Replace stub functions in `DataFetcher`:

```python
def fetch_pitcher_stats(self, pitcher_name, team, season):
    # Scrape FanGraphs or call their API
    url = f"https://www.fangraphs.com/..."
    # Parse response, cache, return
```

### Custom Analysis

Modify score computation in agents to use custom logic:

```python
def _score_pitcher(self, pitcher_data):
    # Instead of simple ERA bucketing
    # Use machine learning regression model
    return ml_model.predict(pitcher_data)
```

## Troubleshooting

### "No games found"
- Check ESPN API is accessible
- Verify date format (YYYY-MM-DD)
- Check cache directory permissions

### "Low accuracy in backtest"
- Review factor weights in `config.yaml`
- Check data quality in historical_dataset.json
- Increase sample size (more historical games)
- Add new factors

### "Confidence predictions don't match actual"
- Model is miscalibrated
- Increase historical sample size
- Recalibrate using Platt scaling
- Review weight optimization results

## Development

### Running Tests

```bash
pytest tests/
```

### Logging

Set log level in `config.yaml`:

```yaml
logging:
  level: "DEBUG"  # INFO, DEBUG, WARNING, ERROR
  output_dir: "./data/results"
```

### Performance Profiling

```bash
python -m cProfile -s cumulative mlb_predictor.py pipeline --games 10
```

## References

- **FanGraphs Glossary:** https://www.fangraphs.com/library/
- **Statcast Data:** https://baseballsavant.mlb.com/
- **Sports Analytics:** Moneyball, The Signal and the Noise
- **Calibration:** Gneiting & Raftery (2007)

## License

MIT License

## Author

MLB Analytics Team

---

**Next Steps:**

1. Integrate live data sources (ESPN, FanGraphs APIs)
2. Deploy backtest on full season (162 games)
3. Set up daily prediction pipeline
4. Implement real-time betting integration
5. Add machine learning components for factor scoring
6. Build monitoring dashboard

**Questions?** See config.yaml for detailed parameter documentation.
