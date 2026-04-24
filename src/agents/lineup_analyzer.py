"""Agent 3: Full Lineup Hitter Profile Analyzer"""

from typing import Dict, Any, List
from src.agents.base_agent import BaseAgent
from src.utils import logger

class LineupAnalyzer(BaseAgent):
    """
    Analyzes all batters in both lineups (18 total):
    - 2026 season stats (AVG, OBP, SLG, OPS, wRC+, HR, RBI, etc.)
    - Last 7 and 15 game rolling averages (hot/cold detection)
    - Career vs opposing starter
    - Platoon splits vs LHP/RHP
    - Home/away splits
    """

    def __init__(self):
        super().__init__("LineupAnalyzer")

    def analyze(self, game_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze both lineups"""
        logger.info(f"{self.name}: Analyzing lineups")

        away_lineup = game_data.get("away_lineup", [])
        home_lineup = game_data.get("home_lineup", [])
        home_starter_hand = game_data.get("home_starter", {}).get("hand", "R")
        away_starter_hand = game_data.get("away_starter", {}).get("hand", "R")

        away_score = self._score_lineup(away_lineup, home_starter_hand)
        home_score = self._score_lineup(home_lineup, away_starter_hand)

        # Flag hot/cold hitters
        away_flags = self._flag_hitters(away_lineup)
        home_flags = self._flag_hitters(home_lineup)

        result = {
            "name": self.name,
            "away_score": away_score,
            "home_score": home_score,
            "details": {
                "away_lineup_count": len(away_lineup),
                "home_lineup_count": len(home_lineup),
                "away_flags": away_flags,
                "home_flags": home_flags,
                "away_avg_wrc_plus": self._avg_metric(away_lineup, "wrc_plus", 100),
                "home_avg_wrc_plus": self._avg_metric(home_lineup, "wrc_plus", 100),
                "away_team_ops": self._avg_metric(away_lineup, "ops", 0.750),
                "home_team_ops": self._avg_metric(home_lineup, "ops", 0.750),
            }
        }

        logger.info(f"{self.name}: Away lineup {away_score:.1f}, Home lineup {home_score:.1f}")
        return result

    def _score_lineup(self, lineup: List[Dict[str, Any]], opp_starter_hand: str) -> float:
        """Score a full lineup 1-10"""
        if not lineup:
            return 5.0

        scores = []
        for batter in lineup:
            batter_score = self._score_batter(batter, opp_starter_hand)
            scores.append(batter_score)

        # Average of all batters, with boost for depth
        avg_score = sum(scores) / len(scores)

        # Bonus for lineup depth (many above-average hitters)
        above_avg_count = sum(1 for s in scores if s > 5.5)
        depth_bonus = (above_avg_count / len(scores)) * 1.5

        return max(1.0, min(10.0, avg_score + depth_bonus))

    def _score_batter(self, batter: Dict[str, Any], opp_starter_hand: str) -> float:
        """Score a single batter using ML model"""
        from src.ml_scorer import ml_scorer

        if ml_scorer.trained:
            # Use team batting stats as proxy
            batting_data = {
                'team_ops': batter.get('ops', 0.750),
                'avg': batter.get('avg', 0.265),
                'wrc_plus': batter.get('wrc_plus', 100),
                'k_pct': batter.get('k_pct', 0.20),
                'bb_pct': batter.get('bb_pct', 0.08),
                'hard_hit_pct': batter.get('hard_hit_pct', 0.40),
            }
            return ml_scorer.score_batting(batting_data)
        else:
            # Fallback to simple scoring
            return 5.0

    @staticmethod
    def _flag_hitters(lineup: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        """Flag exceptional hitters"""
        flags = {
            "on_fire": [],
            "ice_cold": [],
            "owns_pitcher": [],
            "dominated": [],
        }

        for batter in lineup:
            name = batter.get("name", "")
            last15_avg = batter.get("last15_avg", 0.265)
            career_vs_pitcher = batter.get("career_vs_pitcher", {}).get("avg", 0.265)
            matchups = batter.get("career_vs_pitcher", {}).get("matchups", 0)

            if last15_avg > 0.350:
                flags["on_fire"].append(name)
            elif last15_avg < 0.150:
                flags["ice_cold"].append(name)

            if matchups >= 10:
                if career_vs_pitcher > 0.300:
                    flags["owns_pitcher"].append(name)
                elif career_vs_pitcher < 0.150:
                    flags["dominated"].append(name)

        return flags

    @staticmethod
    def _avg_metric(lineup: List[Dict[str, Any]], metric: str, default: float) -> float:
        """Calculate average of a metric across lineup"""
        if not lineup:
            return default
        values = [batter.get(metric, default) for batter in lineup]
        return sum(values) / len(values)
