"""Build the README figure from field test results without external dependencies."""

import csv
from pathlib import Path

root = Path(__file__).resolve().parents[1]
with (root / "backtest.csv").open() as stream:
    rows = [row for row in csv.DictReader(stream) if row["series"] == "Volve"]

parts = [
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 420" font-family="Arial,sans-serif" fill="#14374b">',
    '<rect width="960" height="420" rx="16" fill="#eff6f6"/>',
    '<text x="32" y="41" font-size="25" font-weight="bold">Volve field oil production</text>',
    '<text x="32" y="68" font-size="15">80 monthly tests   /   February 2010 to September 2016   /   barrels per day</text>',
]
for i in range(6):
    y = 310 - 40 * i
    parts.append(
        f'<path stroke="#d2e3e6" d="M78 {y} H927"/><text x="68" y="{y+5}" text-anchor="end" font-size="14">{i*10000:,}</text>'
    )
for i in range(0, 80, 12):
    parts.append(
        f'<text x="{78+849*i/79}" y="335" font-size="14" text-anchor="middle">{rows[i]["month"]}</text>'
    )
for idx, (key, title, color) in enumerate(
    [("actual", "Recorded", "#00766c"), ("forest", "Random forest", "#c85916")]
):
    points = " ".join(
        f"{78+849*i/79:.1f},{310-float(row[key])*.004:.1f}"
        for i, row in enumerate(rows)
    )
    style = 'stroke-dasharray="6 4"' if idx else ""
    parts.append(
        f'<polyline points="{points}" {style} stroke="{color}" stroke-width="2.8" fill="none"/>'
    )
    parts.append(
        f'<text x="{80+idx*130}" y="385" font-size="17" font-weight="bold" fill="{color}">{title}</text>'
    )
parts.append(
    '<text x="922" y="385" font-size="14" text-anchor="end">Equinor Volve production data</text></svg>'
)
(root / "docs" / "field.svg").write_text("\n".join(parts), encoding="utf-8")
