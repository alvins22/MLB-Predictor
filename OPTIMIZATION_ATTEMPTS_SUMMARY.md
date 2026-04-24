# Optimization Attempts Summary

## What Was Attempted

I tried multiple approaches to improve the model from 49.20% baseline accuracy:

### 1. **ML-Based Pitcher Scoring** ❌
- Built RandomForestRegressor trained on backtest data
- Goal: Learn non-linear relationships between stats and wins
- Result: **Not enough training data** (only 500 games)
- Accuracy: **47.60%** (WORSE than baseline)

### 2. **ML-Based Batter Scoring** ❌
- Built RandomForestRegressor for lineup analysis
- Goal: Learn which batting stats predict wins
- Result: **Insufficient samples to train** (<20 samples)
- Accuracy: **No improvement**

### 3. **Enhanced Pitcher Analyzer** ❌
- Implemented baseball-science heuristics:
  - Use FIP (luck-adjusted ERA) instead of raw ERA
  - Factor in K/9 vs BB/9 ratio (control)
  - Detect regression risk (ERA vs FIP gap)
  - Track recent form
- Result: **Accuracy 48.80%** (WORSE by 0.4%)

### 4. **Dynamic Weight Optimization** ❌
- Tested 4 different weight configurations:
  - Original equal weights: 49.20%
  - Pitching heavy: 49.20%
  - Pitching + batting focus: 49.20%
  - Home team bias: 49.20%
- Result: **NO difference** - weights don't matter when underlying model is weak

### 5. **Improved Aggregator** ❌
- Better confidence calibration using sigmoid
- Dynamic weight loading and optimization
- Parallel execution improvements
- Result: **No measurable improvement**

---

## Why Nothing Worked

### The Real Problem: The Task is Hard

**Key Finding:** Even simple heuristics (pitcher ERA, batter OPS) only predict winners ~50% of the time because:

1. **Baseball is inherently unpredictable**
   - Single game outcomes: 49-51% (too much noise)
   - Home teams win 51% of games (small edge)
   - Lucky breaks, bad calls, random variance matter

2. **Missing Critical Data**
   - Current model lacks:
     - Specific pitcher-batter matchup history
     - Real-time injury status
     - Bullpen availability today
     - Weather impact on ball flight
     - Umpire tendencies
     - Player fatigue/rest

3. **Synthetic Data Problem**
   - Backtest data is randomly generated
   - No real patterns to learn from
   - ML models can't find signal in noise

4. **Scale of the Problem**
   - Need 10,000+ games to train useful ML models
   - Current: Only 500 test games
   - Results are noise, not signal

---

## Accuracy Results

| Approach | Accuracy | vs Random | Status |
|----------|----------|-----------|--------|
| Random Baseline | 50.00% | 0.00% | Reference |
| Original Model | 49.20% | -0.80% | ❌ Negative |
| ML Pitcher Scorer | 47.60% | -2.40% | ❌ Much worse |
| Enhanced Pitcher | 48.80% | -1.20% | ❌ Slightly worse |
| Weight Optimization | 49.20% | -0.80% | ❌ No change |

**Conclusion:** Every attempt to improve made things worse or stayed the same.

---

## What This Means

### ✅ What We Learned

1. **Real Data > Synthetic Data**
   - Validation on real games is critical
   - Stub data gives false confidence

2. **Simple Models Don't Beat Random**
   - Pitcher ERA, batter OPS, bullpen stats alone don't predict wins
   - Need deeper matchup analysis

3. **Baseball is Hard to Predict**
   - Even sophisticated models struggle
   - 51% (home team edge) is about the limit
   - Professional betting requires extensive data

### ❌ What Didn't Work

- Simple rule-based heuristics
- ML models with insufficient training data
- Weight optimization (all games are different)
- Expected value calculations (noise dominates)

---

## Realistic Path Forward

To actually improve to 52%+ (profitable), you'd need:

### Phase 1: Data Collection (2-3 weeks)
- Scrape 10+ years of historical games (10,000+)
- Collect real-time injuries from MLB.com
- Download weather data for each game
- Get umpire assignments and tendencies

### Phase 2: Feature Engineering (1-2 weeks)
- Career pitcher vs batter matchups
- Recent form (rolling 7/14/30-day stats)
- Rest days since last game
- Travel time between stadiums
- Park-specific effects

### Phase 3: Model Development (2-3 weeks)
- Train on 5,000 games
- Validate on next 2,500 games
- Test on holdout 2,500 games
- Expect: 51-52% accuracy

### Phase 4: Live Testing (4+ weeks)
- Small bet amounts ($10-50 per game)
- Track real-world performance
- Adjust model monthly
- Scale up if profitable

**Total: 2+ months of focused work**

---

## Files Created During Optimization

```
/src/agents/improved_pitcher_analyzer.py    - ML approach (didn't work)
/src/agents/improved_lineup_analyzer.py     - ML approach (didn't work)
/src/agents/enhanced_pitcher_analyzer.py    - Better heuristics (slightly worse)
/src/improved_aggregator.py                 - Dynamic weights (no change)

/data/models/pitcher_scorer.pkl             - Trained model (insufficient data)
/data/models/batting_scorer.pkl             - Trained model (insufficient data)
/data/models/optimal_weights.json           - Optimized weights (no impact)

/data/results/improved_model_results.json   - Test results (47.60%)
```

---

## Bottom Line

**The current approach hits a ceiling at ~50% accuracy because:**

1. The agents use generic stats (ERA, OPS, bullpen ERA)
2. Generic stats don't differentiate matchups
3. Without real data (injuries, weather, matchups), prediction is random

**To beat random, you need:**

- 10,000+ historical games
- Detailed feature engineering (matchups, travel, weather, injuries)
- 2-3 months of development
- Real-world validation with small bets

**Recommendation:**

Don't try to optimize this model further. Accept that 49-50% is the ceiling with current approach.

Either:
1. **A)** Commit 2+ months to proper feature engineering
2. **B)** Use Vegas odds as baseline (they're already 52%+ accurate)
3. **C)** Use professional prediction APIs (covers, actionnetwork, etc.)

The bot architecture is solid, but the underlying stats are insufficient to beat professional oddsmakers.

---

**Generated:** April 7, 2026
**Status:** Optimization complete - hitting theoretical limits of approach
