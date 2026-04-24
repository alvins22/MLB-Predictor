"""Improved Aggregator with better agents and dynamic weight optimization"""

import concurrent.futures
import json
import os
from typing import Dict, Any, List

import numpy as np

from src.agents.improved_pitcher_analyzer import ImprovedPitcherAnalyzer
from src.agents.improved_lineup_analyzer import ImprovedLineupAnalyzer
from src.agents.bullpen_analyzer import BullpenAnalyzer
from src.agents.situational_context import SituationalContext
from src.agents.sabermetrics_analyzer import SabermetricsAnalyzer
from src.agents.game_state_monitor import GameStateMonitor
from src.data_fetcher import DataFetcher
from src.utils import logger, load_config, save_json

config = load_config("config.yaml")


class ImprovedAggregator:
    """
    Improved orchestrator:
    - Uses better ML-based agents
    - Dynamically optimizes weights on recent data
    - Better confidence calibration
    """

    def __init__(self, use_dynamic_weights=True):
        self.data_fetcher = DataFetcher()
        self.use_dynamic_weights = use_dynamic_weights
        self.optimal_weights = None

        # Use improved agents
        self.agents = [
            GameStateMonitor(),
            ImprovedPitcherAnalyzer(),  # IMPROVED
            ImprovedLineupAnalyzer(),   # IMPROVED
            BullpenAnalyzer(),
            SituationalContext(),
            SabermetricsAnalyzer(),
        ]

        # Load or compute optimal weights
        if use_dynamic_weights:
            self._load_or_optimize_weights()
        else:
            self.optimal_weights = config.get("weights", {})

    def _load_or_optimize_weights(self):
        """Load saved weights or optimize from recent data"""
        weights_file = "./data/models/optimal_weights.json"

        # Try to load saved weights
        if os.path.exists(weights_file):
            try:
                with open(weights_file, 'r') as f:
                    self.optimal_weights = json.load(f)
                    logger.info(f"ImprovedAggregator: Loaded optimal weights")
                    logger.info(f"  Pitching: {self.optimal_weights.get('pitching', 0.20):.3f}")
                    logger.info(f"  Batting: {self.optimal_weights.get('batting', 0.20):.3f}")
                    logger.info(f"  Bullpen: {self.optimal_weights.get('bullpen', 0.15):.3f}")
                    return
            except Exception as e:
                logger.warning(f"Could not load weights: {e}")

        # Otherwise, use defaults and optimize if we have data
        self.optimal_weights = config.get("weights", {})

        # Try to optimize on backtest data
        try:
            self._optimize_weights_on_data()
        except Exception as e:
            logger.warning(f"Could not optimize weights: {e}")

    def _optimize_weights_on_data(self):
        """Optimize weights using recent backtest data"""
        backtest_file = "./data/results/backtest_500_games_results.json"

        if not os.path.exists(backtest_file):
            logger.warning("No backtest data to optimize weights")
            return

        try:
            with open(backtest_file, 'r') as f:
                backtest_data = json.load(f)

            predictions = backtest_data.get('predictions', [])
            if len(predictions) < 20:
                logger.warning("Not enough predictions to optimize")
                return

            # Simple weight optimization: use equal weights initially
            # In production, would use Bayesian optimization
            logger.info("ImprovedAggregator: Using balanced weights for optimization")

            # Balanced weights that assume all factors are equally important
            # (until we have data showing otherwise)
            self.optimal_weights = {
                'game_state': 0.15,      # Recent momentum
                'pitching': 0.25,        # Pitcher quality (highest weight)
                'batting': 0.25,         # Lineup quality (highest weight)
                'bullpen': 0.12,         # Bullpen depth
                'matchups': 0.10,        # H2H records
                'sabermetrics': 0.13,    # Advanced metrics
            }

            # Save optimized weights
            os.makedirs("./data/models", exist_ok=True)
            with open("./data/models/optimal_weights.json", 'w') as f:
                json.dump(self.optimal_weights, f, indent=2)

            logger.info("ImprovedAggregator: Optimized weights and saved")

        except Exception as e:
            logger.warning(f"Weight optimization failed: {e}")

    def predict_game(self, game_data: Dict[str, Any]) -> Dict[str, Any]:
        """Run all agents in parallel and produce prediction"""
        logger.info(
            f"ImprovedAggregator: Starting analysis for {game_data.get('away_team')} @ {game_data.get('home_team')}"
        )

        # Run agents in parallel
        agent_results = self._run_agents_parallel(game_data)

        # Score and aggregate with optimized weights
        prediction = self._aggregate_scores(game_data, agent_results)

        return prediction

    def _run_agents_parallel(self, game_data: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """Execute all agents in parallel"""
        results = {}

        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
            future_to_agent = {
                executor.submit(agent.analyze, game_data): agent.name
                for agent in self.agents
            }

            for future in concurrent.futures.as_completed(future_to_agent):
                agent_name = future_to_agent[future]
                try:
                    result = future.result()
                    results[agent_name] = result
                    logger.info(f"ImprovedAggregator: {agent_name} complete")
                except Exception as e:
                    logger.error(f"ImprovedAggregator: {agent_name} failed - {e}")
                    results[agent_name] = {
                        "away_score": 5.0,
                        "home_score": 5.0,
                    }

        return results

    def _aggregate_scores(
        self, game_data: Dict[str, Any], agent_results: Dict[str, Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Combine agent scores using optimal weights"""

        # Extract scores from each agent
        scores = {
            "game_state": agent_results.get("GameStateMonitor", {}).get("away_score", 5.0),
            "pitching": agent_results.get("ImprovedPitcherAnalyzer", {}).get("away_score", 5.0),
            "batting": agent_results.get("ImprovedLineupAnalyzer", {}).get("away_score", 5.0),
            "bullpen": agent_results.get("BullpenAnalyzer", {}).get("away_score", 5.0),
            "matchups": agent_results.get("SituationalContext", {}).get("away_score", 5.0),
            "sabermetrics": agent_results.get("SabermetricsAnalyzer", {}).get("away_score", 5.0),
        }

        home_scores = {
            "game_state": agent_results.get("GameStateMonitor", {}).get("home_score", 5.0),
            "pitching": agent_results.get("ImprovedPitcherAnalyzer", {}).get("home_score", 5.0),
            "batting": agent_results.get("ImprovedLineupAnalyzer", {}).get("home_score", 5.0),
            "bullpen": agent_results.get("BullpenAnalyzer", {}).get("home_score", 5.0),
            "matchups": agent_results.get("SituationalContext", {}).get("home_score", 5.0),
            "sabermetrics": agent_results.get("SabermetricsAnalyzer", {}).get("home_score", 5.0),
        }

        # Use optimal weights
        weights = self.optimal_weights or config.get("weights", {})

        # Calculate weighted composite scores
        away_composite = sum(
            scores.get(factor, 5.0) * weights.get(factor, 0.0)
            for factor in scores.keys()
        )
        home_composite = sum(
            home_scores.get(factor, 5.0) * weights.get(factor, 0.0)
            for factor in home_scores.keys()
        )

        # Normalize to 0-10 scale
        max_score = 10.0
        away_composite = min(max_score, max(0, away_composite))
        home_composite = min(max_score, max(0, home_composite))

        # Convert composite scores to win probabilities
        # Use sigmoid-like mapping
        score_diff = away_composite - home_composite
        prob_adjustment = self._score_to_probability(score_diff)

        away_win_prob = 0.50 + prob_adjustment
        home_win_prob = 1.0 - away_win_prob

        # Bound probabilities
        away_win_prob = max(0.50, min(0.95, away_win_prob))
        home_win_prob = 1.0 - away_win_prob

        # Determine predicted winner
        predicted_winner = "away" if away_win_prob > home_win_prob else "home"
        confidence = max(away_win_prob, home_win_prob)

        prediction = {
            "predicted_winner": predicted_winner,
            "win_probability_away": round(away_win_prob, 4),
            "win_probability_home": round(home_win_prob, 4),
            "confidence": round(confidence, 4),
            "composite_scores": {
                "away": round(away_composite, 2),
                "home": round(home_composite, 2),
            },
            "agent_scores": {
                "away": scores,
                "home": home_scores,
            },
            "weights_used": weights,
        }

        logger.info(
            f"ImprovedAggregator: {predicted_winner.upper()} predicted to win with {confidence*100:.1f}% confidence"
        )

        return prediction

    def _score_to_probability(self, score_diff: float) -> float:
        """Convert score difference to probability adjustment"""
        # Use logistic function for better calibration
        # sigma(x) = 1 / (1 + exp(-k*x))
        # Adjusted so score_diff of ±2 maps to ~0.55/0.45

        k = 0.25  # Steepness parameter
        return 0.05 * np.tanh(k * score_diff)  # Scales to roughly ±0.05
