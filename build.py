"""Run with the pinned workbook to reimport, or without arguments for offline use."""

from engineering import COLUMNS, arps_next, distribution, flags
import sys, sqlite3, json, hashlib
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor

root = Path(__file__).resolve().parent
keys = ["well", "month"]
vol = ["oil", "gas", "water"]


def ingest(file):
    assert (
        hashlib.sha256(Path(file).read_bytes()).hexdigest()
        == "7e9f7056af9bb89e907ce1b05ec85090e611021e072b6ecd395b5641a0689da9"
    )
    source = pd.read_excel(file, sheet_name=None)
    d, m = source.values()
    d = d.query("FLOW_KIND=='production'").copy()
    assert len(d) == 9161 and not d.duplicated(["NPD_WELL_BORE_NAME", "DATEPRD"]).any()
    d["month"] = d.DATEPRD.dt.strftime("%Y-%m")
    with sqlite3.connect(":memory:") as con:
        raw = d[
            [
                "NPD_WELL_BORE_NAME",
                "month",
                "BORE_OIL_VOL",
                "BORE_GAS_VOL",
                "BORE_WAT_VOL",
            ]
        ].copy()
        raw.columns = ["well", "month", "o", "g", "w"]
        raw.to_sql("daily", con, index=False)
        sums = pd.read_sql((root / "production.sql").read_text(), con).set_index(keys)
    m.columns = ["well", "id", "year", "m", "hours", *vol, "gi", "wi"]
    m = m.dropna(subset=["well", "oil"]).copy()
    m["month"] = (
        m.year.astype(int).astype(str) + "-" + m.m.astype(int).astype(str).str.zfill(2)
    )
    actual = m.set_index(keys)[vol].astype(float).sort_index()
    diff = actual.subtract(sums, fill_value=0).abs()
    print("Max monthly differences", diff.max(), len(actual))
    assert diff.max().max() < 0.011
    m.set_index(keys)[["hours"]].astype(float).sort_index().to_csv(
        root / "onstream.csv"
    )
    actual.to_csv(root / "production.csv", float_format="%.2f")


def evaluate(d):
    # Expanding-window one-month forecasts. Training ends before each target.
    rows = []
    for i in range(len(d)):
        a = d.iloc[:i]
        if i < 6 or a.index[-6] + 6 != d.index[i]:
            continue
        q = a.rate.values[-6:]
        rows.append(
            [
                str(d.index[i]),
                d.rate.iloc[i],
                *q,
                a.cut.fillna(-1).iloc[-1],
                a.gas.iloc[-1] / a.index[-1].days_in_month,
            ]
        )
    out = []
    for i in range(18, len(rows)):
        train = np.array([r[1:] for r in rows[:i]])
        month, y, *x = rows[i]
        rf = RandomForestRegressor(n_estimators=80, min_samples_leaf=2, random_state=42)
        pred = rf.fit(train[:, 1:], train[:, 0]).predict([x])[0]
        log = np.log1p(x[:6])
        decline = np.expm1(log.mean() + 3.5 * min(0, np.polyfit(range(6), log, 1)[0]))
        fallback = min(x[:6]) <= 0
        fitted = [x[5]] * 3 if fallback else [arps_next(x[:6], b) for b in (0, 0.5, 1)]
        prior = d.rate.loc[d.index < pd.Period(month, freq="M")].to_numpy()
        out.append(
            [
                month,
                y,
                pred,
                x[5],
                max(0, decline),
                *fitted,
                *distribution(prior),
                int(fallback),
                train[:, 0].min(),
                train[:, 0].max(),
            ]
        )
    return out


if __name__ == "__main__":
    if len(sys.argv) > 1:
        ingest(sys.argv[1])
    d = pd.read_csv(root / "production.csv")
    assert len(d) == 311 and not d.duplicated(keys).any()
    assert abs(d.oil.sum() - 10037080.61) < 0.02, d.oil.sum()
    d["month"] = pd.PeriodIndex(d.month, freq="M")
    for well, g in d.groupby("well"):
        if (
            not g.month.is_monotonic_increasing
            or len(g) != g.month.max().ordinal - g.month.min().ordinal + 1
        ):
            raise ValueError(f"Check missing or unordered months for {well}")
    hours = pd.read_csv(root / "onstream.csv").set_index(keys).hours
    field = d.groupby("month")[vol].sum()
    field.groupby(field.index.year).sum().to_csv(
        root / "annual.csv", float_format="%.2f"
    )
    series = {}
    tests = []
    for name, a in [("Volve", field)] + [
        (k, g.set_index("month")[vol]) for k, g in d.groupby("well")
    ]:
        a = a.sort_index().copy()
        a["rate"] = a.oil * 6.28981077 / a.index.days_in_month
        a["cut"] = a.water / (a.water + a.oil)
        result = evaluate(a)
        tests.extend([[name, *r] for r in result])
        series[name] = dict(
            history=json.loads(
                a.reset_index()
                .assign(month=a.index.astype(str))
                .to_json(orient="values")
            ),
            test=result,
        )
        series[name]["events"] = flags(series[name]["history"])
        if name != "Volve":
            series[name]["hours"] = [float(hours.loc[name, str(m)]) for m in a.index]
        if result:
            print(
                name,
                len(result),
                np.abs(
                    np.array([r[2:8] for r in result])
                    - np.array([r[1:2] for r in result])
                ).mean(axis=0),
            )
    pd.DataFrame(tests, columns=["series", *COLUMNS]).to_csv(
        root / "backtest.csv", index=False
    )
    pd.DataFrame(
        [[name, *e] for name, a in series.items() for e in a["events"]],
        columns=["series", "month", "previous_bpd", "actual_bpd", "robust_score"],
    ).to_csv(root / "events.csv", index=False)
    if (root / "template.html").exists():
        (root / "PetroView-Volve.html").write_text(
            (root / "template.html")
            .read_text(encoding="utf8")
            .replace("__DATA__", json.dumps(series, allow_nan=False)),
            encoding="utf8",
        )
