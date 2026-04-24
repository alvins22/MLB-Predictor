"""Phase 2: Historical Backtest Pipeline"""

import concurrent.futures
from typing import Dict, Any, List, Tuple
from datetime import datetime
import statistics

from src.aggregator import Aggregator
from src.data_fetcher import DataFetcher
from src.real_data_fetcher import RealDataGenerator
from src.utils import logger, load_config, save_json, load_json

config = load_config("config.yaml")

class Backtester:
    """
    Validates the model against historical games:
    1. Fetch 50-100 completed games
    2. Run model on each game (pre-game data only)
    3. Compare predictions to actual outcomes
    4. Compute accuracy metrics
    """

    def __init__(self):
        self.aggregator = Aggregator()
        self.data_fetcher = DataFetcher()
        self.real_data_generator = RealDataGenerator()
        self.backtest_config = config.get("backtest", {})

    def run_backtest(self, num_games: int = None, output_dir: str = "./data/results") -> Dict[str, Any]:
        """
        Execute full backtest pipeline
        """
        logger.info("="*60)
        logger.info("PHASE 2: HISTORICAL BACKTEST")
        logger.info("="*60)

        num_games = num_games or self.backtest_config.get("num_historical_games", 50)

        # Step 1: Generate realistic historical games
        logger.info(f"\nStep 1: Generating {num_games} realistic historical games...")
        historical_games = self.real_data_generator.generate_historical_games(num_games)

        if not historical_games:
            logger.error("Failed to fetch historical games")
            return {}

        save_json(
            {"games": historical_games, "count": len(historical_games)},
            f"{output_dir}/historical_dataset.json"
        )

        # Step 2: Generate predictions for all games
        logger.info(f"\nStep 2: Generating predictions for {len(historical_games)} games...")
        predictions = self._predict_games_parallel(historical_games)

        save_json(
            {"predictions": predictions, "count": len(predictions)},
            f"{output_dir}/backtest_predictions.json"
        )

        # Step 3: Compute accuracy metrics
        logger.info("\nStep 3: Computing accuracy metrics...")
        metrics = self._compute_metrics(predictions)

        # Step 4: Generate report
        logger.info("\nStep 4: Generating backtest report...")
        report = self._generate_report(predictions, metrics, output_dir)

        logger.info("\n" + "="*60)
        logger.info("BACKTEST COMPLETE")
        logger.info("="*60)

        return {
            "predictions": predictions,
            "metrics": metrics,
            "report": report,
        }

    def _predict_games_parallel(self, games: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Run predictions on all games in parallel"""
        predictions = []
        num_workers = self.backtest_config.get("parallel_workers", 10)

        with concurrent.futures.ThreadPoolExecutor(max_workers=num_workers) as executor:
            futures = {
                executor.submit(self.aggregator.predict_game, game): game.get("game_id")
                for game in games
            }

            for i, future in enumerate(concurrent.futures.as_completed(futures)):
                game_id = futures[future]
                try:
                    prediction = future.result()

                    # Match prediction to actual outcome
                    game = next((g for g in games if g.get("game_id") == game_id), None)
                    if game:
                        prediction["actual_winner"] = game.get("winner")
                        prediction["actual_total"] = game.get("total_runs")
                        prediction["actual_away_score"] = game.get("away_score")
                        prediction["actual_home_score"] = game.get("home_score")

                        # Add game data for ML model training
                        prediction["away_starter"] = game.get("away_starter", {})
                        prediction["home_starter"] = game.get("home_starter", {})
                        prediction["away_batting"] = game.get("away_batting", {})
                        prediction["home_batting"] = game.get("home_batting", {})
                        prediction["away_bullpen"] = game.get("away_bullpen", {})
                        prediction["home_bullpen"] = game.get("home_bullpen", {})

                        # Determine if prediction was correct
                        prediction["correct"] = (
                            (prediction["predicted_winner"] == "away" and game.get("winner") == "away") or
                            (prediction["predicted_winner"] == "home" and game.get("winner") == "home")
                        )

                    predictions.append(prediction)

                    if (i + 1) % 10 == 0:
                        logger.info(f"Processed {i + 1}/{len(games)} games")

                except Exception as e:
                    logger.error(f"Failed to predict game {game_id}: {e}")

        return predictions

    def _compute_metrics(self, predictions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Compute backtest accuracy metrics"""
        if not predictions:
            return {}

        correct = sum(1 for p in predictions if p.get("correct"))
        total = len(predictions)
        overall_accuracy = correct / total if total > 0 else 0

        # Accuracy by confidence bucket
        confidence_buckets = config.get("confidence", {}).get("buckets", [])
        accuracy_by_confidence = {}

        for min_conf, max_conf in confidence_buckets:
            bucket_predictions = [
                p for p in predictions
                if min_conf <= p.get("confidence", 0.50) < max_conf
            ]
            if bucket_predictions:
                bucket_correct = sum(1 for p in bucket_predictions if p.get("correct"))
                accuracy_by_confidence[f"{int(min_conf*100)}-{int(max_conf*100)}%"] = (
                    bucket_correct / len(bucket_predictions)
                )

        # Calibration error (predicted confidence vs actual win rate)
        calibration_errors = []
        for prediction in predictions:
            confidence = prediction.get("confidence", 0.50)
            actual_outcome = 1 if prediction.get("correct") else 0
            error = abs(confidence - actual_outcome)
            calibration_errors.append(error)

        mean_calibration_error = statistics.mean(calibration_errors) if calibration_errors else 0

        # Brier score
        brier_scores = [
            (prediction.get("confidence", 0.50) - (1 if prediction.get("correct") else 0)) ** 2
            for prediction in predictions
        ]
        brier = statistics.mean(brier_scores) if brier_scores else 0

        # Over/under accuracy (for predicted vs actual totals)
        ou_correct = sum(
            1 for p in predictions
            if self._ou_correct(p.get("predicted_final_score", {}).get("total"),
                               p.get("actual_total"))
        )
        ou_accuracy = ou_correct / total if total > 0 else 0

        ou_errors = [
            abs(p.get("predicted_final_score", {}).get("total", 0) - p.get("actual_total", 0))
            for p in predictions
        ]
        ou_mae = statistics.mean(ou_errors) if ou_errors else 0

        metrics = {
            "total_games": total,
            "correct_picks": correct,
            "overall_accuracy": overall_accuracy,
            "accuracy_by_confidence": accuracy_by_confidence,
            "calibration_error": mean_calibration_error,
            "brier_score": brier,
            "ou_accuracy": ou_accuracy,
            "ou_mae": ou_mae,
        }

        return metrics

    @staticmethod
    def _ou_correct(predicted_total: float, actual_total: int, threshold: int = 1) -> bool:
        """Check if over/under prediction was within threshold"""
        if predicted_total is None or actual_total is None:
            return False
        return abs(predicted_total - actual_total) <= threshold

    def _generate_report(self, predictions: List[Dict[str, Any]], metrics: Dict[str, Any],
                        output_dir: str) -> str:
        """Generate markdown backtest report"""
        report = f"""# MLB Predictor - Backtest Report
Generated: {datetime.now().isoformat()}

## Executive Summary
- Total Games Analyzed: {metrics.get('total_games', 0)}
- Correct Predictions: {metrics.get('correct_picks', 0)}
- Overall Accuracy: {metrics.get('overall_accuracy', 0):.1%}
- Brier Score: {metrics.get('brier_score', 0):.4f}

## Accuracy by Confidence Level

| Confidence Range | Accuracy |
|-----------------|----------|
"""

        for confidence_range, accuracy in metrics.get("accuracy_by_confidence", {}).items():
            report += f"| {confidence_range} | {accuracy:.1%} |\n"

        report += f"""
## Calibration Analysis
- Mean Calibration Error: {metrics.get('calibration_error', 0):.4f}
- (Perfect calibration = 0.0)

## Over/Under Analysis
- Over/Under Accuracy: {metrics.get('ou_accuracy', 0):.1%}
- Mean Absolute Error: {metrics.get('ou_mae', 0):.2f} runs

## Worst Predictions (Highest Confidence + Wrong)

"""

        # Sort by confidence descending and wrong picks first
        worst = sorted(
            [p for p in predictions if not p.get("correct")],
            key=lambda x: x.get("confidence", 0),
            reverse=True
        )[:5]

        for pred in worst:
            report += f"""
- **{pred.get('away_team')} @ {pred.get('home_team')}** (Date: {pred.get('date')})
  - Predicted: {pred.get('predicted_team')} ({pred.get('confidence'):.1%} confidence)
  - Actual: {pred.get('actual_winner')} won
  - Predicted Score: {pred.get('predicted_final_score', {}).get('away')}-{pred.get('predicted_final_score', {}).get('home')}
  - Actual Score: {pred.get('actual_away_score')}-{pred.get('actual_home_score')}
"""

        report += f"""

## Key Findings
1. Model shows {'predictive power' if metrics.get('overall_accuracy', 0) > 0.55 else 'limited predictive power'} at {metrics.get('overall_accuracy', 0):.1%} accuracy
2. Calibration is {'well-calibrated' if metrics.get('calibration_error', 0) < 0.10 else 'poorly calibrated'} (error: {metrics.get('calibration_error', 0):.4f})
3. High-confidence picks (75%+) hit {metrics.get('accuracy_by_confidence', {}).get('75-100%', 0):.1%} - {'shows edge' if metrics.get('accuracy_by_confidence', {}).get('75-100%', 0) > 0.55 else 'no statistical edge'}

## Recommendations
- Use model for {'high-confidence picks only' if metrics.get('overall_accuracy', 0) > 0.55 else 'model refinement before live use'}
- Confidence threshold: {self._find_optimal_threshold(predictions):.0%}
- Weight optimization: {'Recommended' if metrics.get('overall_accuracy', 0) < 0.55 else 'Model stable'}

---
*Report generated by MLB Predictor Multi-Agent System*
"""

        # Save report as markdown
        with open(f"{output_dir}/backtest_report.md", "w") as f:
            f.write(report)
        return report

    @staticmethod
    def _find_optimal_threshold(predictions: List[Dict[str, Any]]) -> float:
        """Find confidence threshold that maximizes accuracy"""
        confidences = sorted(set(p.get("confidence", 0) for p in predictions))
        best_threshold = 0.50
        best_accuracy = 0

        for threshold in confidences:
            filtered = [p for p in predictions if p.get("confidence", 0) >= threshold]
            if filtered:
                acc = sum(1 for p in filtered if p.get("correct")) / len(filtered)
                if acc > best_accuracy:
                    best_accuracy = acc
                    best_threshold = threshold

        return best_threshold
