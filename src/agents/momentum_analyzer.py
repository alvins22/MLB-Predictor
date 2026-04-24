"""Agent 8: Momentum & Streak Analyzer (NEW)"""

from typing import Dict, Any
from src.agents.base_agent import BaseAgent
from src.utils import logger

class MomentumAnalyzer(BaseAgent):
    """
    Analyzes recent form and streaks:
    - Last 10/20 game records (hot/cold)
    - Winning/losing streaks
    - SOS (strength of schedule) trends
    - Key player hot streaks
    """

    def __init__(self):
        super().__init__("MomentumAnalyzer")

    def analyze(self, game_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze momentum"""
        logger.info(f"{self.name}: Analyzing momentum")

        away_momentum = game_data.get("away_momentum", {})
        home_momentum = game_data.get("home_momentum", {})

        away_score = self._score_momentum(away_momentum)
        home_score = self._score_momentum(home_momentum)

        result = {
            "name": self.name,
            "away_score": away_score,
            "home_score": home_score,
            "details": {
                "away_last10": away_momentum.get("last10_record", "5-5"),
                "home_last10": home_momentum.get("last10_record", "5-5"),
                "away_streak": away_momentum.get("current_streak", 0),
                "home_streak": home_momentum.get("current_streak", 0),
            }
        }

        logger.info(f"{self.name}: Away momentum {away_score:.1f}, Home momentum {home_score:.1f}")
        return result

    def _score_momentum(self, momentum: Dict[str, Any]) -> float:
        """Score recent momentum (1-10 scale)"""
        base_score = 5.0

        # Last 10 games record
        last10 = momentum.get("last10_record", "5-5")
        try:
            wins, losses = map(int, last10.split("-"))
            win_pct = wins / (wins + losses) if (wins + losses) > 0 else 0.5
            momentum_score = self.score_factor(win_pct, is_higher_better=True, min_val=0.3, max_val=0.7)
        except:
            momentum_score = 5.0

        # Current streak (winning or losing)
        streak = momentum.get("current_streak", 0)
        streak_bonus = 0
        if streak > 3:
            streak_bonus = 1.5  # Winning streak
        elif streak < -3:
            streak_bonus = -1.5  # Losing streak

        # Performance vs SOS (strength of schedule)
        sos_trend = momentum.get("vs_sos_trend", 0)  # -1 to 1
        sos_adj = sos_trend * 0.5

        # Key player hot streak
        hot_players = momentum.get("hot_players_count", 0)
        hot_boost = min(1.5, hot_players * 0.3)

        score = base_score + (momentum_score - 5.0) * 0.7 + streak_bonus + sos_adj + hot_boost
        return max(1.0, min(10.0, score))
