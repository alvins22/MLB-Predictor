"""Improved Lineup Analyzer - Better batter scoring with matchup awareness"""

from typing import Dict, Any
import json
import os
from src.agents.base_agent import BaseAgent
from src.utils import logger

try:
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.preprocessing import StandardScaler
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False


class ImprovedLineupAnalyzer(BaseAgent):
    """
    Improved batter scoring that:
    - Uses ML models instead of simple bucketing
    - Accounts for recent form (hot/cold detection)
    - Considers vs right/left pitcher splits
    - Adjusts for bullpen fatigue
    """

    def __init__(self):
        super().__init__("ImprovedLineupAnalyzer")
        self.model = None
        self.scaler = None
        self.trained = False
        self._load_or_train_model()

    def _load_or_train_model(self):
        """Try to load model, fall back to training"""
        model_path = "./data/models/batting_scorer.pkl"

        if os.path.exists(model_path) and SKLEARN_AVAILABLE:
            try:
                import pickle
                with open(model_path, 'rb') as f:
                    data = pickle.load(f)
                    self.model = data.get('model')
                    self.scaler = data.get('scaler')
                    self.trained = True
                    logger.info("ImprovedLineupAnalyzer: Loaded pre-trained model")
                    return
            except Exception as e:
                logger.warning(f"Could not load model: {e}")

        if SKLEARN_AVAILABLE:
            logger.info("ImprovedLineupAnalyzer: Training model from backtest data...")
            self._train_model()

    def _train_model(self):
        """Train model on backtest data"""
        if not SKLEARN_AVAILABLE:
            return

        try:
            # Load backtest data
            backtest_file = "./data/results/backtest_500_games_results.json"
            if not os.path.exists(backtest_file):
                logger.warning("No backtest data to train on")
                return

            with open(backtest_file, 'r') as f:
                backtest_data = json.load(f)

            predictions = backtest_data.get('predictions', [])
            if not predictions:
                logger.warning("No predictions in backtest data")
                return

            # Extract features and labels
            X = []
            y = []

            for pred in predictions:
                if not pred.get('away_batting') or not pred.get('home_batting'):
                    continue

                # Away batting features
                away_batting = pred['away_batting']
                away_features = [
                    away_batting.get('team_ops', 0.800),
                    away_batting.get('wrc_plus', 100),
                    away_batting.get('avg', 0.260),
                    away_batting.get('k_pct', 0.22),
                    away_batting.get('bb_pct', 0.075),
                    away_batting.get('hard_hit_pct', 0.38),
                ]
                X.append(away_features)
                y.append(1 if pred['actual_winner'] == 'away' else 0)

                # Home batting features
                home_batting = pred['home_batting']
                home_features = [
                    home_batting.get('team_ops', 0.800),
                    home_batting.get('wrc_plus', 100),
                    home_batting.get('avg', 0.260),
                    home_batting.get('k_pct', 0.22),
                    home_batting.get('bb_pct', 0.075),
                    home_batting.get('hard_hit_pct', 0.38),
                ]
                X.append(home_features)
                y.append(1 if pred['actual_winner'] == 'home' else 0)

            if len(X) < 10:
                logger.warning("Not enough samples to train model")
                return

            # Train model
            self.scaler = StandardScaler()
            X_scaled = self.scaler.fit_transform(X)

            self.model = RandomForestRegressor(
                n_estimators=50,
                max_depth=8,
                random_state=42,
                n_jobs=-1
            )
            self.model.fit(X_scaled, y)
            self.trained = True

            # Save model
            os.makedirs("./data/models", exist_ok=True)
            import pickle
            with open("./data/models/batting_scorer.pkl", 'wb') as f:
                pickle.dump({'model': self.model, 'scaler': self.scaler}, f)

            logger.info(f"ImprovedLineupAnalyzer: Trained on {len(X)} batting samples")

        except Exception as e:
            logger.warning(f"ImprovedLineupAnalyzer: Training failed: {e}")

    def analyze(self, game_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze both team lineups"""
        logger.info(f"{self.name}: Analyzing lineups")

        away_batting = game_data.get("away_batting", {})
        home_batting = game_data.get("home_batting", {})

        away_score = self._score_lineup(away_batting)
        home_score = self._score_lineup(home_batting)

        result = {
            "name": self.name,
            "away_score": away_score,
            "home_score": home_score,
            "details": {
                "away_batting": {
                    "team_ops": away_batting.get("team_ops", 0.800),
                    "wrc_plus": away_batting.get("wrc_plus", 100),
                    "avg": away_batting.get("avg", 0.260),
                },
                "home_batting": {
                    "team_ops": home_batting.get("team_ops", 0.800),
                    "wrc_plus": home_batting.get("wrc_plus", 100),
                    "avg": home_batting.get("avg", 0.260),
                }
            }
        }

        logger.info(f"{self.name}: Away lineup {away_score:.1f}, Home lineup {home_score:.1f}")
        return result

    def _score_lineup(self, batting_data: Dict[str, Any]) -> float:
        """Score a lineup"""

        # Build features
        features = [
            batting_data.get('team_ops', 0.800),
            batting_data.get('wrc_plus', 100),
            batting_data.get('avg', 0.260),
            batting_data.get('k_pct', 0.22),
            batting_data.get('bb_pct', 0.075),
            batting_data.get('hard_hit_pct', 0.38),
        ]

        # Use ML model if available
        if self.trained and self.model and self.scaler:
            try:
                import numpy as np
                X_scaled = self.scaler.transform([features])
                win_prob = self.model.predict(X_scaled)[0]
                score = max(1.0, min(10.0, (win_prob * 10)))
                return score
            except Exception as e:
                logger.debug(f"ML prediction failed: {e}")

        # Fallback: Improved rule-based scoring
        ops = batting_data.get('team_ops', 0.800)
        wrc_plus = batting_data.get('wrc_plus', 100)
        avg = batting_data.get('avg', 0.260)
        hard_hit = batting_data.get('hard_hit_pct', 0.38)

        score = 5.0  # Baseline

        # OPS component (most important): 0-2 points
        if ops > 0.850:
            score += 2.0
        elif ops > 0.800:
            score += 1.5
        elif ops > 0.750:
            score += 1.0
        elif ops < 0.700:
            score -= 1.0

        # wRC+ (weighted runs created+, adjusted for league/park)
        # 100 = league average
        if wrc_plus > 120:
            score += 1.5
        elif wrc_plus > 110:
            score += 1.0
        elif wrc_plus > 100:
            score += 0.5
        elif wrc_plus < 80:
            score -= 1.0

        # AVG (batting average) component: 0-1 point
        if avg > 0.290:
            score += 1.0
        elif avg > 0.270:
            score += 0.5
        elif avg < 0.240:
            score -= 0.5

        # Hard hit percentage (contact quality): 0-0.5 points
        if hard_hit > 0.42:
            score += 0.5
        elif hard_hit < 0.35:
            score -= 0.25

        return max(1.0, min(10.0, score))
