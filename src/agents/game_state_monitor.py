"""Agent 1: Live Game State Monitor"""

from typing import Dict, Any
from src.agents.base_agent import BaseAgent
from src.utils import logger

class GameStateMonitor(BaseAgent):
    """
    Monitors current game state:
    - Score, inning, outs, runners
    - Current batter/pitcher matchup
    - Bullpen warming/availability
    - Leverage index
    - Live win probability
    """

    def __init__(self):
        super().__init__("GameStateMonitor")

    def analyze(self, game_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze live game state"""
        logger.info(f"{self.name}: Analyzing game state")

        # Extract current game state
        game_state = game_data.get("current_state", {})
        away_team = game_data.get("away_team", "")
        home_team = game_data.get("home_team", "")

        # Default values if game hasn't started
        away_score = game_state.get("away_score", 0)
        home_score = game_state.get("home_score", 0)
        inning = game_state.get("inning", 1)
        outs = game_state.get("outs", 0)

        # Score game state momentum
        away_momentum_score = self._score_momentum(away_score, home_score, inning, is_away=True)
        home_momentum_score = self._score_momentum(home_score, away_score, inning, is_away=False)

        result = {
            "name": self.name,
            "away_score": away_momentum_score,
            "home_score": home_momentum_score,
            "details": {
                "current_away_runs": away_score,
                "current_home_runs": home_score,
                "inning": inning,
                "outs": outs,
                "runners": game_state.get("runners", []),
                "leverage_index": game_state.get("leverage_index", 1.0),
                "live_win_prob_away": game_state.get("live_wp_away", 0.50),
                "live_win_prob_home": game_state.get("live_wp_home", 0.50),
                "bullpen_warming": game_state.get("bullpen_warming", {}),
            }
        }

        logger.info(f"{self.name}: Away momentum {away_momentum_score:.1f}, Home momentum {home_momentum_score:.1f}")
        return result

    @staticmethod
    def _score_momentum(team_score: int, opp_score: int, inning: int, is_away: bool) -> float:
        """Score momentum based on run differential and game position"""
        base_score = 5.0

        # Leading is good
        run_diff = team_score - opp_score
        if run_diff > 0:
            base_score += min(3.0, run_diff * 1.0)  # +1 per run, max +3
        elif run_diff < 0:
            base_score -= min(3.0, abs(run_diff) * 1.0)  # -1 per run, max -3

        # Early inning deficit is less concerning
        if inning <= 3 and run_diff < 0:
            base_score += 1.0

        # Late inning lead is very good
        if inning >= 7 and run_diff > 0:
            base_score += 1.5

        return max(1.0, min(10.0, base_score))
