"""Enhanced Pitcher Analyzer - Better heuristics based on baseball theory"""

from typing import Dict, Any
from src.agents.base_agent import BaseAgent
from src.utils import logger


class EnhancedPitcherAnalyzer(BaseAgent):
    """
    Better pitcher scoring using baseball science:
    - FIP is better predictor than ERA (accounts for luck)
    - ERA regresses to FIP over time
    - K/9 and BB/9 matter for consistency
    - xFIP projects future performance
    """

    def __init__(self):
        super().__init__("EnhancedPitcherAnalyzer")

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
                "away_pitcher": away_starter.get("name", "Unknown"),
                "home_pitcher": home_starter.get("name", "Unknown"),
            }
        }

        logger.info(f"{self.name}: Away {away_score:.1f}, Home {home_score:.1f}")
        return result

    def _score_pitcher(self, pitcher_data: Dict[str, Any]) -> float:
        """Score pitcher using enhanced heuristics"""

        era = pitcher_data.get('era', 4.0)
        fip = pitcher_data.get('fip', 4.0)
        xfip = pitcher_data.get('xfip', 4.0)
        whip = pitcher_data.get('whip', 1.2)
        k9 = pitcher_data.get('k9', 8.5)
        bb9 = pitcher_data.get('bb9', 3.0)
        last5_era = pitcher_data.get('last5_era', 4.0)

        score = 5.0  # Baseline

        # 1. FIP is best predictor (accounts for luck, not ERA)
        # FIP scale: <3.0=excellent, 3.0-3.5=great, 3.5-4.0=good
        if fip < 2.80:
            score += 3.0
        elif fip < 3.20:
            score += 2.5
        elif fip < 3.60:
            score += 2.0
        elif fip < 4.00:
            score += 1.0
        elif fip > 4.50:
            score -= 1.0

        # 2. ERA regression indicator
        # If ERA significantly lower than FIP, pitcher is likely due for regression
        era_fip_diff = fip - era
        if era_fip_diff > 0.50:
            score -= 0.5  # Overperforming, likely to regress
        elif era_fip_diff < -0.50:
            score += 0.5  # Underperforming, likely improvement

        # 3. Control (K/9 and BB/9 ratio)
        # Good control = high K/9, low BB/9
        kbb_ratio = k9 / max(1.0, bb9)  # Strikeout to walk ratio
        if kbb_ratio > 4.0:
            score += 1.5  # Excellent control
        elif kbb_ratio > 3.0:
            score += 1.0  # Good control
        elif kbb_ratio < 1.5:
            score -= 1.0  # Poor control

        # 4. xFIP (projects future ERA based on FIP)
        # Should align with FIP if pitcher is stable
        if xfip < 3.0:
            score += 0.5
        elif xfip > 4.25:
            score -= 0.5

        # 5. Recent form (last 5 starts)
        # If recent ERA is lower than season ERA, pitcher is hot
        recent_form_diff = era - last5_era
        if recent_form_diff > 0.75:
            score += 1.5  # Recently excellent
        elif recent_form_diff > 0.30:
            score += 0.75  # Recently better
        elif recent_form_diff < -0.50:
            score -= 0.75  # Recently worse

        # 6. WHIP (walks + hits per IP)
        # Lower is better: <1.0=elite, 1.0-1.2=good
        if whip < 1.00:
            score += 1.5
        elif whip < 1.15:
            score += 0.75
        elif whip > 1.35:
            score -= 0.75

        return max(1.0, min(10.0, score))
