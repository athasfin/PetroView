"""Offline checks for PetroView. Run with python verify.py."""

from pathlib import Path
from xml.etree import ElementTree
import json
import calendar
import unittest
import numpy as np
import pandas as pd
from openpyxl import load_workbook
from engineering import arps_next, arps_shape, flags, COLUMNS, MODELS

ROOT = Path(__file__).resolve().parent


class ProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.history = pd.read_csv(ROOT / "production.csv")
        cls.tests = pd.read_csv(ROOT / "backtest.csv")
        cls.field = cls.tests.query('series=="Volve"')
        html = (ROOT / "PetroView-Volve.html").read_text(encoding="utf8")
        cls.series = json.JSONDecoder().raw_decode(html.split("const data = ")[1])[0]

    def test_production(self):
        d = self.history
        self.assertEqual(len(d), 311)
        self.assertEqual(d.well.nunique(), 6)
        self.assertFalse(d.duplicated(["well", "month"]).any())
        self.assertAlmostEqual(d.oil.sum(), 10037080.61, places=2)
        hours = pd.read_csv(ROOT / "onstream.csv")
        joined = d.merge(hours, on=["well", "month"], validate="1:1")
        self.assertEqual(len(joined), 311)
        for well, g in joined.groupby("well"):
            np.testing.assert_allclose(g.hours, self.series[well]["hours"])
        self.assertEqual(
            joined.query('month=="2014-12" and hours==0').well.tolist(),
            ["15/9-F-12", "15/9-F-15 D"],
        )

    def test_excel_totals(self):
        book = load_workbook(ROOT / "Volve-Economics.xlsx", data_only=True)
        for i, r in pd.read_csv(ROOT / "annual.csv").iterrows():
            for j, k in enumerate(["oil", "gas", "water"], 3):
                self.assertAlmostEqual(
                    r[k], book.active.cell(i + 13, j).value, places=2
                )
                self.assertAlmostEqual(
                    self.history.loc[
                        self.history.month.str.startswith(str(int(r.month))), k
                    ].sum(),
                    r[k],
                    places=2,
                )

    def test_dates_and_quantiles(self):
        self.assertEqual(len(self.field), 80)
        for name, group in self.tests.groupby("series"):
            d = (
                self.history
                if name == "Volve"
                else self.history[self.history.well == name]
            )
            monthly = d.groupby("month").oil.sum()
            rates = [
                q * 6.28981077 / calendar.monthrange(*map(int, m.split("-")))[1]
                for m, q in monthly.items()
            ]
            self.assertEqual(list(group.month), list(monthly.index[24:]))
            for i, r in enumerate(group.itertuples(), 24):
                self.assertAlmostEqual(r.actual, rates[i])
                self.assertAlmostEqual(r.flat, rates[i - 1])
                expected = np.maximum(
                    0,
                    r.flat
                    + np.percentile(np.diff(rates[max(0, i - 25) : i]), [10, 50, 90]),
                )
                np.testing.assert_allclose([r.p10, r.p50, r.p90], expected, atol=1e-7)
                self.assertAlmostEqual(r.training_min, min(rates[6:i]))
                self.assertAlmostEqual(r.training_max, max(rates[6:i]))
                self.assertTrue(
                    r.training_min - 1e-6 <= r.forest <= r.training_max + 1e-6
                )
                if r.fallback:
                    self.assertEqual(
                        [r.exponential, r.hyperbolic, r.harmonic], [r.flat] * 3
                    )

    def test_diagnostics(self):
        a = self.field
        err = a[MODELS].sub(a.actual, axis=0).abs()
        self.assertTrue(np.isfinite(err).all().all())
        self.assertEqual(err.mean().idxmin(), "flat")
        self.assertEqual(sum(a.actual.between(a.p10, a.p90)), 61)
        low = a.actual < a.training_min
        self.assertEqual(low.sum(), 8)
        gap = err.forest - err.flat
        self.assertEqual(round(100 * gap[low].sum() / gap.sum()), 92)

    def test_arps(self):
        for b in [0, 0.5, 1]:
            curve = 2500 * arps_shape(np.arange(7), 0.07, b)
            self.assertAlmostEqual(arps_next(curve[:6], b), curve[6], delta=0.1)
            self.assertAlmostEqual(arps_next([500] * 6, b), 500, places=4)
        with self.assertRaises(ValueError):
            arps_next([0] * 6, 1)

    def test_events(self):
        events = pd.read_csv(ROOT / "events.csv")
        for name, item in self.series.items():
            e = events[events.series == name]
            self.assertEqual(
                e.month.tolist(), [row[0] for row in flags(item["history"])]
            )
            self.assertEqual(e.month.tolist(), [row[0] for row in item["events"]])
        self.assertEqual((events.series == "Volve").sum(), 8)

    def test_dashboard(self):
        self.assertEqual(len(self.series), 7)
        for name, item in self.series.items():
            t = self.tests[self.tests.series == name]
            self.assertEqual(t.month.tolist(), [row[0] for row in item["test"]])
            if len(t):
                np.testing.assert_allclose(
                    t[COLUMNS[1:]].to_numpy(), [row[1:] for row in item["test"]]
                )
        ElementTree.parse(ROOT / "docs/field.svg")

    def test_powerbi(self):
        for path in (ROOT / "PowerBI").rglob("*"):
            if (
                path.is_file()
                and ".pbi" not in path.parts
                and path.suffix in (".json", ".bim", ".pbip", ".pbism", ".pbir")
            ):
                json.loads(path.read_text(encoding="utf8"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
