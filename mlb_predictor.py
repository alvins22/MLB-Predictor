#!/usr/bin/env python3
"""
MLB Predictor - Multi-Agent Sports Analytics System

Usage:
    python mlb_predictor.py predict [--date YYYY-MM-DD]
    python mlb_predictor.py backtest [--games 50]
    python mlb_predictor.py optimize --predictions FILE.json
    python mlb_predictor.py pipeline [--games 50]
"""

import sys
from src.main import main

if __name__ == "__main__":
    main()
