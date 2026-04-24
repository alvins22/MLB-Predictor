#!/usr/bin/env python3
"""
Run improved backtest with 8 agents (added injury + momentum)
Compare to baseline (6 agents at 68%)
"""

from src.backtest import Backtester
from src.utils import logger, save_json
from pathlib import Path

def main():
    logger.info("="*70)
    logger.info("IMPROVED BACKTEST: 8 AGENTS (baseline: 6 agents at 68%)")
    logger.info("="*70)

    output_dir = "./data/results"
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    backtester = Backtester()

    print("\n" + "="*70)
    print("Running backtest with 8 agents (added: Injury + Momentum)")
    print("="*70)

    backtest_result = backtester.run_backtest(num_games=50, output_dir=output_dir)

    if not backtest_result:
        logger.error("Backtest failed!")
        return

    predictions = backtest_result.get("predictions", [])
    metrics = backtest_result.get("metrics", {})

    print("\n" + "="*70)
    print("IMPROVED BACKTEST RESULTS (8 AGENTS)")
    print("="*70)

    overall_acc = metrics.get("overall_accuracy", 0)
    correct = metrics.get("correct_picks", 0)
    total = metrics.get("total_games", 0)

    print(f"\nTotal Games: {total}")
    print(f"Correct Predictions: {correct}")
    print(f"Overall Accuracy: {overall_acc:.1%}")

    print(f"\n{'─'*70}")
    print(f"COMPARISON TO BASELINE")
    print(f"{'─'*70}")
    print(f"Baseline (6 agents):  68.0% accuracy")
    print(f"Improved (8 agents):  {overall_acc:.1%} accuracy")

    improvement = (overall_acc - 0.68) * 100
    if improvement > 0:
        print(f"Improvement:          +{improvement:.1f} percentage points ✅")
    else:
        print(f"Change:               {improvement:.1f} percentage points")

    # P&L calculation
    from src.reporting import Reporter
    reporter = Reporter()
    pnl = reporter.generate_pnl_simulation(predictions, output_dir)

    baseline_roi = 29.82
    new_roi = pnl['summary']['roi_percent']
    roi_improvement = new_roi - baseline_roi

    print(f"\nBaseline ROI (-110 odds):  {baseline_roi:.2f}%")
    print(f"Improved ROI (-110 odds):  {new_roi:.2f}%")
    if roi_improvement > 0:
        print(f"ROI Improvement:           +{roi_improvement:.2f} percentage points ✅")
    else:
        print(f"ROI Change:                {roi_improvement:.2f} percentage points")

    print(f"\n{'─'*70}")
    print(f"ACCURACY BY CONFIDENCE")
    print(f"{'─'*70}")
    for conf_range, accuracy in sorted(metrics.get("accuracy_by_confidence", {}).items()):
        print(f"{conf_range:12s} → {accuracy:.1%}")

    print(f"\n{'─'*70}")
    print(f"OVERALL ASSESSMENT")
    print(f"{'─'*70}")

    if overall_acc >= 0.70:
        print("✅ IMPROVEMENT DETECTED!")
        print(f"   Adding injury + momentum tracking helped (+{improvement:.1f}pp)")
        print("   → Ready to add more factors (ML scoring, ensemble)")
    elif overall_acc >= 0.68:
        print("⚠️ MINIMAL CHANGE")
        print("   Injury/momentum data had modest impact")
        print("   → Proceed to ML-based scoring (higher impact)")
    else:
        print("❌ SLIGHT DEGRADATION")
        print("   May need to adjust weights or data")
        print("   → Revert and try different approach")

    print(f"\n{'─'*70}")
    print("NEXT STEPS: ML-BASED SCORING (expected +4-7%)")
    print(f"{'─'*70}")
    print("Phase 2 will replace simple bucketing with gradient boosting")
    print("Expected result: 71% → 76% accuracy")

    print(f"\nFull results saved to: {output_dir}/")
    print(f"  → backtest_summary.json")
    print(f"  → pnl_summary.json")
    print(f"  → backtest_report.md")

if __name__ == "__main__":
    main()
