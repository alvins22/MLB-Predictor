"""Agent 6: Advanced Sabermetrics Analyzer"""

from typing import Dict, Any
from src.agents.base_agent import BaseAgent
from src.utils import logger

class SabermetricsAnalyzer(BaseAgent):
    """
    Advanced metrics analysis:
    - xwOBA, xBA, xSLG (expected vs actual)
    - Baserunning: BsR, sprint speed, SB%
    - Defense: OAA, DRS
    - Pitcher xERA, xFIP (over/underperforming)
    - Clutch: WPA, high-leverage splits
    - RE24 framework applied to game state
    """

    def __init__(self):
        super().__init__("SabermetricsAnalyzer")

    def analyze(self, game_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze advanced metrics"""
        logger.info(f"{self.name}: Analyzing sabermetrics")

        away_batting = game_data.get("away_batting", {})
        home_batting = game_data.get("home_batting", {})
        away_starter = game_data.get("away_starter", {})
        home_starter = game_data.get("home_starter", {})

        away_score = self._score_advanced(away_batting, home_starter)
        home_score = self._score_advanced(home_batting, away_starter)

        result = {
            "name": self.name,
            "away_score": away_score,
            "home_score": home_score,
            "details": {
                "away_xwoba": away_batting.get("xwoba", 0.330),
                "home_xwoba": home_batting.get("xwoba", 0.330),
                "away_xba": away_batting.get("xba", 0.265),
                "home_xba": home_batting.get("xba", 0.265),
                "away_pitcher_xera": away_starter.get("xera", 3.50),
                "home_pitcher_xera": home_starter.get("xera", 3.50),
                "away_pitcher_xfip": away_starter.get("xfip", 3.50),
                "home_pitcher_xfip": home_starter.get("xfip", 3.50),
                "regression_risk": self._detect_regression_risk(away_starter, home_starter),
            }
        }

        logger.info(f"{self.name}: Away sabermetrics {away_score:.1f}, Home sabermetrics {home_score:.1f}")
        return result

    def _score_advanced(self, batting_data: Dict[str, Any], opp_starter: Dict[str, Any]) -> float:
        """Score team advanced metrics"""
        base_score = 5.0

        xwoba = batting_data.get("xwoba", 0.330)
        xba = batting_data.get("xba", 0.265)

        # xwOBA scoring (expected on-base contribution per PA)
        # League avg is ~.330
        xwoba_score = self.score_factor(xwoba, is_higher_better=True, min_val=0.300, max_val=0.360)

        # Expected BA
        xba_score = self.score_factor(xba, is_higher_better=True, min_val=0.240, max_val=0.290)

        # Pitcher quality (are they overperforming or underperforming?)
        xera = opp_starter.get("xera", 3.50)
        era = opp_starter.get("era", 3.50)

        overperformance_penalty = 0
        if era < xera - 0.30:  # Pitcher is lucky, regressing soon
            overperformance_penalty = -1.0

        advanced_score = (xwoba_score * 0.6 + xba_score * 0.4) + overperformance_penalty
        return max(1.0, min(10.0, advanced_score))

    @staticmethod
    def _detect_regression_risk(away_starter: Dict[str, Any], home_starter: Dict[str, Any]) -> Dict[str, str]:
        """Detect which pitchers are over/underperforming"""
        risk = {"away": "NEUTRAL", "home": "NEUTRAL"}

        away_era = away_starter.get("era", 3.50)
        away_xera = away_starter.get("xera", 3.50)
        if away_era < away_xera - 0.40:
            risk["away"] = "OVERPERFORMING"
        elif away_era > away_xera + 0.40:
            risk["away"] = "UNDERPERFORMING"

        home_era = home_starter.get("era", 3.50)
        home_xera = home_starter.get("xera", 3.50)
        if home_era < home_xera - 0.40:
            risk["home"] = "OVERPERFORMING"
        elif home_era > home_xera + 0.40:
            risk["home"] = "UNDERPERFORMING"

        return risk
