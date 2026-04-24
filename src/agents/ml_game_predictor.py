"""ML-based game predictor using trained model"""

from typing import Dict, Any
import os
import pickle
import numpy as np
from src.agents.base_agent import BaseAgent
from src.utils import logger


class MLGamePredictor(BaseAgent):
    """Uses trained ML model to predict game outcomes"""

    def __init__(self):
        super().__init__("MLGamePredictor")
        self.model = None
        self.scaler = None
        self.loaded = False
        self._load_model()

    def _load_model(self):
        """Load trained model"""
        model_path = "./data/models/best_model_final.pkl"

        if os.path.exists(model_path):
            try:
                with open(model_path, 'rb') as f:
                    data = pickle.load(f)
                    self.model = data.get('model')
                    self.scaler = data.get('scaler')
                    self.loaded = True
                    logger.info("MLGamePredictor: Loaded trained ML model")
            except Exception as e:
                logger.warning(f"MLGamePredictor: Could not load model: {e}")

    def analyze(self, game_data: Dict[str, Any]) -> Dict[str, Any]:
        """Predict game using ML model"""
        logger.info(f"{self.name}: Predicting with ML model")

        if not self.loaded or not self.model or not self.scaler:
            logger.warning(f"{self.name}: Model not loaded, returning neutral")
            return {
                "name": self.name,
                "away_score": 5.0,
                "home_score": 5.0,
            }

        try:
            # Build features from game data
            features = self._extract_features(game_data)

            if features is None:
                return {
                    "name": self.name,
                    "away_score": 5.0,
                    "home_score": 5.0,
                }

            # Scale and predict
            features_scaled = self.scaler.transform([features])
            away_win_prob = self.model.predict_proba(features_scaled)[0][1]

            # Convert probability to scores (0-10)
            # If away has 60% win prob, score should be 6.0
            away_score = away_win_prob * 10.0
            home_score = (1.0 - away_win_prob) * 10.0

            result = {
                "name": self.name,
                "away_score": away_score,
                "home_score": home_score,
                "away_win_prob": away_win_prob,
            }

            logger.info(f"{self.name}: Away win prob {away_win_prob*100:.1f}%")
            return result

        except Exception as e:
            logger.error(f"{self.name}: Prediction failed: {e}")
            return {
                "name": self.name,
                "away_score": 5.0,
                "home_score": 5.0,
            }

    def _extract_features(self, game_data: Dict[str, Any]) -> np.ndarray:
        """Extract 20 features from game data"""
        try:
            away_pitcher = game_data.get('away_starter', {})
            home_pitcher = game_data.get('home_starter', {})
            away_batting = game_data.get('away_batting', {})
            home_batting = game_data.get('home_batting', {})

            features = [
                # Away pitcher (5 features)
                away_pitcher.get('era', 4.0),
                away_pitcher.get('fip', 4.0),
                away_pitcher.get('whip', 1.2),
                away_pitcher.get('k9', 8.5),
                away_pitcher.get('bb9', 3.0),

                # Home pitcher (5 features)
                home_pitcher.get('era', 4.0),
                home_pitcher.get('fip', 4.0),
                home_pitcher.get('whip', 1.2),
                home_pitcher.get('k9', 8.5),
                home_pitcher.get('bb9', 3.0),

                # Away batting (4 features)
                away_batting.get('team_ops', 0.800),
                away_batting.get('wrc_plus', 100),
                away_batting.get('avg', 0.260),
                away_batting.get('hard_hit_pct', 0.38),

                # Home batting (4 features)
                home_batting.get('team_ops', 0.800),
                home_batting.get('wrc_plus', 100),
                home_batting.get('avg', 0.260),
                home_batting.get('hard_hit_pct', 0.38),

                # Team strength (2 features)
                0.50,  # Away team strength (default)
                0.50,  # Home team strength (default)
            ]

            return np.array(features)

        except Exception as e:
            logger.error(f"{self.name}: Feature extraction failed: {e}")
            return None
