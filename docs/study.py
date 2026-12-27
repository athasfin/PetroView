"""Reproduce the diagnostic tables in the engineering notes from exported predictions."""

from pathlib import Path
import pandas as pd
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from engineering import MODELS

tests = pd.read_csv(root / "backtest.csv")
for name, g in tests.groupby("series"):
    errors = g[MODELS].sub(g.actual, axis=0).abs()
    covered = g.actual.between(g.p10, g.p90)
    print(name, len(g), "months, covered", covered.sum(), "fallbacks", g.fallback.sum())
    print(errors.mean().round(1).to_dict())

field = tests[tests.series == "Volve"].copy()
field["forest_error"] = (field.forest - field.actual).abs()
field["baseline_error"] = (field.flat - field.actual).abs()
field["below"] = field.actual < field.training_min
gap = field.forest_error - field.baseline_error
print(field.groupby("below")[["forest_error", "baseline_error"]].agg(["size", "mean"]))
print("Share of excess absolute error", gap[field.below].sum() / gap.sum())
print("Months won by forest", (gap < 0).sum())
print("Mean forest bias", (field.forest - field.actual).mean())
print("Median interval width", (field.p90 - field.p10).median())
print("Largest test misses")
print(field.nlargest(3, "forest_error")[["month", "actual", "flat", "forest"]])
