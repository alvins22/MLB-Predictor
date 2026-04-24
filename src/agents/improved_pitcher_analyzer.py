"""Improved Pitcher Analyzer - ML-based scoring instead of rule-based"""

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


class ImprovedPitcherAnalyzer(BaseAgent):
    """
    ML-based pitcher scoring:
    - Train Random Forest on historical pitcher stats vs wins
    - Learn non-linear relationships (e.g., high K/9 isn't always better)
    - Account for era, fip, velocity, control, etc.
    """

    def __init__(self):
        super().__init__("ImprovedPitcherAnalyzer")
        self.model = None
        self.scaler = None
        self.trained = False
        self._load_or_train_model()

    def _load_or_train_model(self):
        """Try to load model, fall back to training"""
        model_path = "./data/models/pitcher_scorer.pkl"

        if os.path.exists(model_path) and SKLEARN_AVAILABLE:
            try:
                import pickle
                with open(model_path, 'rb') as f:
                    data = pickle.load(f)
                    self.model = data.get('model')
                    self.scaler = data.get('scaler')
                    self.trained = True
                    logger.info("ImprovedPitcherAnalyzer: Loaded pre-trained model")
                    return
            except Exception as e:
                logger.warning(f"Could not load model: {e}")

        if SKLEARN_AVAILABLE:
            logger.info("ImprovedPitcherAnalyzer: Training model from backtest data...")
            self._train_model()

    def _train_model(self):
        """Train model on backtest predictions"""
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
            X = []  # Features: pitcher stats
            y = []  # Labels: whether pitcher's team won

            for pred in predictions:
                # Skip if missing data
                if not pred.get('away_starter') or not pred.get('home_starter'):
                    continue

                # Away pitcher features
                away_pitcher = pred['away_starter']
                away_features = [
                    away_pitcher.get('era', 4.0),
                    away_pitcher.get('fip', 4.0),
                    away_pitcher.get('xfip', 4.0),
                    away_pitcher.get('whip', 1.2),
                    away_pitcher.get('k9', 8.5),
                    away_pitcher.get('last5_era', 4.0),
                    away_pitcher.get('gb_pct', 45),
                ]
                X.append(away_features)
                y.append(1 if pred['actual_winner'] == 'away' else 0)

                # Home pitcher features
                home_pitcher = pred['home_starter']
                home_features = [
                    home_pitcher.get('era', 4.0),
                    home_pitcher.get('fip', 4.0),
                    home_pitcher.get('xfip', 4.0),
                    home_pitcher.get('whip', 1.2),
                    home_pitcher.get('k9', 8.5),
                    home_pitcher.get('last5_era', 4.0),
                    home_pitcher.get('gb_pct', 45),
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
            with open("./data/models/pitcher_scorer.pkl", 'wb') as f:
                pickle.dump({'model': self.model, 'scaler': self.scaler}, f)

            logger.info(f"ImprovedPitcherAnalyzer: Trained on {len(X)} pitcher samples")

        except Exception as e:
            logger.warning(f"ImprovedPitcherAnalyzer: Training failed: {e}")

    def analyze(self, game_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze both starting pitchers using ML"""
        logger.info(f"{self.name}: Analyzing pitchers")

        away_starter = game_data.get("away_starter", {})
        home_starter = game_data.get("home_starter", {})

        away_score = self._score_pitcher(away_starter)
        home_score = self._score_pitcher(home_starter)

        result = {
            "name": self.name,
            "away_score": away_score,
            "home_score": home_score,
            "details": {
                "away_pitcher": {
                    "name": away_starter.get("name", "Unknown"),
                    "2026_era": away_starter.get("era", 4.50),
                    "fip": away_starter.get("fip", 4.50),
                    "xfip": away_starter.get("xfip", 4.50),
                    "whip": away_starter.get("whip", 1.25),
                    "k9": away_starter.get("k9", 8.5),
                    "last5_era": away_starter.get("last5_era", 4.00),
                },
                "home_pitcher": {
                    "name": home_starter.get("name", "Unknown"),
                    "2026_era": home_starter.get("era", 4.50),
                    "fip": home_starter.get("fip", 4.50),
                    "xfip": home_starter.get("xfip", 4.50),
                    "whip": home_starter.get("whip", 1.25),
                    "k9": home_starter.get("k9", 8.5),
                    "last5_era": home_starter.get("last5_era", 4.00),
                }
            }
        }

        logger.info(f"{self.name}: Away pitcher {away_score:.1f}, Home pitcher {home_score:.1f}")
        return result

    def _score_pitcher(self, pitcher_data: Dict[str, Any]) -> float:
        """Score a pitcher using ML model"""

        # Build features
        features = [
            pitcher_data.get('era', 4.0),
            pitcher_data.get('fip', 4.0),
            pitcher_data.get('xfip', 4.0),
            pitcher_data.get('whip', 1.2),
            pitcher_data.get('k9', 8.5),
            pitcher_data.get('last5_era', 4.0),
            pitcher_data.get('gb_pct', 45),
        ]

        # Use ML model if available
        if self.trained and self.model and self.scaler:
            try:
                import numpy as np
                X_scaled = self.scaler.transform([features])
                win_prob = self.model.predict(X_scaled)[0]
                # Convert win probability (0-1) to score (1-10)
                score = max(1.0, min(10.0, (win_prob * 10)))
                return score
            except Exception as e:
                logger.debug(f"ML prediction failed: {e}")

        # Fallback: Improved rule-based scoring
        # Better than original: combines multiple factors
        era = pitcher_data.get('era', 4.50)
        fip = pitcher_data.get('fip', 4.50)
        k9 = pitcher_data.get('k9', 8.5)
        whip = pitcher_data.get('whip', 1.25)

        # Weighted combination instead of single metric
        score = 5.0  # Baseline

        # ERA component (0-2 points)
        if era < 2.50:
            score += 2.0
        elif era < 3.00:
            score += 1.5
        elif era < 3.50:
            score += 1.0
        elif era > 4.50:
            score -= 0.5

        # FIP adjustment (expected ERA, accounts for luck)
        if fip < era - 0.3:
            score += 0.5  # Pitcher underperforming expectations
        elif fip > era + 0.3:
            score -= 0.5  # Pitcher overperforming (likely to regress)

        # K/9 (strikeout rate) component (0-1.5 points)
        if k9 > 10.0:
            score += 1.0
        elif k9 > 9.0:
            score += 0.5
        elif k9 < 7.0:
            score -= 0.5

        # WHIP (walks+hits/IP) component (0-1.5 points)
        if whip < 1.0:
            score += 1.0
        elif whip < 1.15:
            score += 0.5
        elif whip > 1.35:
            score -= 0.5

        return max(1.0, min(10.0, score))
