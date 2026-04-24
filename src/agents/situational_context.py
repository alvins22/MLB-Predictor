"""Agent 5: Historical & Situational Context Analyzer"""

from typing import Dict, Any
from src.agents.base_agent import BaseAgent
from src.utils import logger

class SituationalContext(BaseAgent):
    """
    Provides historical and situational context:
    - H2H season series record + last 10 matchups
    - Home/away records
    - Record in 1-run games, trailing/leading after 6
    - Park factors
    - Weather
    - Umpire tendencies
    """

    def __init__(self):
        super().__init__("SituationalContext")

    def analyze(self, game_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze situational factors"""
        logger.info(f"{self.name}: Analyzing situational context")

        home_team = game_data.get("home_team", "")
        away_team = game_data.get("away_team", "")
        home_record = game_data.get("home_record", "10-10")
        away_record = game_data.get("away_record", "10-10")
        park_factor = game_data.get("park_factor", 1.0)

        away_score = self._score_situation(away_team, away_record, park_factor, is_home=False)
        home_score = self._score_situation(home_team, home_record, park_factor, is_home=True)

        result = {
            "name": self.name,
            "away_score": away_score,
            "home_score": home_score,
            "details": {
                "away_record": away_record,
                "home_record": home_record,
                "park_factor": park_factor,
                "h2h_series": game_data.get("h2h_series", "0-0"),
                "weather": game_data.get("weather", {}),
                "umpire": game_data.get("umpire", "TBA"),
                "away_1run_record": game_data.get("away_1run_record", "0-0"),
                "home_1run_record": game_data.get("home_1run_record", "0-0"),
                "away_trailing_after_6": game_data.get("away_trailing_after_6", "0-0"),
                "home_trailing_after_6": game_data.get("home_trailing_after_6", "0-0"),
            }
        }

        logger.info(f"{self.name}: Away situation {away_score:.1f}, Home situation {home_score:.1f}")
        return result

    def _score_situation(self, team: str, record: str, park_factor: float, is_home: bool) -> float:
        """Score situational advantage"""
        base_score = 5.0

        # Parse record (e.g., "12-8")
        try:
            wins, losses = map(int, record.split("-"))
            win_pct = wins / (wins + losses) if (wins + losses) > 0 else 0.500
        except:
            win_pct = 0.500

        # Win pct scoring
        record_score = self.score_factor(win_pct, is_higher_better=True, min_val=0.400, max_val=0.600)

        # Home field advantage
        home_bonus = 0.8 if is_home else -0.3

        # Park factor for home team
        park_bonus = 0
        if is_home:
            if park_factor > 1.05:
                park_bonus = 0.5
            elif park_factor < 0.95:
                park_bonus = -0.5

        situation_score = record_score + home_bonus + park_bonus
        return max(1.0, min(10.0, situation_score))
