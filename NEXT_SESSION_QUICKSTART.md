# 🚀 NEXT SESSION: ML Scoring Implementation (2-3 hours)

## ⚡ TL;DR (2-minute read)

**What:** Implement ML-based factor scoring
**Why:** Increase accuracy from 68% → 75%
**How:** Train XGBoost on backtest outcomes
**Time:** 2-3 hours
**Expected result:** +7% accuracy improvement

---

## 🎬 Start Here

### 1. Understand the Problem (5 min)
Read: `PHASE2_ML_SCORING.md` (explains the approach)

**Key concept:**
```
OLD: if era < 2.50: score = 9  (hardcoded)
NEW: ml_model.predict([stats]) → 1-10 score (learns from data)
```

### 2. Create ML Scorer (30 min)
Create file: `src/ml_scorer.py`

Copy code from: `HANDOFF_DOCUMENT.md` → "Step 1: Create ML Scorer Module"

This file contains full code for:
- MLScorer class
- `.train()` method
- `.score_pitcher()`, `.score_batting()`, `.score_bullpen()` methods

### 3. Update 4 Agents (60 min)

Update these files:
- `src/agents/pitcher_analyzer.py` (copy code from HANDOFF Step 2)
- `src/agents/lineup_analyzer.py` (copy code from HANDOFF Step 3)
- `src/agents/bullpen_analyzer.py` (copy code from HANDOFF Step 4)
- `src/aggregator.py` (copy code from HANDOFF Step 5)

Each takes 15-20 min.

### 4. Install Dependencies (2 min)
```bash
pip install xgboost scikit-learn
```

### 5. Test & Backtest (30 min)
```bash
python3 run_improved_backtest.py
```

Expected output:
```
Baseline (6 agents):  68.0% accuracy
Improved (ML scoring): 75-78% accuracy  ✅
Improvement: +7 percentage points
```

### 6. Re-Optimize Weights (15 min)
```bash
python3 fix_and_reoptimize.py
```

Expected output:
```
Optimized accuracy: 75-78%
ROI improvement: +45% (from +29.82%)
```

---

## 📋 Implementation Checklist

- [ ] Read `PHASE2_ML_SCORING.md` (5 min)
- [ ] Create `src/ml_scorer.py` (30 min)
- [ ] Update `pitcher_analyzer.py` (15 min)
- [ ] Update `lineup_analyzer.py` (15 min)
- [ ] Update `bullpen_analyzer.py` (15 min)
- [ ] Update `aggregator.py` (20 min)
- [ ] Install dependencies (2 min)
- [ ] Run backtest (30 min)
- [ ] Re-optimize weights (15 min)
- [ ] Verify results (10 min)

**Total: 157 minutes ≈ 2.5-3 hours**

---

## 📂 File Locations

```
Implementation:
  ✓ HANDOFF_DOCUMENT.md             ← Copy code from this file
  ✓ PHASE2_ML_SCORING.md            ← Read this for understanding

Code to create/modify:
  🔨 src/ml_scorer.py               ← CREATE (copy from HANDOFF Step 1)
  🔨 src/agents/pitcher_analyzer.py ← UPDATE
  🔨 src/agents/lineup_analyzer.py  ← UPDATE
  🔨 src/agents/bullpen_analyzer.py ← UPDATE
  🔨 src/aggregator.py              ← UPDATE

Testing:
  ✓ run_improved_backtest.py
  ✓ fix_and_reoptimize.py

Data:
  ✓ data/results/backtest_predictions.json (training data)
```

---

## 🎯 Key Code Snippets

### Code to Create: `src/ml_scorer.py`
- Full code in: `HANDOFF_DOCUMENT.md` → Step 1
- Paste entire code block into new file
- Install: `pip install xgboost`

### Code to Update: `src/agents/pitcher_analyzer.py`
- Replace `_score_pitcher()` method
- Full code in: `HANDOFF_DOCUMENT.md` → Step 2
- Keep everything else the same

### Code to Update: `src/agents/lineup_analyzer.py`
- Replace `_score_batter()` method
- Full code in: `HANDOFF_DOCUMENT.md` → Step 3
- Keep everything else the same

### Code to Update: `src/agents/bullpen_analyzer.py`
- Replace `_score_bullpen()` method
- Full code in: `HANDOFF_DOCUMENT.md` → Step 4
- Keep everything else the same

### Code to Update: `src/aggregator.py`
- Add ML training to `predict_game()` method
- Full code in: `HANDOFF_DOCUMENT.md` → Step 5
- Insert before agent parallel execution

---

## ✅ Success Criteria

| Check | Expected | Status |
|-------|----------|--------|
| Accuracy | 75-78% | 🟡 TBD |
| ROI | +45%+ | 🟡 TBD |
| Tests pass | All green | 🟡 TBD |
| No errors | Zero exceptions | 🟡 TBD |

---

## 🚨 If Something Breaks

### Issue: XGBoost not installing
```bash
pip install --upgrade pip
pip install xgboost scikit-learn
```

### Issue: ML models won't train
Check that `data/results/backtest_predictions.json` exists
```bash
ls data/results/backtest_predictions.json
```

### Issue: Accuracy doesn't improve
1. Check that ML models are being called (add print statements)
2. Verify backtest data loaded correctly
3. Compare to baseline: `python3 run_real_backtest.py`

### Issue: Accuracy drops more than expected
1. Revert to old method and debug incrementally
2. Check feature engineering (are values in correct ranges?)
3. Try simpler models (max_depth=2 instead of 3)

---

## 📞 Session Context

**Starting state:**
- Phase 1 complete (failed, learned lesson)
- Phase 2 design complete (ML scoring approach)
- All code templates ready
- Implementation step-by-step documented

**Ending state (expected):**
- ML models trained and integrated
- Accuracy improved to 75%+
- Weights re-optimized
- Ready for production deployment

**Time:** 2.5-3 hours

---

## 🎬 Quick Command Reference

```bash
# Check current directory
pwd
# Should be: /Users/alvins/mlb-predictor

# Install dependencies
pip install xgboost scikit-learn

# Create new file
touch src/ml_scorer.py

# Run backtest
python3 run_improved_backtest.py

# Re-optimize weights
python3 fix_and_reoptimize.py

# Check results
cat data/results/backtest_summary.json

# View accuracy
grep "accuracy" data/results/backtest_summary.json
```

---

## 📖 Documentation Map

**For understanding:**
- `PHASE2_ML_SCORING.md` - Why ML works
- `ACCURACY_IMPROVEMENTS.md` - Original roadmap

**For implementation:**
- `HANDOFF_DOCUMENT.md` - Step-by-step code (copy/paste)
- `NEXT_SESSION_QUICKSTART.md` - This file

**For reference:**
- `PHASE1_RESULTS.txt` - What didn't work & lesson learned
- `BACKTEST_RESULTS.md` - Baseline metrics

---

## 🚀 Let's Build This

Everything is ready. No more planning. Time to code.

1. **Read** `PHASE2_ML_SCORING.md` (understand approach)
2. **Copy** code from `HANDOFF_DOCUMENT.md` (create files)
3. **Test** with `run_improved_backtest.py` (verify improvement)
4. **Done** in 2-3 hours with 75% accuracy

The path is clear. Go build it.

---

*Prepared: April 7, 2026*
*Next session: ML implementation*
*Expected outcome: 75% accuracy, +45% ROI*
