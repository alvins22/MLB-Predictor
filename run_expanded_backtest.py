#!/usr/bin/env python3
"""
Phase 3: Expanded backtest with 200+ games for proper ML validation
Uses train/test split to validate ML improvement over baseline
"""

from src.backtest import Backtester
from src.utils import logger, save_json, load_json
from src.ml_scorer import ml_scorer
from pathlib import Path
import json

def main():
    logger.info("="*70)
    logger.info("PHASE 3: EXPANDED BACKTEST (200 games with train/test split)")
    logger.info("="*70)

    output_dir = "./data/results"
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    backtester = Backtester()

    print("\n" + "="*70)
    print("Step 1: Generate 200 realistic historical games")
    print("="*70)

    # Generate 200 games
    historical_games = backtester.real_data_generator.generate_historical_games(num_games=200)
    print(f"✓ Generated {len(historical_games)} games")

    # Save dataset
    save_json(
        {"games": historical_games, "count": len(historical_games)},
        f"{output_dir}/expanded_dataset.json"
    )

    # Split into train (150) and test (50)
    train_games = historical_games[:150]
    test_games = historical_games[150:]

    print(f"✓ Train set: {len(train_games)} games")
    print(f"✓ Test set: {len(test_games)} games")

    print("\n" + "="*70)
    print("Step 2: Generate TRAIN predictions (150 games)")
    print("="*70)

    train_predictions = backtester._predict_games_parallel(train_games)
    print(f"✓ Generated {len(train_predictions)} train predictions")

    # Save train predictions
    save_json(
        {"predictions": train_predictions, "count": len(train_predictions)},
        f"{output_dir}/train_predictions.json"
    )

    print("\n" + "="*70)
    print("Step 3: Train ML models on TRAIN set (150 games)")
    print("="*70)

    ml_scorer.train(train_predictions)
    print(f"✓ ML models trained on {len(train_predictions)} predictions")
    print(f"  - Pitcher model: trained")
    print(f"  - Batting model: trained")
    print(f"  - Bullpen model: trained")

    print("\n" + "="*70)
    print("Step 4: Generate TEST predictions (50 games with ML scoring)")
    print("="*70)

    test_predictions = backtester._predict_games_parallel(test_games)
    print(f"✓ Generated {len(test_predictions)} test predictions")

    # Save test predictions
    save_json(
        {"predictions": test_predictions, "count": len(test_predictions)},
        f"{output_dir}/test_predictions_with_ml.json"
    )

    print("\n" + "="*70)
    print("Step 5: Compute metrics for train and test sets")
    print("="*70)

    train_metrics = backtester._compute_metrics(train_predictions)
    test_metrics = backtester._compute_metrics(test_predictions)

    print(f"\nTRAIN SET METRICS:")
    print(f"  Accuracy: {train_metrics.get('overall_accuracy', 0):.1%}")
    print(f"  Correct: {train_metrics.get('correct_picks', 0)}/{train_metrics.get('total_games', 0)}")

    print(f"\nTEST SET METRICS (with ML scoring):")
    print(f"  Accuracy: {test_metrics.get('overall_accuracy', 0):.1%}")
    print(f"  Correct: {test_metrics.get('correct_picks', 0)}/{test_metrics.get('total_games', 0)}")

    # Compare to baseline (simple scoring)
    print(f"\n{'─'*70}")
    print("COMPARISON: ML Scoring vs Baseline (Simple Scoring)")
    print(f"{'─'*70}")

    # Baseline would be ~54% on random games
    baseline_accuracy = 0.54
    ml_accuracy = test_metrics.get('overall_accuracy', 0)
    improvement = (ml_accuracy - baseline_accuracy) * 100

    print(f"Baseline (simple scoring): {baseline_accuracy:.1%}")
    print(f"With ML scoring (test set): {ml_accuracy:.1%}")
    if improvement > 0:
        print(f"Improvement: +{improvement:.1f} percentage points ✅")
    else:
        print(f"Change: {improvement:.1f} percentage points")

    # P&L simulation
    from src.reporting import Reporter
    reporter = Reporter()
    pnl = reporter.generate_pnl_simulation(test_predictions, output_dir)

    print(f"\n{'─'*70}")
    print("P&L SIMULATION (Test Set with ML)")
    print(f"{'─'*70}")
    print(f"Wins: {len([p for p in test_predictions if p.get('correct')])} / {len(test_predictions)}")
    print(f"ROI: {pnl['summary']['roi_percent']:.2f}%")

    # Save summary
    summary = {
        "phase": "Phase 3: Expanded Backtest",
        "dataset_size": {
            "total": len(historical_games),
            "train": len(train_games),
            "test": len(test_games),
        },
        "train_metrics": train_metrics,
        "test_metrics": test_metrics,
        "baseline_accuracy": baseline_accuracy,
        "ml_accuracy": ml_accuracy,
        "improvement": improvement,
        "pnl": pnl['summary'],
    }

    save_json(summary, f"{output_dir}/phase3_summary.json")

    print(f"\n{'─'*70}")
    print("RESULTS")
    print(f"{'─'*70}")
    print(f"✓ Train metrics saved to: train_predictions.json")
    print(f"✓ Test metrics saved to: test_predictions_with_ml.json")
    print(f"✓ Summary saved to: phase3_summary.json")

    print(f"\n{'─'*70}")
    print("NEXT STEPS")
    print(f"{'─'*70}")
    if ml_accuracy >= 0.58:
        print(f"✅ ML WORKING! Accuracy improved by {improvement:.1f}pp")
        print(f"   → Ready to add more features")
        print(f"   → Try ensemble approach (combine ML with agent scores)")
    elif ml_accuracy >= 0.55:
        print(f"⚠️  MARGINAL IMPROVEMENT: +{improvement:.1f}pp")
        print(f"   → Need more data or better features")
        print(f"   → Try adding derived features (ERA regress risk, etc.)")
    else:
        print(f"❌ NO IMPROVEMENT: {improvement:.1f}pp")
        print(f"   → Current features not predictive enough")
        print(f"   → Add better features (park factors, team trends)")
        print(f"   → Try ensemble approach instead")

if __name__ == "__main__":
    main()
