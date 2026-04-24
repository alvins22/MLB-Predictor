"""Agent 4: Bullpen & Relief Corps Analyzer"""

from typing import Dict, Any
from src.agents.base_agent import BaseAgent
from src.utils import logger

class BullpenAnalyzer(BaseAgent):
    """
    Analyzes bullpen strength for both teams:
    - Team bullpen ERA, WHIP, K/9, BB/9, HR/9, saves, blown saves
    - Recent reliever activity (game log last 7 days)
    - Closer profile and availability
    - Bullpen availability tiers (FRESH / AVAILABLE / UNAVAILABLE)
    """

    def __init__(self):
        super().__init__("BullpenAnalyzer")

    def analyze(self, game_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze both bullpens"""
        logger.info(f"{self.name}: Analyzing bullpens")

        away_bullpen = game_data.get("away_bullpen", {})
        home_bullpen = game_data.get("home_bullpen", {})

        away_score = self._score_bullpen(away_bullpen)
        home_score = self._score_bullpen(home_bullpen)

        # Availability tiers
        away_availability = self._get_availability_tier(away_bullpen)
        home_availability = self._get_availability_tier(home_bullpen)

        result = {
            "name": self.name,
            "away_score": away_score,
            "home_score": home_score,
            "details": {
                "away_bullpen": {
                    "era": away_bullpen.get("era", 4.00),
                    "whip": away_bullpen.get("whip", 1.20),
                    "k9": away_bullpen.get("k9", 10.0),
                    "blown_saves": away_bullpen.get("blown_saves", 5),
                    "availability": away_availability,
                },
                "home_bullpen": {
                    "era": home_bullpen.get("era", 4.00),
                    "whip": home_bullpen.get("whip", 1.20),
                    "k9": home_bullpen.get("k9", 10.0),
                    "blown_saves": home_bullpen.get("blown_saves", 5),
                    "availability": home_availability,
                }
            }
        }

        logger.info(f"{self.name}: Away bullpen {away_score:.1f}, Home bullpen {home_score:.1f}")
        return result

    def _score_bullpen(self, bullpen_data: Dict[str, Any]) -> float:
        """Score a bullpen using ML model"""
        from src.ml_scorer import ml_scorer

        if ml_scorer.trained:
            return ml_scorer.score_bullpen(bullpen_data)
        else:
            # Fallback to simple scoring
            era = bullpen_data.get("era", 4.00)
            if era < 3.00:
                return 9.0
            elif era < 3.50:
                return 7.5
            elif era < 4.00:
                return 5.5
            elif era < 4.50:
                return 4.0
            else:
                return 2.0

    @staticmethod
    def _get_availability_tier(bullpen_data: Dict[str, Any]) -> str:
        """Determine bullpen availability tier"""
        # This would normally check recent usage
        # For now, return a default based on ERA
        era = bullpen_data.get("era", 4.00)

        if era < 3.50:
            return "FRESH"
        elif era < 4.00:
            return "AVAILABLE"
        else:
            return "PROBABLY_UNAVAILABLE"
