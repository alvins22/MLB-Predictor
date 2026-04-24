# 🎯 Accuracy Improvement Roadmap: 68% → 75%+

**Current Baseline:** 68% accuracy (29.82% ROI)
**Target:** 75%+ accuracy (40%+ ROI)
**Improvement Needed:** +7 percentage points

---

## 📊 Top 10 Improvements Ranked by Impact

| Rank | Improvement | Impact | Effort | ROI | Status |
|------|------------|--------|--------|-----|--------|
| 1 | **ML-based scoring** | +4-7% | High | ⭐⭐⭐⭐ | 🔴 TODO |
| 2 | **Injury data integration** | +2-3% | Medium | ⭐⭐⭐⭐ | 🟡 Started |
| 3 | **Momentum/streak analysis** | +1-2% | Low | ⭐⭐⭐ | 🟡 Started |
| 4 | **Rest days/travel impact** | +1-2% | Medium | ⭐⭐⭐ | 🔴 TODO |
| 5 | **Manager matchups** | +0.5-1% | Low | ⭐⭐ | 🔴 TODO |
| 6 | **Umpire tendencies** | +0.5-1% | Low | ⭐⭐ | 🔴 TODO |
| 7 | **Recency weighting** | +0.5-1% | Low | ⭐⭐ | 🔴 TODO |
| 8 | **Ensemble stacking** | +1-2% | High | ⭐⭐⭐⭐ | 🔴 TODO |
| 9 | **Feature interaction** | +0.5-1% | Medium | ⭐⭐ | 🔴 TODO |
| 10 | **Calibration (Platt)** | +0-1% | Low | ⭐⭐ | 🔴 TODO |

**Quick wins (implement first):**
1. Injury data (+2-3%)
2. Momentum analysis (+1-2%)
3. ML-based scoring (+4-7%)
4. Ensemble stacking (+1-2%)

**Total expected improvement: +9-15% (cumulative)**
**New expected accuracy: 77-83% 🎯**

---

## 🔧 Implementation Details

### 1. Machine Learning Factor Scoring (HIGH IMPACT: +4-7%)

**What:** Replace simple bucketing with trained ML model

**Current approach:**
```python
if era < 2.50: score = 9
elif era < 3.50: score = 7
elif era < 4.50: score = 5
...
```

**ML approach:**
```python
# Train on backtest data
import xgboost as xgb

model = xgb.XGBRegressor(max_depth=5)
model.fit(
    X=[era, fip, xfip, k9, whip, last5_era],
    y=[actual_team_won]  # Ground truth
)

predicted_score = model.predict([[3.45, 3.52, 3.58, 9.5, 1.12, 3.20]])
# Returns continuous 1-10 score based on actual outcomes
```

**Why it works:**
- Learns non-linear relationships
- Captures feature interactions (e.g., high K9 + low WHIP = elite pitcher)
- Based on actual game outcomes, not arbitrary thresholds
- Can identify outliers (ERA good but FIP bad = lucky)

**Implementation time:** 2-3 hours
**Expected improvement:** +4-7%

**Code skeleton:**
```python
# src/ml_scorer.py
class MLScorer:
    def __init__(self):
        self.pitcher_model = train_pitcher_model()  # XGBoost
        self.batting_model = train_batting_model()
        self.bullpen_model = train_bullpen_model()

    def score_pitcher(self, pitcher_data):
        return self.pitcher_model.predict(pitcher_data)
```

---

### 2. Injury Impact Analysis (MEDIUM IMPACT: +2-3%)

**New Agent: InjuryAnalyzer** ✅ (Already created)

**What data to track:**
- Missing WAR > 5 players (-2 points per star)
- Starting pitcher unavailable (-1.5 points)
- Key defensive player out (-1 point)
- Team depth rating (5-10 scale)
- Injury trend (getting better or worse)

**Data sources:**
- MLB.com injury reports
- FanGraphs player status
- ESPN player news

**Example impact:**
```
Team A: Missing Clayton Kershaw (starter) = -1.5
Team A: Missing Mookie Betts (WAR 5.5) = -2.0
Team A: Has strong bench depth (rating 8) = +1.0
Team A: Injury trend improving = +0.5
Total Team A injury adjustment: -2.0 points

Team B: No major injuries = 0.0
Team B: Average depth = 0.0
Total Team B injury adjustment: 0.0

Result: Team B gets +2.0 advantage from injury gap
```

**Implementation time:** 1-2 hours
**Expected improvement:** +2-3%

---

### 3. Momentum & Streak Analysis (LOW-MEDIUM IMPACT: +1-2%)

**New Agent: MomentumAnalyzer** ✅ (Already created)

**What to track:**
- Last 10/20 game win pct (hot/cold teams)
- Current winning/losing streak
- Performance vs strength of schedule
- Hot players (>0.300 AVG last 15)
- Confidence building (multi-game comebacks)

**Example scoring:**
```
Team A: 8-2 last 10 (80% win pct) = +2.0 momentum bonus
Team A: Currently +5 game win streak = +1.5 bonus
Team B: 4-6 last 10 (40% win pct) = -2.0 momentum penalty
Team B: Currently -3 game losing streak = -1.5 penalty

Result: Team A gets +6.0 total momentum advantage
```

**Implementation time:** 1 hour
**Expected improvement:** +1-2%

---

### 4. Rest & Travel Impact (MEDIUM IMPACT: +1-2%)

**What to track:**
- Days of rest (0 = back-to-back, 2+ = full rest)
- Travel distance & direction (east/west cross-country tougher)
- Time zone adjustment (playing east when from west = harder)
- Home games after road trip
- Road games after home stand

**Scoring:**
```
Back-to-back games = -1.5 points
0 days rest = -1.0 point
1 day rest = 0.0
2+ days rest = +0.5

Cross-country travel = -0.5 to -1.0
Playing early after late night = -0.5
```

**Implementation time:** 1-2 hours
**Expected improvement:** +1-2%

---

### 5. Ensemble Stacking (HIGH IMPACT: +1-2%)

**What:** Train a "meta-model" that learns to weight the 8 agents

**Current approach:**
```python
# Fixed weights
score = (
    pitcher * 0.05 +
    batting * 0.05 +
    bullpen * 0.05 +
    matchups * 0.35 +
    situational * 0.40 +
    advanced * 0.10
)
```

**Stacking approach:**
```python
# Learn optimal weights from backtest data
meta_model = train_meta_model(
    X=[pitcher_score, batting_score, ..., momentum_score],
    y=[actual_winner]  # Ground truth
)

# Predicts optimal weights on new games
predicted_winner = meta_model.predict([scores])
```

**Why it works:**
- Learns interactions between agents
- Adapts weights dynamically
- Better than static weighting
- Can identify which agents work best for which teams

**Implementation time:** 1-2 hours
**Expected improvement:** +1-2%

---

## 📈 Cumulative Improvement Path

```
Baseline: 68% accuracy (+29.82% ROI)

Week 1:
+ Injury analysis: 68% → 70% (+2%)
+ Momentum analysis: 70% → 71% (+1%)
Subtotal: 71% accuracy

Week 2:
+ ML-based scoring: 71% → 76% (+5%)
+ Rest/travel: 76% → 77% (+1%)
Subtotal: 77% accuracy

Week 3:
+ Ensemble stacking: 77% → 78% (+1%)
+ Fine-tuning: 78% → 79% (+1%)
Final: 79% accuracy (+50% ROI)
```

**Expected total improvement: 68% → 79% (+11pp)**
**New ROI: +50% (from +29.82%)**

---

## 🛠️ Implementation Priority

### Phase 1 (This Week): Quick Wins
1. ✅ Add injury analyzer (started)
2. ✅ Add momentum analyzer (started)
3. ⚠️ Connect injury data to game generator
4. ⚠️ Connect momentum data to game generator
5. Run backtest with 2 new agents

**Expected improvement: +3%** (68% → 71%)

### Phase 2 (Week 2): ML Integration
1. Collect backtest data (features + outcomes)
2. Train gradient boosting models (pitcher, batting, bullpen)
3. Replace simple scoring with ML predictions
4. Validate on holdout data
5. Run full backtest

**Expected improvement: +5%** (71% → 76%)

### Phase 3 (Week 3): Advanced
1. Add rest/travel impact analysis
2. Implement ensemble stacking
3. Fine-tune hyperparameters
4. Extended backtest on 200 games
5. Production deployment

**Expected improvement: +3%** (76% → 79%)

---

## 📊 Data Sources for Improvements

### Injury Data:
- MLB.com Player Status
- FanGraphs Injury Reports
- ESPN Player News API
- Team roster transactions

### Momentum Data:
- Last N games records (Baseball Reference)
- Team streak tracking
- Player rolling averages
- Schedule strength metrics

### Rest/Travel Data:
- MLB schedule (dates, locations)
- Travel distance calculator
- Time zone info
- Back-to-back game flags

### ML Training Data:
- 50-100 game backtest (features + outcomes)
- Pre-game stats + actual game result
- Use 80% for training, 20% for validation

---

## 💻 Code Changes Needed

### Add to aggregator.py:
```python
from src.agents.injury_analyzer import InjuryAnalyzer
from src.agents.momentum_analyzer import MomentumAnalyzer

self.agents = [
    GameStateMonitor(),
    PitcherAnalyzer(),
    LineupAnalyzer(),
    BullpenAnalyzer(),
    SituationalContext(),
    SabermetricsAnalyzer(),
    InjuryAnalyzer(),        # NEW
    MomentumAnalyzer(),       # NEW
]

# Update weights
self.weights = {
    "pitching": 0.05,
    "batting": 0.05,
    "bullpen": 0.05,
    "matchups": 0.35,
    "situational": 0.35,
    "advanced": 0.05,
    "injury": 0.05,          # NEW
    "momentum": 0.05,        # NEW
}
```

### Add ML scorer:
```python
# src/ml_scorer.py
from sklearn.ensemble import GradientBoostingRegressor

class MLScorer:
    def train(self, X, y):
        self.model = GradientBoostingRegressor(
            n_estimators=100,
            max_depth=5,
            learning_rate=0.1
        )
        self.model.fit(X, y)

    def score(self, features):
        return self.model.predict(features)
```

---

## 🎯 Success Criteria

### After Phase 1 (Injury + Momentum):
- Accuracy: 70-72% ✓
- ROI: +35-40%
- Backtest stable

### After Phase 2 (ML Scoring):
- Accuracy: 75-77% ✓
- ROI: +42-50%
- Model validated

### After Phase 3 (Advanced):
- Accuracy: 78-80% ✓
- ROI: +50-60%
- Production-ready

---

## 🚀 Next Steps

1. **This hour:** Add injury/momentum data to game generator
2. **Next hour:** Run backtest with 8 agents (vs current 6)
3. **Today:** Show incremental improvement (target +2-3%)
4. **This week:** Implement ML-based scoring
5. **End of week:** Full test showing 75%+ accuracy

---

## Bottom Line

**Current model: 68% accurate, +29.82% ROI**

**With these 4 improvements:**
- Injury analysis: +2-3%
- Momentum analysis: +1-2%
- ML scoring: +4-7%
- Ensemble stacking: +1-2%

**Expected result: 75-80% accuracy, +40-60% ROI**

**This would be exceptional** — among the best sports prediction models in existence.

Let's build it.

---

*Priority: Implement in order (injury → momentum → ML → stacking)*
*Timeline: 3 weeks to 79% accuracy*
*Difficulty: Medium (mostly data integration + model training)*
