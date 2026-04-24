"""Utilities: logging, caching, config loading"""

import os
import json
import yaml
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import Any, Dict, Optional
import hashlib

# Setup logging
def setup_logging(log_level: str = "INFO") -> logging.Logger:
    logger = logging.getLogger("mlb_predictor")
    logger.setLevel(getattr(logging, log_level))

    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger

logger = setup_logging()

# Config loading
def load_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """Load YAML configuration file"""
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    logger.info(f"Loaded config from {config_path}")
    return config

# Caching
class FileCache:
    def __init__(self, cache_dir: str = "./data/.cache", ttl_hours: int = 24):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.ttl = timedelta(hours=ttl_hours)

    def _hash_key(self, key: str) -> str:
        return hashlib.md5(key.encode()).hexdigest()

    def get(self, key: str) -> Optional[Dict[str, Any]]:
        """Retrieve from cache if not expired"""
        cache_file = self.cache_dir / f"{self._hash_key(key)}.json"

        if not cache_file.exists():
            return None

        file_age = datetime.now() - datetime.fromtimestamp(cache_file.stat().st_mtime)
        if file_age > self.ttl:
            cache_file.unlink()
            return None

        try:
            with open(cache_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to read cache for {key}: {e}")
            return None

    def set(self, key: str, value: Dict[str, Any]) -> None:
        """Store in cache"""
        cache_file = self.cache_dir / f"{self._hash_key(key)}.json"
        try:
            with open(cache_file, 'w') as f:
                json.dump(value, f)
        except Exception as e:
            logger.warning(f"Failed to write cache for {key}: {e}")

# Data storage
def save_json(data: Dict[str, Any], output_path: str) -> None:
    """Save data to JSON file"""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w') as f:
        json.dump(data, f, indent=2)
    logger.info(f"Saved to {output_path}")

def load_json(input_path: str) -> Dict[str, Any]:
    """Load data from JSON file"""
    with open(input_path, 'r') as f:
        return json.load(f)

# Score normalization
def normalize_score(value: float, min_val: float = 0, max_val: float = 10) -> float:
    """Normalize a value to 1-10 scale"""
    if max_val == min_val:
        return 5.0
    return 1 + 9 * (value - min_val) / (max_val - min_val)

def clamp_score(score: float, min_val: float = 1.0, max_val: float = 10.0) -> float:
    """Clamp score to valid range"""
    return max(min_val, min(max_val, score))
