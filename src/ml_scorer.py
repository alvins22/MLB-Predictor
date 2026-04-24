import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from src.utils import load_json, save_json, logger

class MLScorer:
    """ML-based factor scoring using XGBoost"""

    def __init__(self):
        self.pitcher_model = None
        self.batting_model = None
        self.bullpen_model = None
        self.trained = False

    def train(self, predictions):
        """Train models on backtest predictions"""
        logger.info("Training ML models on backtest data...")

        pitcher_X, pitcher_y = [], []
        batting_X, batting_y = [], []
        bullpen_X, bullpen_y = [], []

        for pred in predictions:
            # Ground truth
            away_won = 1 if pred['actual_winner'] == 'away' else 0
            home_won = 1 if pred['actual_winner'] == 'home' else 0

            # PITCHER: Extract features
            away_starter = pred.get('away_starter', {})
            home_starter = pred.get('home_starter', {})

            if away_starter:
                pitcher_features = [
                    away_starter.get('era', 4.0),
                    away_starter.get('fip', 4.0),
                    away_starter.get('xfip', 4.0),
                    away_starter.get('whip', 1.2),
                    away_starter.get('k9', 9.0),
                    away_starter.get('bb9', 2.8),
                    away_starter.get('last5_era', 4.0),
                    away_starter.get('gb_pct', 0.48),
                ]
                pitcher_X.append(pitcher_features)
                pitcher_y.append(away_won)

            if home_starter:
                pitcher_features = [
                    home_starter.get('era', 4.0),
                    home_starter.get('fip', 4.0),
                    home_starter.get('xfip', 4.0),
                    home_starter.get('whip', 1.2),
                    home_starter.get('k9', 9.0),
                    home_starter.get('bb9', 2.8),
                    home_starter.get('last5_era', 4.0),
                    home_starter.get('gb_pct', 0.48),
                ]
                pitcher_X.append(pitcher_features)
                pitcher_y.append(home_won)

            # BATTING: Extract features
            away_batting = pred.get('away_batting', {})
            home_batting = pred.get('home_batting', {})

            if away_batting:
                batting_features = [
                    away_batting.get('team_ops', 0.75),
                    away_batting.get('avg', 0.265),
                    away_batting.get('wrc_plus', 100),
                    away_batting.get('k_pct', 0.20),
                    away_batting.get('bb_pct', 0.08),
                    away_batting.get('hard_hit_pct', 0.40),
                ]
                batting_X.append(batting_features)
                batting_y.append(away_won)

            if home_batting:
                batting_features = [
                    home_batting.get('team_ops', 0.75),
                    home_batting.get('avg', 0.265),
                    home_batting.get('wrc_plus', 100),
                    home_batting.get('k_pct', 0.20),
                    home_batting.get('bb_pct', 0.08),
                    home_batting.get('hard_hit_pct', 0.40),
                ]
                batting_X.append(batting_features)
                batting_y.append(home_won)

            # BULLPEN: Extract features
            away_bullpen = pred.get('away_bullpen', {})
            home_bullpen = pred.get('home_bullpen', {})

            if away_bullpen:
                bullpen_features = [
                    away_bullpen.get('era', 4.0),
                    away_bullpen.get('whip', 1.2),
                    away_bullpen.get('k9', 10.0),
                    away_bullpen.get('blown_saves', 4),
                ]
                bullpen_X.append(bullpen_features)
                bullpen_y.append(away_won)

            if home_bullpen:
                bullpen_features = [
                    home_bullpen.get('era', 4.0),
                    home_bullpen.get('whip', 1.2),
                    home_bullpen.get('k9', 10.0),
                    home_bullpen.get('blown_saves', 4),
                ]
                bullpen_X.append(bullpen_features)
                bullpen_y.append(home_won)

        # Train models
        logger.info(f"Training pitcher model on {len(pitcher_X)} samples...")
        self.pitcher_model = GradientBoostingRegressor(
            n_estimators=50,
            max_depth=3,
            learning_rate=0.1,
            random_state=42
        )
        self.pitcher_model.fit(pitcher_X, pitcher_y)

        logger.info(f"Training batting model on {len(batting_X)} samples...")
        self.batting_model = GradientBoostingRegressor(
            n_estimators=50,
            max_depth=3,
            learning_rate=0.1,
            random_state=42
        )
        self.batting_model.fit(batting_X, batting_y)

        logger.info(f"Training bullpen model on {len(bullpen_X)} samples...")
        self.bullpen_model = GradientBoostingRegressor(
            n_estimators=50,
            max_depth=3,
            learning_rate=0.1,
            random_state=42
        )
        self.bullpen_model.fit(bullpen_X, bullpen_y)

        self.trained = True
        logger.info("ML models trained successfully!")

    def score_pitcher(self, pitcher_data):
        """Score pitcher using ML model (1-10)"""
        if not self.trained:
            return 5.0

        features = [
            pitcher_data.get('era', 4.0),
            pitcher_data.get('fip', 4.0),
            pitcher_data.get('xfip', 4.0),
            pitcher_data.get('whip', 1.2),
            pitcher_data.get('k9', 9.0),
            pitcher_data.get('bb9', 2.8),
            pitcher_data.get('last5_era', 4.0),
            pitcher_data.get('gb_pct', 0.48),
        ]

        # Model outputs 0-1 (win probability), scale to 1-10
        # 0.0 → 1, 0.5 → 5.5, 1.0 → 10
        prob = self.pitcher_model.predict([features])[0]
        score = 1 + prob * 9
        return float(np.clip(score, 1, 10))

    def score_batting(self, batting_data):
        """Score batting using ML model (1-10)"""
        if not self.trained:
            return 5.0

        features = [
            batting_data.get('team_ops', 0.75),
            batting_data.get('avg', 0.265),
            batting_data.get('wrc_plus', 100),
            batting_data.get('k_pct', 0.20),
            batting_data.get('bb_pct', 0.08),
            batting_data.get('hard_hit_pct', 0.40),
        ]

        # Model outputs 0-1 (win probability), scale to 1-10
        prob = self.batting_model.predict([features])[0]
        score = 1 + prob * 9
        return float(np.clip(score, 1, 10))

    def score_bullpen(self, bullpen_data):
        """Score bullpen using ML model (1-10)"""
        if not self.trained:
            return 5.0

        features = [
            bullpen_data.get('era', 4.0),
            bullpen_data.get('whip', 1.2),
            bullpen_data.get('k9', 10.0),
            bullpen_data.get('blown_saves', 4),
        ]

        # Model outputs 0-1 (win probability), scale to 1-10
        prob = self.bullpen_model.predict([features])[0]
        score = 1 + prob * 9
        return float(np.clip(score, 1, 10))

# Global instance
ml_scorer = MLScorer()
