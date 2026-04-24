#!/usr/bin/env python3
"""
Quick test of the MLB Predictor pipeline
Demonstrates basic functionality without external data dependencies
"""

import json
from pathlib import Path
from src.aggregator import Aggregator
from src.backtest import Backtester
from src.utils import logger

def test_live_prediction():
    """Test Phase 1: Live prediction on sample game"""
    logger.info("\n" + "="*60)
    logger.info("TEST 1: Live Game Prediction")
    logger.info("="*60)

    aggregator = Aggregator()

    # Create sample game data
    game_data = {
        "game_id": "test_20260407_001",
        "date": "2026-04-07",
        "away_team": "NYY",
        "home_team": "BAL",
        "away_starter": {
            "name": "Cole, Gerrit",
            "era": 2.88,
            "fip": 2.95,
            "xfip": 3.02,
            "whip": 1.08,
            "k9": 10.2,
            "bb9": 2.1,
            "last5_era": 2.65,
            "gb_pct": 52.3,
        },
        "home_starter": {
            "name": "Means, John",
            "era": 3.42,
            "fip": 3.45,
            "xfip": 3.50,
            "whip": 1.15,
            "k9": 9.8,
            "bb9": 2.5,
            "last5_era": 3.25,
            "gb_pct": 48.5,
        },
        "away_bullpen": {"era": 3.95, "whip": 1.22, "k9": 10.1, "blown_saves": 5},
        "home_bullpen": {"era": 3.65, "whip": 1.18, "k9": 10.5, "blown_saves": 4},
        "away_record": "12-8",
        "home_record": "10-10",
        "park_factor": 1.03,
        "weather": {"temp": 72, "wind_mph": 8, "conditions": "Clear"},
        "current_state": {"away_score": 0, "home_score": 0, "inning": 1, "outs": 0},
    }

    # Generate prediction
    prediction = aggregator.predict_game(game_data)

    logger.info(f"\n📊 Prediction Results:")
    logger.info(f"   Winner: {prediction.get('predicted_team')}")
    logger.info(f"   Confidence: {prediction.get('confidence'):.1%}")
    logger.info(f"   Away Score: {prediction.get('win_probability_away'):.1%}")
    logger.info(f"   Home Score: {prediction.get('win_probability_home'):.1%}")
    logger.info(f"   Predicted Final: {prediction.get('predicted_final_score').get('away')}-{prediction.get('predicted_final_score').get('home')}")

    return prediction

def test_backtest():
    """Test Phase 2: Historical backtest"""
    logger.info("\n" + "="*60)
    logger.info("TEST 2: Historical Backtest (10 games)")
    logger.info("="*60)

    backtester = Backtester()

    # Create output directory
    Path("./data/results").mkdir(parents=True, exist_ok=True)

    # Run small backtest
    result = backtester.run_backtest(num_games=10, output_dir="./data/results")

    metrics = result.get("metrics", {})

    logger.info(f"\n📈 Backtest Results:")
    logger.info(f"   Total Games: {metrics.get('total_games')}")
    logger.info(f"   Correct Picks: {metrics.get('correct_picks')}")
    logger.info(f"   Accuracy: {metrics.get('overall_accuracy'):.1%}")
    logger.info(f"   Brier Score: {metrics.get('brier_score'):.4f}")
    logger.info(f"   Calibration Error: {metrics.get('calibration_error'):.4f}")

    return result

def test_weights():
    """Test weight configuration"""
    logger.info("\n" + "="*60)
    logger.info("TEST 3: Weight Configuration")
    logger.info("="*60)

    from src.utils import load_config

    config = load_config("config.yaml")
    weights = config.get("weights", {})

    logger.info(f"\nCurrent weights:")
    for factor, weight in sorted(weights.items()):
        logger.info(f"   {factor}: {weight:.0%}")

    total = sum(weights.values())
    logger.info(f"   Total: {total:.0%}")

    assert abs(total - 1.0) < 0.01, "Weights don't sum to 1.0!"
    logger.info("\n✓ Weights are valid")

def main():
    logger.info("\n" + "="*60)
    logger.info("MLB PREDICTOR - QUICK TEST SUITE")
    logger.info("="*60)

    try:
        # Test 1: Live prediction
        prediction = test_live_prediction()

        # Test 2: Backtest
        backtest_result = test_backtest()

        # Test 3: Weights
        test_weights()

        logger.info("\n" + "="*60)
        logger.info("✓ ALL TESTS PASSED")
        logger.info("="*60)

        logger.info("\nNext steps:")
        logger.info("1. Configure real data sources in data_fetcher.py")
        logger.info("2. Run full pipeline: python mlb_predictor.py pipeline")
        logger.info("3. Generate live predictions: python mlb_predictor.py predict")
        logger.info("\nFor details, see: README.md")

    except Exception as e:
        logger.error(f"\n❌ Test failed: {e}", exc_info=True)
        return 1

    return 0

if __name__ == "__main__":
    exit(main())
