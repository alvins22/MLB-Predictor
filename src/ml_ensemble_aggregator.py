"""ML + Ensemble Aggregator - Uses trained model + agent consensus"""

import concurrent.futures
from typing import Dict, Any
import numpy as np

from src.agents.ml_game_predictor import MLGamePredictor
from src.agents.pitcher_analyzer import PitcherAnalyzer
from src.agents.lineup_analyzer import LineupAnalyzer
from src.agents.bullpen_analyzer import BullpenAnalyzer
from src.agents.situational_context import SituationalContext
from src.agents.sabermetrics_analyzer import SabermetricsAnalyzer
from src.agents.game_state_monitor import GameStateMonitor
from src.utils import logger, load_config

config = load_config("config.yaml")


class MLEnsembleAggregator:
    """
    Hybrid approach:
    - ML model is primary predictor (63%+ accuracy)
    - Traditional agents provide secondary validation
    - Ensemble voting for final prediction
    """

    def __init__(self):
        self.ml_predictor = MLGamePredictor()

        # Traditional agents for validation
        self.agents = [
            GameStateMonitor(),
            PitcherAnalyzer(),
            LineupAnalyzer(),
            BullpenAnalyzer(),
            SituationalContext(),
            SabermetricsAnalyzer(),
        ]

    def predict_game(self, game_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Predict using:
        1. ML model (primary, 63% accurate)
        2. Agent consensus (validation)
        3. Ensemble voting (final prediction)
        """
        logger.info(
            f"MLEnsembleAggregator: Predicting {game_data.get('away_team')} @ {game_data.get('home_team')}"
        )

        # 1. Get ML prediction (most reliable)
        ml_result = self.ml_predictor.analyze(game_data)
        ml_away_prob = ml_result.get('away_win_prob', 0.50)

        logger.info(f"MLEnsembleAggregator: ML model predicts away {ml_away_prob*100:.1f}%")

        # 2. Get agent predictions for consensus
        agent_results = self._run_agents_parallel(game_data)

        # 3. Combine: 70% weight to ML, 30% to agents
        away_score = ml_away_prob * 10.0 * 0.70  # ML component
        home_score = (1.0 - ml_away_prob) * 10.0 * 0.70

        # Add agent consensus
        agent_away_score = np.mean([
            agent_results.get("GameStateMonitor", {}).get("away_score", 5.0),
            agent_results.get("PitcherAnalyzer", {}).get("away_score", 5.0),
            agent_results.get("LineupAnalyzer", {}).get("away_score", 5.0),
            agent_results.get("BullpenAnalyzer", {}).get("away_score", 5.0),
            agent_results.get("SituationalContext", {}).get("away_score", 5.0),
            agent_results.get("SabermetricsAnalyzer", {}).get("away_score", 5.0),
        ])

        agent_home_score = np.mean([
            agent_results.get("GameStateMonitor", {}).get("home_score", 5.0),
            agent_results.get("PitcherAnalyzer", {}).get("home_score", 5.0),
            agent_results.get("LineupAnalyzer", {}).get("home_score", 5.0),
            agent_results.get("BullpenAnalyzer", {}).get("home_score", 5.0),
            agent_results.get("SituationalContext", {}).get("home_score", 5.0),
            agent_results.get("SabermetricsAnalyzer", {}).get("home_score", 5.0),
        ])

        away_score += agent_away_score * 0.30
        home_score += agent_home_score * 0.30

        # Normalize to 0-10
        max_score = 10.0
        away_score = min(max_score, max(1.0, away_score))
        home_score = min(max_score, max(1.0, home_score))

        # Calculate final probabilities
        total = away_score + home_score
        away_win_prob = away_score / total if total > 0 else 0.50
        home_win_prob = home_score / total if total > 0 else 0.50

        # Predicted winner
        predicted_winner = "away" if away_win_prob > home_win_prob else "home"
        confidence = max(away_win_prob, home_win_prob)

        prediction = {
            "predicted_winner": predicted_winner,
            "win_probability_away": round(away_win_prob, 4),
            "win_probability_home": round(home_win_prob, 4),
            "confidence": round(confidence, 4),
            "ml_probability": round(ml_away_prob, 4),
            "composite_scores": {
                "away": round(away_score, 2),
                "home": round(home_score, 2),
            },
        }

        logger.info(
            f"MLEnsembleAggregator: {predicted_winner.upper()} ({confidence*100:.1f}% confidence)"
        )

        return prediction

    def _run_agents_parallel(self, game_data: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """Run all traditional agents in parallel"""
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
                    logger.info(f"MLEnsembleAggregator: {agent_name} complete")
                except Exception as e:
                    logger.error(f"MLEnsembleAggregator: {agent_name} failed - {e}")
                    results[agent_name] = {
                        "away_score": 5.0,
                        "home_score": 5.0,
                    }

        return results
