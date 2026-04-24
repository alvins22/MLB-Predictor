#!/usr/bin/env python3
"""
Run complete backtest with realistic historical data
Tests the model's actual predictive power
"""

import json
from pathlib import Path
from src.backtest import Backtester
from src.optimizer import WeightOptimizer
from src.reporting import Reporter
from src.utils import logger, save_json

def main():
    logger.info("="*70)
    logger.info("REAL BACKTEST: Testing Model Predictive Power")
    logger.info("="*70)

    # Create output directory
    output_dir = "./data/results"
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    # Run backtest with realistic data
    backtester = Backtester()

    print("\n" + "="*70)
    print("PHASE 1: BACKTEST ON 50 REAL GAMES")
    print("="*70)

    backtest_result = backtester.run_backtest(num_games=50, output_dir=output_dir)

    if not backtest_result:
        logger.error("Backtest failed!")
        return

    predictions = backtest_result.get("predictions", [])
    metrics = backtest_result.get("metrics", {})

    # Print key metrics
    print("\n" + "="*70)
    print("BACKTEST RESULTS")
    print("="*70)

    print(f"\nTotal Games: {metrics.get('total_games')}")
    print(f"Correct Predictions: {metrics.get('correct_picks')}")
    print(f"Overall Accuracy: {metrics.get('overall_accuracy'):.1%}")
    print(f"Calibration Error: {metrics.get('calibration_error'):.4f}")
    print(f"Brier Score: {metrics.get('brier_score'):.4f}")

    print(f"\nAccuracy by Confidence Level:")
    print("-" * 50)
    for conf_range, accuracy in sorted(metrics.get("accuracy_by_confidence", {}).items()):
        print(f"  {conf_range:10s} → {accuracy:.1%}")

    # Determine if model has edge
    print("\n" + "="*70)
    print("EDGE ANALYSIS")
    print("="*70)

    overall_acc = metrics.get("overall_accuracy", 0)
    high_conf_picks = [p for p in predictions if p.get("confidence", 0) >= 0.75]
    high_conf_accuracy = (
        sum(1 for p in high_conf_picks if p.get("correct")) / len(high_conf_picks)
        if high_conf_picks else 0
    )

    print(f"\nOverall Model Accuracy: {overall_acc:.1%}")

    if overall_acc > 0.55:
        print("✓ Model shows WEAK predictive edge (>55%)")
    elif overall_acc > 0.50:
        print("~ Model shows MINIMAL edge (51-55%)")
    else:
        print("✗ Model shows NO EDGE (≤50%)")

    if high_conf_picks:
        print(f"\nHigh Confidence Picks (75%+):")
        print(f"  Count: {len(high_conf_picks)} picks")
        print(f"  Accuracy: {high_conf_accuracy:.1%}")
        if high_conf_accuracy > 0.55:
            print("  ✓ HIGH CONFIDENCE PICKS HAVE EDGE")
        else:
            print("  ✗ High confidence picks underperforming")

    # Run weight optimization
    print("\n" + "="*70)
    print("PHASE 2: WEIGHT OPTIMIZATION")
    print("="*70)

    optimizer = WeightOptimizer()
    optimization_result = optimizer.grid_search(predictions, step=0.05, max_iterations=500)

    save_json(optimization_result, f"{output_dir}/optimization_result.json")

    print(f"\nOriginal Accuracy: {optimization_result['original_accuracy']:.1%}")
    print(f"Optimized Accuracy: {optimization_result['optimized_accuracy']:.1%}")
    print(f"Improvement: {optimization_result['improvement']:+.1%}")

    if optimization_result['improvement'] > 0:
        print("✓ Weights can be optimized for better accuracy")
        print(f"\nOptimized Weights:")
        for factor, weight in sorted(optimization_result['optimized_weights'].items()):
            original = optimization_result['original_weights'].get(factor, 0)
            delta = weight - original
            delta_str = f"{delta:+.2f}" if delta != 0 else "same"
            print(f"  {factor:15s}: {original:.2f} → {weight:.2f} ({delta_str})")
    else:
        print("✗ Optimization found no improvement (model already optimal)")

    # Generate P&L simulation
    print("\n" + "="*70)
    print("PHASE 3: P&L SIMULATION")
    print("="*70)

    reporter = Reporter()
    pnl_result = reporter.generate_pnl_simulation(predictions, output_dir)

    save_json(pnl_result, f"{output_dir}/pnl_summary.json")

    print(f"\nSimulated Betting Results (at -110 odds, $100/game):")
    print(f"  Total Picks: {pnl_result['summary']['total_picks']}")
    print(f"  Wins: {pnl_result['summary']['winning_picks']}")
    print(f"  Losses: {pnl_result['summary']['losing_picks']}")
    print(f"  Total Wagered: ${pnl_result['summary']['total_wagered']:.2f}")
    print(f"  Total Profit/Loss: ${pnl_result['summary']['total_profit_loss']:.2f}")
    print(f"  ROI: {pnl_result['summary']['roi_percent']:.2f}%")

    if pnl_result['summary']['roi_percent'] > 5:
        print("  ✓ PROFITABLE MODEL (ROI > 5%)")
    elif pnl_result['summary']['roi_percent'] > 0:
        print("  ~ Marginally profitable")
    else:
        print("  ✗ Losing model")

    print(f"\nHigh Confidence Picks ROI: {pnl_result['high_confidence']['roi_percent']:.2f}%")
    print(f"Sharpe Ratio: {pnl_result['risk_metrics']['sharpe_ratio']:.2f}")
    print(f"Max Losing Streak: {pnl_result['risk_metrics']['max_losing_streak']} picks")
    print(f"Kelly Criterion (Optimal Bet Size): ${pnl_result['risk_metrics']['recommended_bet_size']:.2f}")

    # Final verdict
    print("\n" + "="*70)
    print("FINAL VERDICT")
    print("="*70)

    verdict_items = []

    if overall_acc > 0.55:
        verdict_items.append("✓ Model has predictive edge (accuracy > 55%)")
    else:
        verdict_items.append("✗ Model lacks predictive edge (accuracy ≤ 55%)")

    if metrics.get("calibration_error", 1) < 0.10:
        verdict_items.append("✓ Model is well-calibrated")
    else:
        verdict_items.append("✗ Model is poorly calibrated (overconfident?)")

    if pnl_result['summary']['roi_percent'] > 0:
        verdict_items.append("✓ Model would be profitable at -110 odds")
    else:
        verdict_items.append("✗ Model would lose money")

    if high_conf_accuracy > 0.55 and len(high_conf_picks) > 5:
        verdict_items.append("✓ High-confidence picks have edge")
    else:
        verdict_items.append("⚠ High-confidence picks unreliable")

    print("\n".join(verdict_items))

    # Recommendations
    print("\n" + "="*70)
    print("RECOMMENDATIONS")
    print("="*70)

    if overall_acc > 0.58:
        print("✓ Model is PRODUCTION READY")
        print("  → Use for live predictions with high confidence picks (75%+)")
        print("  → Bet Kelly fraction (25% of optimal)")
        print("  → Monitor ROI weekly")

    elif overall_acc > 0.54:
        print("~ Model has potential but needs refinement")
        print("  → Add more historical data (100+ games)")
        print("  → Try new agents or factors")
        print("  → Test different weight combinations")

    else:
        print("✗ Model needs major improvements")
        print("  → Add injury data, momentum factors")
        print("  → Use machine learning for factor scoring")
        print("  → Increase data quality and quantity")
        print("  → Consider completely different approach")

    # Save summary
    summary = {
        "timestamp": str(__import__('datetime').datetime.now().isoformat()),
        "games_tested": metrics.get("total_games"),
        "overall_accuracy": metrics.get("overall_accuracy"),
        "calibration_error": metrics.get("calibration_error"),
        "brier_score": metrics.get("brier_score"),
        "pnl_roi": pnl_result['summary']['roi_percent'],
        "optimization_improvement": optimization_result['improvement'],
        "high_conf_accuracy": high_conf_accuracy,
        "has_edge": overall_acc > 0.55,
        "is_profitable": pnl_result['summary']['roi_percent'] > 0,
    }

    save_json(summary, f"{output_dir}/backtest_summary.json")

    print("\n" + "="*70)
    print("Results saved to: ./data/results/")
    print("  → backtest_report.md (detailed analysis)")
    print("  → backtest_summary.json (key metrics)")
    print("  → optimization_result.json (optimized weights)")
    print("  → pnl_summary.json (P&L simulation)")
    print("="*70 + "\n")

if __name__ == "__main__":
    main()
