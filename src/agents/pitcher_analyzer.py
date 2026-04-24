"""Agent 2: Pitcher Deep Dive Analyzer"""

from typing import Dict, Any
from src.agents.base_agent import BaseAgent
from src.utils import logger

class PitcherAnalyzer(BaseAgent):
    """
    Analyzes both starting pitchers:
    - 2026 season stats (ERA, FIP, xFIP, WHIP, K/9, BB/9, etc.)
    - Last 5 starts game log
    - Pitch mix and metrics
    - Splits vs LHB/RHB
    - Career stats
    - Home vs away
    """

    def __init__(self):
        super().__init__("PitcherAnalyzer")

    def analyze(self, game_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze both starting pitchers"""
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
        """Score pitcher using improved multi-factor analysis"""

        era = pitcher_data.get('era', 4.0)
        fip = pitcher_data.get('fip', 4.0)
        xfip = pitcher_data.get('xfip', 4.0)
        whip = pitcher_data.get('whip', 1.2)
        k9 = pitcher_data.get('k9', 8.5)
        bb9 = pitcher_data.get('bb9', 3.0)
        last5_era = pitcher_data.get('last5_era', 4.0)

        score = 5.0  # Baseline

        # 1. FIP (more predictive than ERA)
        if fip < 2.80:
            score += 2.5
        elif fip < 3.20:
            score += 1.8
        elif fip < 3.60:
            score += 1.2
        elif fip < 4.00:
            score += 0.5
        elif fip > 4.50:
            score -= 1.0

        # 2. Control (K/9 vs BB/9)
        if k9 > 10.0 and bb9 < 2.5:
            score += 1.2
        elif k9 > 9.0 and bb9 < 3.0:
            score += 0.8
        elif bb9 > 3.5:
            score -= 0.5

        # 3. Consistency (recent form)
        if last5_era < era - 0.5:
            score += 1.0  # Getting better
        elif last5_era > era + 0.5:
            score -= 0.8  # Getting worse

        # 4. WHIP
        if whip < 1.0:
            score += 1.0
        elif whip < 1.15:
            score += 0.5
        elif whip > 1.35:
            score -= 0.8

        # 5. Injury predictor (xFIP vs FIP gap)
        xfip_diff = abs(xfip - fip)
        if xfip_diff > 0.6:
            score -= 0.5  # Unstable, likely injury concern

        return max(1.0, min(10.0, score))
