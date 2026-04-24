"""Phase 1 Aggregator - Combines all 6 agents and produces final prediction"""

import concurrent.futures
from typing import Dict, Any, Tuple
from datetime import datetime

from src.agents import (
    GameStateMonitor, PitcherAnalyzer, LineupAnalyzer,
    BullpenAnalyzer, SituationalContext, SabermetricsAnalyzer
)
from src.data_fetcher import DataFetcher
from src.utils import logger, load_config, save_json

config = load_config("config.yaml")

class Aggregator:
    """
    Orchestrates Phase 1 analysis:
    - Launches 6 agents in parallel
    - Collects their scores
    - Applies weighted model
    - Generates final prediction
    """

    def __init__(self):
        self.weights = config.get("weights", {})
        self.data_fetcher = DataFetcher()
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
        Run all 6 agents in parallel and produce final prediction
        """
        # Train ML models if not already trained
        from src.ml_scorer import ml_scorer

        if not ml_scorer.trained:
            try:
                predictions = load_json("./data/results/backtest_predictions.json").get("predictions", [])
                if predictions:
                    logger.info("Training ML models on backtest data...")
                    ml_scorer.train(predictions)
            except Exception as e:
                logger.warning(f"Could not load backtest data for ML training: {e}")

        logger.info(f"Aggregator: Starting parallel analysis for {game_data.get('away_team')} @ {game_data.get('home_team')}")

        # Run agents in parallel
        agent_results = self._run_agents_parallel(game_data)

        # Score and aggregate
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
                    logger.info(f"Aggregator: {agent_name} complete")
                except Exception as e:
                    logger.error(f"Aggregator: {agent_name} failed - {e}")
                    results[agent_name] = {"away_score": 5.0, "home_score": 5.0}

        return results

    def _aggregate_scores(self, game_data: Dict[str, Any], agent_results: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """
        Apply weights and produce final prediction
        """
        # Map agent names to factor weights
        factor_mapping = {
            "GameStateMonitor": "pitching",
            "PitcherAnalyzer": "pitching",
            "LineupAnalyzer": "batting",
            "BullpenAnalyzer": "bullpen",
            "SituationalContext": "situational",
            "SabermetricsAnalyzer": "advanced",
        }

        # Initialize weighted scores
        away_weighted_score = 0.0
        home_weighted_score = 0.0
        factor_scores = {
            "away": {},
            "home": {},
        }

        # Apply weights
        for agent_name, result in agent_results.items():
            factor = factor_mapping.get(agent_name, "advanced")
            weight = self.weights.get(factor, 0.167)  # Default to equal weight

            away_score = result.get("away_score", 5.0)
            home_score = result.get("home_score", 5.0)

            away_weighted_score += away_score * weight
            home_weighted_score += home_score * weight

            factor_scores["away"][factor] = away_score
            factor_scores["home"][factor] = home_score

        # Normalize to 1-10 scale
        away_weighted_score = max(1.0, min(10.0, away_weighted_score))
        home_weighted_score = max(1.0, min(10.0, home_weighted_score))

        # Convert scores to win probabilities
        away_wp, home_wp = self._score_to_probability(away_weighted_score, home_weighted_score)

        # Predict winner
        predicted_winner = "away" if away_wp > 0.50 else "home"
        predicted_team = game_data.get("away_team") if predicted_winner == "away" else game_data.get("home_team")

        # Key swing factor
        key_factor = max(factor_scores["away"], key=lambda k: abs(factor_scores["away"][k] - 5.0))

        # Predicted final score (stub)
        predicted_away_runs = 4 + int(away_weighted_score - 5)
        predicted_home_runs = 4 + int(home_weighted_score - 5)
        predicted_total = predicted_away_runs + predicted_home_runs

        prediction = {
            "game_id": game_data.get("game_id", "unknown"),
            "date": game_data.get("date", datetime.now().isoformat()),
            "away_team": game_data.get("away_team", ""),
            "home_team": game_data.get("home_team", ""),
            "predicted_winner": predicted_winner,
            "predicted_team": predicted_team,
            "win_probability_away": away_wp,
            "win_probability_home": home_wp,
            "confidence": max(away_wp, home_wp),
            "predicted_final_score": {
                "away": predicted_away_runs,
                "home": predicted_home_runs,
                "total": predicted_total,
            },
            "key_swing_factor": key_factor,
            "upset_risk": "HIGH" if (away_wp < 0.55 and predicted_winner == "home") or (home_wp < 0.55 and predicted_winner == "away") else "LOW",
            "composite_scores": {
                "away": away_weighted_score,
                "home": home_weighted_score,
            },
            "factor_scores": factor_scores,
            "agent_results": agent_results,
        }

        logger.info(f"Aggregator: {predicted_team} predicted to win with {prediction['confidence']:.1%} confidence")
        return prediction

    @staticmethod
    def _score_to_probability(away_score: float, home_score: float) -> Tuple[float, float]:
        """
        Convert 1-10 composite scores to win probabilities
        Assumes normal distribution of scores
        """
        score_diff = away_score - home_score
        # Map score differential to win probability
        # -4 diff = 10% win prob, 0 diff = 50%, +4 diff = 90%

        if score_diff == 0:
            return 0.50, 0.50

        # Sigmoid-like curve
        base_prob = 0.50
        prob_adj = (score_diff / 8.0) * 0.40  # Max ±40% adjustment

        away_wp = base_prob + prob_adj
        home_wp = 1.0 - away_wp

        return away_wp, home_wp

    def predict_live_game(self, date: str = None, game_id: str = None) -> Dict[str, Any]:
        """
        Main entry point: fetch live game(s) and predict
        """
        # Fetch live games
        games = self.data_fetcher.fetch_live_games(date)

        if not games:
            logger.warning("No games found for the specified date")
            return {}

        # Filter by game_id if specified
        if game_id:
            games = [g for g in games if g.get("game_id") == game_id]

        if not games:
            logger.warning(f"Game {game_id} not found")
            return {}

        # Enrich game data
        predictions = []
        for game in games:
            enriched_game = self._enrich_game_data(game)
            prediction = self.predict_game(enriched_game)
            predictions.append(prediction)

        return predictions

    def _enrich_game_data(self, game: Dict[str, Any]) -> Dict[str, Any]:
        """Enrich game data - use existing if available, fetch if needed"""
        away_team = game.get("away_team")
        home_team = game.get("home_team")

        # If game already has complete pre-game data (from backtest), use it
        if (game.get("away_starter") and game.get("away_batting") and
            game.get("away_bullpen") and game.get("home_starter")):
            return {
                **game,
                "current_state": {},  # Will be populated if game is live
                "weather": game.get("weather", self.data_fetcher.fetch_weather(home_team, game.get("date"))),
            }

        # Otherwise fetch data
        away_starter = self.data_fetcher.fetch_pitcher_stats("TBA", away_team)
        home_starter = self.data_fetcher.fetch_pitcher_stats("TBA", home_team)

        away_bullpen = self.data_fetcher.fetch_bullpen_stats(away_team)
        home_bullpen = self.data_fetcher.fetch_bullpen_stats(home_team)

        away_record = self.data_fetcher.fetch_team_records(away_team)
        home_record = self.data_fetcher.fetch_team_records(home_team)

        # Build enriched game data
        enriched = {
            **game,
            "away_starter": away_starter,
            "home_starter": home_starter,
            "away_bullpen": away_bullpen.get("team_bullpen", {}),
            "home_bullpen": home_bullpen.get("team_bullpen", {}),
            "away_record": f"{away_record['overall']['wins']}-{away_record['overall']['losses']}",
            "home_record": f"{home_record['overall']['wins']}-{home_record['overall']['losses']}",
            "park_factor": self.data_fetcher.fetch_park_factor(home_team).get("runs", 1.0),
            "weather": self.data_fetcher.fetch_weather(home_team, game.get("date")),
            "current_state": {},  # Will be populated if game is live
        }

        return enriched
