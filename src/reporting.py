"""Reporting - Generate reports, P&L, plots, and deliverables"""

import csv
from typing import Dict, Any, List
from datetime import datetime
import statistics

from src.utils import logger, save_json

class Reporter:
    """
    Generates comprehensive reports:
    - Markdown reports
    - P&L simulation
    - Calibration plots
    - CSV exports
    """

    def __init__(self):
        pass

    def generate_live_report(self, predictions: List[Dict[str, Any]], output_dir: str) -> str:
        """
        Generate report for live game predictions
        """
        report = f"""# MLB Predictor - Live Game Analysis
Generated: {datetime.now().isoformat()}

## Games Analyzed: {len(predictions)}

"""

        for pred in predictions:
            report += f"""
### {pred.get('away_team')} @ {pred.get('home_team')}

**Prediction:** {pred.get('predicted_team')} to win
**Confidence:** {pred.get('confidence'):.1%}
**Predicted Score:** {pred.get('predicted_final_score', {}).get('away')}-{pred.get('predicted_final_score', {}).get('home')}
**Over/Under:** {pred.get('predicted_final_score', {}).get('total')} runs

**Win Probabilities:**
- {pred.get('away_team')}: {pred.get('win_probability_away'):.1%}
- {pred.get('home_team')}: {pred.get('win_probability_home'):.1%}

**Composite Scores (1-10):**
- {pred.get('away_team')}: {pred.get('composite_scores', {}).get('away', 5.0):.1f}
- {pred.get('home_team')}: {pred.get('composite_scores', {}).get('home', 5.0):.1f}

**Key Swing Factor:** {pred.get('key_swing_factor', 'N/A')}
**Upset Risk:** {pred.get('upset_risk', 'UNKNOWN')}

"""

        save_json({"report": report}, f"{output_dir}/live_report.md")
        return report

    def generate_pnl_simulation(self, predictions: List[Dict[str, Any]], output_dir: str) -> Dict[str, Any]:
        """
        Simulate P&L if betting $100 on each prediction at -110 juice
        """
        juice = -110
        unit_size = 100

        # Calculate odds from juice
        # At -110: to win $100, need to bet $110
        implied_return = unit_size / 1.10  # ~$90.91

        daily_pnl = []
        running_total = 0

        for pred in sorted(predictions, key=lambda x: x.get("date", "")):
            # Determine if this was a winning prediction
            won = pred.get("correct", False)

            if won:
                profit = implied_return
            else:
                profit = -unit_size

            running_total += profit
            daily_pnl.append({
                "date": pred.get("date"),
                "away_team": pred.get("away_team"),
                "home_team": pred.get("home_team"),
                "pick": pred.get("predicted_team"),
                "confidence": pred.get("confidence", 0),
                "correct": pred.get("correct", False),
                "profit_loss": profit,
                "running_total": running_total,
            })

        # Calculate summary stats
        total_picks = len(daily_pnl)
        winning_picks = sum(1 for p in daily_pnl if p["correct"])
        total_wagered = total_picks * unit_size
        total_profit = running_total

        roi = (total_profit / total_wagered * 100) if total_wagered > 0 else 0

        # High confidence picks only (75%+)
        high_conf_picks = [p for p in daily_pnl if p["confidence"] >= 0.75]
        high_conf_wins = sum(1 for p in high_conf_picks if p["correct"])
        high_conf_roi = ((sum(p["profit_loss"] for p in high_conf_picks)) / (len(high_conf_picks) * unit_size) * 100) if high_conf_picks else 0

        # Longest losing streak
        max_streak = 0
        current_streak = 0
        for p in daily_pnl:
            if not p["correct"]:
                current_streak += 1
                max_streak = max(max_streak, current_streak)
            else:
                current_streak = 0

        # Sharpe ratio (simplified - treat daily as each pick)
        if len(daily_pnl) > 1:
            pnl_values = [p["profit_loss"] for p in daily_pnl]
            mean_return = statistics.mean(pnl_values)
            std_return = statistics.stdev(pnl_values) if len(pnl_values) > 1 else 1
            sharpe = (mean_return / std_return) if std_return > 0 else 0
        else:
            sharpe = 0

        # Kelly criterion (simplified)
        # f* = (bp - q) / b, where b is odds, p is win prob, q is loss prob
        if winning_picks > 0:
            win_prob = winning_picks / total_picks
            kelly_fraction = (win_prob - (1 - win_prob)) / 0.909  # Using -110 juice
            kelly_fraction = max(0, min(1, kelly_fraction))  # Clamp 0-1
        else:
            kelly_fraction = 0

        pnl_summary = {
            "summary": {
                "total_picks": total_picks,
                "winning_picks": winning_picks,
                "losing_picks": total_picks - winning_picks,
                "win_rate": winning_picks / total_picks if total_picks > 0 else 0,
                "total_wagered": total_wagered,
                "total_profit_loss": total_profit,
                "roi_percent": roi,
            },
            "high_confidence": {
                "count": len(high_conf_picks),
                "wins": high_conf_wins,
                "roi_percent": high_conf_roi,
            },
            "risk_metrics": {
                "max_losing_streak": max_streak,
                "sharpe_ratio": sharpe,
                "kelly_criterion_fraction": kelly_fraction,
                "recommended_bet_size": unit_size * kelly_fraction,
            },
            "daily_pnl": daily_pnl,
        }

        # Export to CSV
        self._export_pnl_csv(daily_pnl, f"{output_dir}/pnl_simulation.csv")

        return pnl_summary

    @staticmethod
    def _export_pnl_csv(daily_pnl: List[Dict[str, Any]], output_path: str) -> None:
        """Export P&L simulation to CSV"""
        with open(output_path, 'w', newline='') as f:
            writer = csv.DictWriter(
                f,
                fieldnames=["date", "away_team", "home_team", "pick", "confidence", "correct", "profit_loss", "running_total"]
            )
            writer.writeheader()
            writer.writerows(daily_pnl)
        logger.info(f"Exported P&L simulation to {output_path}")

    @staticmethod
    def generate_calibration_plot(predictions: List[Dict[str, Any]], output_path: str) -> None:
        """
        Generate calibration curve: predicted vs actual win rate
        (Requires matplotlib)
        """
        try:
            import matplotlib.pyplot as plt
        except ImportError:
            logger.warning("matplotlib not installed, skipping calibration plot")
            return

        confidence_buckets = {}

        for pred in predictions:
            conf = pred.get("confidence", 0.50)
            bucket = int(conf * 10) / 10  # Round to nearest 0.1

            if bucket not in confidence_buckets:
                confidence_buckets[bucket] = {"correct": 0, "total": 0}

            confidence_buckets[bucket]["total"] += 1
            if pred.get("correct"):
                confidence_buckets[bucket]["correct"] += 1

        # Extract for plotting
        buckets = sorted(confidence_buckets.keys())
        predicted = [b for b in buckets]
        actual = [confidence_buckets[b]["correct"] / confidence_buckets[b]["total"] for b in buckets]

        # Generate plot
        fig, ax = plt.subplots(figsize=(8, 6))

        ax.plot(predicted, actual, 'bo-', label='Model', linewidth=2, markersize=8)
        ax.plot([0, 1], [0, 1], 'r--', label='Perfect Calibration', linewidth=2)

        ax.set_xlabel('Predicted Confidence', fontsize=12)
        ax.set_ylabel('Actual Win Rate', fontsize=12)
        ax.set_title('Calibration Curve: Predicted vs Actual Win Rate', fontsize=14)
        ax.legend(fontsize=10)
        ax.grid(True, alpha=0.3)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)

        plt.tight_layout()
        plt.savefig(output_path, dpi=150)
        plt.close()

        logger.info(f"Generated calibration plot: {output_path}")

    @staticmethod
    def generate_factor_analysis(predictions: List[Dict[str, Any]], output_dir: str) -> Dict[str, Any]:
        """
        Analyze which factors actually predict winners
        """
        factors = ["pitching", "batting", "bullpen", "matchups", "situational", "advanced"]
        factor_analysis = {}

        for factor in factors:
            away_wins_when_ahead = 0
            away_ahead_total = 0
            home_wins_when_ahead = 0
            home_ahead_total = 0

            for pred in predictions:
                factor_scores = pred.get("factor_scores", {})
                away_score = factor_scores.get("away", {}).get(factor, 5.0)
                home_score = factor_scores.get("home", {}).get(factor, 5.0)
                actual_winner = pred.get("actual_winner")

                # Away team favored by this factor
                if away_score > home_score:
                    away_ahead_total += 1
                    if actual_winner == "away":
                        away_wins_when_ahead += 1

                # Home team favored by this factor
                if home_score > away_score:
                    home_ahead_total += 1
                    if actual_winner == "home":
                        home_wins_when_ahead += 1

            away_predictive_power = (away_wins_when_ahead / away_ahead_total) if away_ahead_total > 0 else 0.50
            home_predictive_power = (home_wins_when_ahead / home_ahead_total) if home_ahead_total > 0 else 0.50
            combined_predictive_power = (away_predictive_power + home_predictive_power) / 2

            factor_analysis[factor] = {
                "predictive_power": combined_predictive_power,
                "away_power": away_predictive_power,
                "home_power": home_predictive_power,
            }

        # Sort by predictive power
        sorted_factors = sorted(factor_analysis.items(), key=lambda x: x[1]["predictive_power"], reverse=True)

        analysis_report = "# Factor Predictive Power Analysis\n\n"
        analysis_report += "| Factor | Predictive Power |\n"
        analysis_report += "|--------|------------------|\n"

        for factor, metrics in sorted_factors:
            analysis_report += f"| {factor} | {metrics['predictive_power']:.1%} |\n"

        save_json(factor_analysis, f"{output_dir}/factor_analysis.json")
        return factor_analysis
