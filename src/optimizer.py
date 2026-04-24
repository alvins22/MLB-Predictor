"""Weight Optimization - Grid Search and Bayesian Optimization"""

import itertools
from typing import Dict, Any, List, Tuple
import numpy as np

from src.aggregator import Aggregator
from src.utils import logger, load_config, save_json

config = load_config("config.yaml")

class WeightOptimizer:
    """
    Optimizes factor weights to maximize backtest accuracy
    Supports grid search and Bayesian optimization
    """

    def __init__(self):
        self.original_weights = config.get("weights", {})

    def grid_search(self, predictions: List[Dict[str, Any]],
                   step: float = 0.05, max_iterations: int = 10000) -> Dict[str, Any]:
        """
        Grid search over weight combinations
        Finds weights that maximize accuracy on historical games
        """
        logger.info("Starting grid search optimization...")

        factors = ["pitching", "batting", "bullpen", "matchups", "situational", "advanced"]
        weight_options = np.arange(0.05, 0.45, step)

        best_accuracy = 0
        best_weights = self.original_weights.copy()
        iterations = 0

        # Generate all valid weight combinations (must sum to 1.0)
        for weight_combo in itertools.product(weight_options, repeat=len(factors)):
            if abs(sum(weight_combo) - 1.0) > 0.01:
                continue

            iterations += 1
            if iterations > max_iterations:
                logger.info(f"Reached max iterations ({max_iterations})")
                break

            weights = {factor: weight for factor, weight in zip(factors, weight_combo)}

            # Evaluate this weight combination
            accuracy = self._evaluate_weights(weights, predictions)

            if accuracy > best_accuracy:
                best_accuracy = accuracy
                best_weights = weights
                logger.info(f"New best weights: {best_weights}, accuracy: {accuracy:.1%}")

        logger.info(f"Grid search complete. Tested {iterations} combinations.")

        return {
            "method": "grid_search",
            "original_accuracy": self._evaluate_weights(self.original_weights, predictions),
            "optimized_accuracy": best_accuracy,
            "original_weights": self.original_weights,
            "optimized_weights": best_weights,
            "improvement": best_accuracy - self._evaluate_weights(self.original_weights, predictions),
            "iterations": iterations,
        }

    def bayesian_search(self, predictions: List[Dict[str, Any]],
                       n_trials: int = 100) -> Dict[str, Any]:
        """
        Bayesian optimization for weights (using optuna library)
        More efficient than grid search for high-dimensional spaces
        """
        try:
            import optuna
        except ImportError:
            logger.warning("optuna not installed, falling back to grid search")
            return self.grid_search(predictions)

        logger.info("Starting Bayesian optimization...")

        def objective(trial):
            """Objective function to maximize"""
            factors = ["pitching", "batting", "bullpen", "matchups", "situational", "advanced"]
            weights = {}

            # Sample weights
            sampled_weights = [trial.suggest_float(f"{factor}_weight", 0.05, 0.40) for factor in factors]

            # Normalize to sum to 1.0
            total = sum(sampled_weights)
            normalized_weights = {factor: w / total for factor, w in zip(factors, sampled_weights)}

            accuracy = self._evaluate_weights(normalized_weights, predictions)
            return accuracy

        study = optuna.create_study(direction="maximize")
        study.optimize(objective, n_trials=n_trials)

        best_trial = study.best_trial
        factors = ["pitching", "batting", "bullpen", "matchups", "situational", "advanced"]
        best_weights_raw = [best_trial.params[f"{factor}_weight"] for factor in factors]
        total = sum(best_weights_raw)
        best_weights = {factor: w / total for factor, w in zip(factors, best_weights_raw)}

        original_accuracy = self._evaluate_weights(self.original_weights, predictions)
        best_accuracy = best_trial.value

        logger.info(f"Bayesian optimization complete. Best accuracy: {best_accuracy:.1%}")

        return {
            "method": "bayesian",
            "original_accuracy": original_accuracy,
            "optimized_accuracy": best_accuracy,
            "original_weights": self.original_weights,
            "optimized_weights": best_weights,
            "improvement": best_accuracy - original_accuracy,
            "iterations": n_trials,
        }

    def _evaluate_weights(self, weights: Dict[str, float], predictions: List[Dict[str, Any]]) -> float:
        """
        Re-score all predictions with given weights and compute accuracy
        """
        correct = 0

        for prediction in predictions:
            factor_scores = prediction.get("factor_scores", {})

            # Recompute composite score with new weights
            away_weighted = 0
            home_weighted = 0

            for factor, weight in weights.items():
                away_score = factor_scores.get("away", {}).get(factor, 5.0)
                home_score = factor_scores.get("home", {}).get(factor, 5.0)

                away_weighted += away_score * weight
                home_weighted += home_score * weight

            # Determine winner
            new_predicted_winner = "away" if away_weighted > home_weighted else "home"

            if new_predicted_winner == prediction.get("actual_winner"):
                correct += 1

        accuracy = correct / len(predictions) if predictions else 0
        return accuracy
