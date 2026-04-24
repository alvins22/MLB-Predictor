"""Agent 7: Injury Impact Analyzer (NEW)"""

from typing import Dict, Any
from src.agents.base_agent import BaseAgent
from src.utils import logger

class InjuryAnalyzer(BaseAgent):
    """
    Analyzes impact of missing key players:
    - Star players out (WAR > 5)
    - Pitcher injuries (starter depth impact)
    - Catcher/defense impact
    - Team resilience (depth ranking)
    """

    def __init__(self):
        super().__init__("InjuryAnalyzer")

    def analyze(self, game_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze injury impact"""
        logger.info(f"{self.name}: Analyzing injuries")

        away_injuries = game_data.get("away_injuries", {})
        home_injuries = game_data.get("home_injuries", {})

        away_score = self._score_injury_impact(away_injuries, is_away=True)
        home_score = self._score_injury_impact(home_injuries, is_away=False)

        result = {
            "name": self.name,
            "away_score": away_score,
            "home_score": home_score,
            "details": {
                "away_missing_stars": away_injuries.get("missing_war5_plus", 0),
                "home_missing_stars": home_injuries.get("missing_war5_plus", 0),
                "away_depth_score": away_injuries.get("depth_rating", 5),
                "home_depth_score": home_injuries.get("depth_rating", 5),
            }
        }

        logger.info(f"{self.name}: Away injury {away_score:.1f}, Home injury {home_score:.1f}")
        return result

    def _score_injury_impact(self, injuries: Dict[str, Any], is_away: bool) -> float:
        """Score injury impact (higher score = less injured = better)"""
        base_score = 5.0

        # Missing star players (WAR > 5.0)
        missing_stars = injuries.get("missing_war5_plus", 0)
        star_penalty = missing_stars * 2.0  # -2 per star

        # Missing starter pitcher
        missing_starter = injuries.get("missing_starter", False)
        starter_penalty = 1.5 if missing_starter else 0

        # Missing regular catcher
        missing_catcher = injuries.get("missing_catcher", False)
        catcher_penalty = 0.8 if missing_catcher else 0

        # Team depth (how well can they handle injuries)
        depth_score = injuries.get("depth_rating", 5)
        depth_boost = (depth_score - 5) * 0.5

        # Recent injury trend (getting worse or better)
        injury_trend = injuries.get("injury_trend", 0)  # -1 to 1
        trend_adj = injury_trend * 0.5

        injury_score = (
            base_score
            - star_penalty
            - starter_penalty
            - catcher_penalty
            + depth_boost
            + trend_adj
        )

        return max(1.0, min(10.0, injury_score))
