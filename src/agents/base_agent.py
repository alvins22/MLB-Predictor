"""Base agent class for MLB analysis"""

from abc import ABC, abstractmethod
from typing import Dict, Any
from src.utils import logger, clamp_score

class BaseAgent(ABC):
    """Base class for all MLB analysis agents"""

    def __init__(self, name: str):
        self.name = name
        self.logger = logger

    @abstractmethod
    def analyze(self, game_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze game data and return scoring/findings
        Must return dict with 'away_score' and 'home_score' (1-10)
        """
        pass

    def score_factor(self, value: float, is_higher_better: bool = True,
                     min_val: float = 0, max_val: float = 1.0) -> float:
        """
        Convert a metric to 1-10 scale
        is_higher_better: if True, higher values get higher scores
        """
        if max_val == min_val:
            return 5.0

        # Normalize to 0-1
        if is_higher_better:
            normalized = (value - min_val) / (max_val - min_val)
        else:
            normalized = (max_val - value) / (max_val - min_val)

        # Convert to 1-10
        score = 1 + (9 * normalized)
        return clamp_score(score)
