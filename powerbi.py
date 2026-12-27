"""Create a portable PBIP report with embedded monthly observations and test predictions."""

from pathlib import Path
import json, csv

base = Path(__file__).resolve().parent
root = base / "PowerBI"
report = "PetroView.Report/"
model = "PetroView.SemanticModel/"


def save(name, data):
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2), encoding="utf8")


save(
    "PetroView.pbip",
    dict(
        version="1.0",
        artifacts=[dict(report=dict(path=report[:-1]))],
        settings=dict(enableAutoRecovery=True),
    ),
)
save(
    report + "definition.pbir",
    dict(version="4.0", datasetReference=dict(byPath=dict(path="../" + model[:-1]))),
)
save(model + "definition.pbism", dict(version="1.0", settings={}))


def table(name, file, measures):
    with (base / file).open() as f:
        names, *rows = csv.reader(f)
    cols = [
        dict(
            name=k,
            sourceColumn=k,
            dataType="string" if i < 2 else "double",
            summarizeBy="none",
        )
        for i, k in enumerate(names)
    ]
    literals = [
        "{" + ",".join(json.dumps(v) if i < 2 else v for i, v in enumerate(row)) + "}"
        for row in rows
    ]
    typ = ", ".join(
        k + " = " + ("text" if i < 2 else "number") for i, k in enumerate(names)
    )
    expr = "#table(type table [" + typ + "],{" + ",".join(literals) + "})"
    part = dict(name=name, mode="import", source=dict(type="m", expression=expr))
    return dict(
        name=name,
        columns=cols,
        partitions=[part],
        measures=[
            dict(
                name=k,
                expression=v,
                formatString="0.0%" if k == "Water cut" else "#,0.00",
            )
            for k, v in measures.items()
        ],
    )


p = table(
    "Production",
    "production.csv",
    {
        "Oil bbl": "SUM(Production[oil])*6.28981077",
        "Gas Sm3": "SUM(Production[gas])",
        "Water Sm3": "SUM(Production[water])",
        "Water cut": "DIVIDE(SUM(Production[water]),SUM(Production[water])+SUM(Production[oil]))",
    },
)
f = table(
    "Tests",
    "backtest.csv",
    {
        n: "CALCULATE(MAX(Tests[" + k + ']),Tests[series]="Volve")'
        for n, k in [
            ("Measured", "actual"),
            ("Forest forecast", "forest"),
            ("Persistence", "flat"),
            ("Log trend", "decline"),
            ("Arps exponential", "exponential"),
            ("Arps hyperbolic", "hyperbolic"),
            ("Arps harmonic", "harmonic"),
            ("Lower P10", "p10"),
            ("Median P50", "p50"),
            ("Upper P90", "p90"),
        ]
    },
)
save(
    model + "model.bim",
    dict(
        compatibilityLevel=1600,
        model=dict(
            culture="en-US", tables=[p, f], defaultPowerBIDataSourceVersion="powerBI_V3"
        ),
    ),
)
prefix = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"


def doc(kind, ver="1.0.0", **kw):
    return {"$schema": prefix + kind + "/" + ver + "/schema.json", **kw}


folder = report + "definition/"
save(folder + "version.json", doc("versionMetadata", version="2.0.0"))
save(
    folder + "report.json",
    doc(
        "report",
        "2.0.0",
        themeCollection=dict(
            baseTheme=dict(
                name="CY24SU06", reportVersionAtImport="5.55", type="SharedResources"
            )
        ),
    ),
)
pages = ["ac13435fca78d45b103a", "effd523456acde101205"]
save(
    folder + "pages/pages.json",
    doc("pagesMetadata", pageOrder=pages, activePageName=pages[0]),
)
for i, title in enumerate(
    ["Volve production by month and producer", "Field forecast test in bbl per day"]
):
    page = folder + "pages/" + pages[i] + "/"
    save(
        page + "page.json",
        doc(
            "page",
            "2.0.0",
            name=pages[i],
            displayName=title,
            displayOption="FitToPage",
            height=720,
            width=1280,
        ),
    )
    entity = "Tests" if i else "Production"

    def proj(k):
        kind = "Column" if k in ("month", "well") else "Measure"
        return dict(
            field={
                kind: dict(Expression=dict(SourceRef=dict(Entity=entity)), Property=k)
            },
            queryRef=entity + "." + k,
            nativeQueryRef=k,
        )

    def visual(num, kind, x, y, w, h, roles):
        key = "%020x" % (10 * i + num)
        state = {
            k: dict(projections=[proj(n) for n in names]) for k, names in roles.items()
        }
        visual = dict(
            visualType=kind, query=dict(queryState=state), drillFilterOtherVisuals=True
        )
        save(
            page + "visuals/" + key + "/visual.json",
            doc(
                "visualContainer",
                "2.1.0",
                name=key,
                position=dict(x=x, y=y, width=w, height=h, z=num, tabOrder=num),
                visual=visual,
            ),
        )

    if not i:
        visual(1, "slicer", 16, 20, 220, 310, {"Values": ["well"]})
        visual(
            2,
            "lineChart",
            250,
            20,
            1010,
            310,
            {"Category": ["month"], "Y": ["Oil bbl"]},
        )
        visual(
            3,
            "tableEx",
            16,
            360,
            620,
            330,
            {"Values": ["well", "Oil bbl", "Gas Sm3", "Water Sm3", "Water cut"]},
        )
        visual(
            4,
            "lineChart",
            650,
            360,
            610,
            330,
            {"Category": ["month"], "Y": ["Water cut"]},
        )
    else:
        visual(
            1,
            "lineChart",
            15,
            20,
            1250,
            390,
            {
                "Category": ["month"],
                "Y": ["Measured", "Forest forecast", "Persistence", "Log trend"],
            },
        )
        visual(
            2,
            "tableEx",
            15,
            420,
            1250,
            280,
            {
                "Values": [
                    "month",
                    "Measured",
                    "Forest forecast",
                    "Persistence",
                    "Log trend",
                    "Arps exponential",
                    "Arps hyperbolic",
                    "Arps harmonic",
                    "Lower P10",
                    "Median P50",
                    "Upper P90",
                ]
            },
        )
