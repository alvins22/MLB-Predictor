"""Main entry point for MLB Predictor"""

import argparse
from pathlib import Path

from src.aggregator import Aggregator
from src.backtest import Backtester
from src.optimizer import WeightOptimizer
from src.reporting import Reporter
from src.utils import logger, load_config, save_json, load_json

config = load_config("config.yaml")

def main():
    parser = argparse.ArgumentParser(description="MLB Predictor - Multi-Agent Sports Analytics")

    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # Phase 1: Live predictions
    live_parser = subparsers.add_parser("predict", help="Generate live game predictions")
    live_parser.add_argument("--date", type=str, default=None, help="Game date (YYYY-MM-DD), defaults to today")
    live_parser.add_argument("--game-id", type=str, default=None, help="Specific game ID (optional)")
    live_parser.add_argument("--output", type=str, default="./data/results", help="Output directory")

    # Phase 2: Backtest
    backtest_parser = subparsers.add_parser("backtest", help="Run historical backtests")
    backtest_parser.add_argument("--games", type=int, default=50, help="Number of historical games to test")
    backtest_parser.add_argument("--output", type=str, default="./data/results", help="Output directory")
    backtest_parser.add_argument("--optimize", action="store_true", help="Optimize weights after backtest")
    backtest_parser.add_argument("--optimize-method", choices=["grid_search", "bayesian"], default="grid_search")

    # Weight optimization
    optimize_parser = subparsers.add_parser("optimize", help="Optimize model weights")
    optimize_parser.add_argument("--predictions", type=str, required=True, help="Path to predictions JSON file")
    optimize_parser.add_argument("--method", choices=["grid_search", "bayesian"], default="grid_search")
    optimize_parser.add_argument("--output", type=str, default="./data/results", help="Output directory")

    # Full pipeline
    pipeline_parser = subparsers.add_parser("pipeline", help="Run complete pipeline (backtest + optimize + predict)")
    pipeline_parser.add_argument("--games", type=int, default=50, help="Historical games to backtest")
    pipeline_parser.add_argument("--output", type=str, default="./data/results", help="Output directory")

    args = parser.parse_args()

    if args.command == "predict":
        cmd_predict(args)
    elif args.command == "backtest":
        cmd_backtest(args)
    elif args.command == "optimize":
        cmd_optimize(args)
    elif args.command == "pipeline":
        cmd_pipeline(args)
    else:
        parser.print_help()

def cmd_predict(args):
    """Generate live game predictions"""
    logger.info("="*60)
    logger.info("PHASE 1: LIVE GAME PREDICTION")
    logger.info("="*60)

    aggregator = Aggregator()
    predictions = aggregator.predict_live_game(date=args.date, game_id=args.game_id)

    if not predictions:
        logger.error("No predictions generated")
        return

    # Generate report
    Path(args.output).mkdir(parents=True, exist_ok=True)
    reporter = Reporter()
    reporter.generate_live_report(predictions, args.output)

    # Save predictions
    save_json({"predictions": predictions}, f"{args.output}/live_prediction.json")

    logger.info(f"\nGenerated {len(predictions)} predictions")
    logger.info(f"Results saved to {args.output}/")

def cmd_backtest(args):
    """Run historical backtest"""
    backtester = Backtester()
    result = backtester.run_backtest(num_games=args.games, output_dir=args.output)

    if not result:
        logger.error("Backtest failed")
        return

    # Optionally optimize weights
    if args.optimize:
        logger.info("\n" + "="*60)
        logger.info("WEIGHT OPTIMIZATION")
        logger.info("="*60)

        optimizer = WeightOptimizer()
        predictions = result.get("predictions", [])

        if args.optimize_method == "grid_search":
            optimization_result = optimizer.grid_search(predictions)
        else:
            optimization_result = optimizer.bayesian_search(predictions, n_trials=100)

        save_json(optimization_result, f"{args.output}/optimization_result.json")

        logger.info(f"\nOriginal Accuracy: {optimization_result['original_accuracy']:.1%}")
        logger.info(f"Optimized Accuracy: {optimization_result['optimized_accuracy']:.1%}")
        logger.info(f"Improvement: {optimization_result['improvement']:.1%}")
        logger.info(f"\nOptimized Weights: {optimization_result['optimized_weights']}")

def cmd_optimize(args):
    """Optimize model weights"""
    logger.info("Loading predictions...")
    predictions = load_json(args.predictions).get("predictions", [])

    if not predictions:
        logger.error("No predictions found in file")
        return

    logger.info(f"Loaded {len(predictions)} predictions")

    optimizer = WeightOptimizer()

    if args.method == "grid_search":
        result = optimizer.grid_search(predictions)
    else:
        result = optimizer.bayesian_search(predictions, n_trials=100)

    Path(args.output).mkdir(parents=True, exist_ok=True)
    save_json(result, f"{args.output}/optimization_result.json")

    logger.info(f"\nOriginal Accuracy: {result['original_accuracy']:.1%}")
    logger.info(f"Optimized Accuracy: {result['optimized_accuracy']:.1%}")
    logger.info(f"Improvement: {result['improvement']:.1%}")
    logger.info(f"\nOptimized Weights:\n{result['optimized_weights']}")

def cmd_pipeline(args):
    """Run complete pipeline"""
    logger.info("Starting complete pipeline...")

    # Step 1: Backtest
    logger.info("\n" + "="*60)
    logger.info("STEP 1: BACKTEST")
    logger.info("="*60)

    backtester = Backtester()
    backtest_result = backtester.run_backtest(num_games=args.games, output_dir=args.output)

    if not backtest_result:
        logger.error("Backtest failed")
        return

    predictions = backtest_result.get("predictions", [])

    # Step 2: Optimize
    logger.info("\n" + "="*60)
    logger.info("STEP 2: WEIGHT OPTIMIZATION")
    logger.info("="*60)

    optimizer = WeightOptimizer()
    optimization_result = optimizer.grid_search(predictions)

    save_json(optimization_result, f"{args.output}/optimization_result.json")

    logger.info(f"Improvement: {optimization_result['improvement']:.1%}")

    # Step 3: Generate comprehensive report
    logger.info("\n" + "="*60)
    logger.info("STEP 3: GENERATING REPORTS")
    logger.info("="*60)

    reporter = Reporter()

    # P&L simulation
    pnl_result = reporter.generate_pnl_simulation(predictions, args.output)
    save_json(pnl_result, f"{args.output}/pnl_summary.json")

    # Calibration plot
    reporter.generate_calibration_plot(predictions, f"{args.output}/calibration_curve.png")

    # Factor analysis
    reporter.generate_factor_analysis(predictions, args.output)

    logger.info("\n" + "="*60)
    logger.info("PIPELINE COMPLETE")
    logger.info("="*60)

    logger.info(f"\nKey Results:")
    logger.info(f"- Backtest Accuracy: {backtest_result['metrics'].get('overall_accuracy', 0):.1%}")
    logger.info(f"- Optimized Accuracy: {optimization_result['optimized_accuracy']:.1%}")
    logger.info(f"- P&L ROI: {pnl_result['summary']['roi_percent']:.1%}")
    logger.info(f"\nAll results saved to: {args.output}/")

if __name__ == "__main__":
    main()
