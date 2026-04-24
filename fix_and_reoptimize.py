#!/usr/bin/env python3
"""
Re-optimize weights after adding new agents
Use previous backtest predictions to find better weights
"""

from src.optimizer import WeightOptimizer
from src.utils import load_json, save_json, logger
from pathlib import Path

logger.info("="*70)
logger.info("RE-OPTIMIZING WEIGHTS FOR 8 AGENTS")
logger.info("="*70)

output_dir = "./data/results"

# Load previous predictions (with the new agents)
predictions = load_json(f"{output_dir}/backtest_predictions.json").get("predictions", [])

logger.info(f"Loaded {len(predictions)} predictions for re-optimization")

# Re-optimize with 8 factors
optimizer = WeightOptimizer()

print("\nSearching for optimal weights with 8 agents...")
result = optimizer.grid_search(predictions, step=0.05, max_iterations=1000)

save_json(result, f"{output_dir}/reoptimized_weights.json")

print("\n" + "="*70)
print("RE-OPTIMIZATION RESULTS")
print("="*70)

print(f"\nOriginal 8-agent accuracy: {result['original_accuracy']:.1%}")
print(f"Optimized 8-agent accuracy: {result['optimized_accuracy']:.1%}")
print(f"Improvement: +{(result['optimized_accuracy'] - result['original_accuracy'])*100:.1f}pp")

print(f"\nOptimized weights:")
for factor, weight in sorted(result['optimized_weights'].items()):
    original = result['original_weights'].get(factor, 0)
    delta = weight - original
    delta_str = f"{delta:+.2f}" if abs(delta) > 0.001 else "same"
    print(f"  {factor:15s}: {original:.2f} → {weight:.2f} ({delta_str})")

if result['optimized_accuracy'] > 0.65:
    print("\n✅ RE-OPTIMIZATION SUCCESSFUL")
    print(f"   New accuracy: {result['optimized_accuracy']:.1%}")
    print("   Ready to implement ML-based scoring (Phase 2)")
else:
    print("\n⚠️  STILL BELOW BASELINE")
    print("   May need to reduce injury/momentum weights further")
    print("   Or implement ML-based scoring as alternative")

print(f"\nResults saved to: {output_dir}/reoptimized_weights.json")
