"""Summarize the preregistered results and make a standalone figure and Canvas."""

import json
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent
NAMES = {"company": "Şirket", "region": "İlçe", "product": "Ürün", "customer": "Mağaza"}
MODES = {
    "normalized": "Normalize hedef · karekök ağırlık",
    "nominal_same_weights": "USD hedef · aynı ağırlık",
    "nominal_equivalent_weights": "USD hedef · eşdeğer kayıp ağırlığı",
}
YEARS = ("2020", "2021", "2022", "2023")
OUTER = YEARS[1:]


def read(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def pooled(rows):
    n = sum(row["n"] for row in rows)
    actual = sum(row["actual_usd"] for row in rows)
    absolute = sum(row["absolute_error_usd"] for row in rows)
    squared = sum(row["sse_usd2"] for row in rows)
    signed = sum(row["signed_error_usd"] for row in rows)
    return {
        "n": n, "actual_usd": actual, "wape_percent": 100 * absolute / actual,
        "mae_usd": absolute / n, "rmse_usd": math.sqrt(squared / n),
        "bias_percent": 100 * signed / actual,
    }


def mean(values):
    return sum(values) / len(values)


def summary(data, spec):
    result = {"units": "WAPE and bias are percent; MAE and RMSE are USD", "scopes": {}, "product_targets": {}}
    for scope, years in data["reports"].items():
        variants = {}
        selectors = {
            "reference": [years[y]["reference"]["validation_usd"] for y in OUTER],
            "seasonal_naive": [years[y]["seasonal_naive"] for y in OUTER],
            "nested_fixed": [data["nested_fixed_choice"][scope][y]["outer_validation"] for y in OUTER],
        }
        if scope != "company":
            selectors["nested_early"] = [years[y]["outer_early_stopping"]["validation_usd"] for y in OUTER]
        for name, items in years[OUTER[0]]["curves"].items():
            variants[name] = {}
            for key in items:
                entries = [years[y]["curves"][name][key] for y in OUTER]
                variants[name][key] = {
                    "outer": pooled([e["validation_usd"] for e in entries]),
                    "apparent_train": pooled([e["train_usd"] for e in entries]),
                    "outer_wape_each": {y: e["validation_usd"]["wape_percent"]
                                        for y, e in zip(OUTER, entries, strict=True)},
                }
                if scope != "company":
                    variants[name][key]["native_mean"] = {
                        k: mean([e[k] for e in entries]) for k in ("train_loss", "validation_loss")
                    }
        result["scopes"][scope] = {
            "outer": {key: pooled(rows) for key, rows in selectors.items()},
            "curves": variants,
            "wape_each": {name: dict(zip(OUTER, [r["wape_percent"] for r in rows], strict=True))
                          for name, rows in selectors.items()},
            "fixed_choices": {y: data["nested_fixed_choice"][scope][y]["choice"] for y in OUTER},
        }
        if scope != "company":
            s = result["scopes"][scope]
            s["early_counts"] = {
                y: {"selected": years[str(int(y) - 1)]["inner_early_stopping"]["best_tree_count"],
                    "inspected": years[str(int(y) - 1)]["inner_early_stopping"]["evaluated_tree_count"]}
                for y in OUTER
            }
            ref = spec["catboost"]["reference"]
            s["loss_gap_each"] = {
                y: years[y]["reference"]["validation_loss"] - years[y]["reference"]["train_loss"]
                for y in YEARS
            }
            ref_check = years[YEARS[0]]["reference_max_abs_difference_usd"]
            assert ref_check is not None and ref_check <= 1e-6
            for y in YEARS:
                row = years[y]
                assert row["curves"]["iteration"][str(ref["iterations"])] == row["reference"]
                assert row["reference"]["validation_usd"]["n"] == row["series"] * 12
                assert len(row["tree_logs"]["validation"]["MAE"]) == max(spec["catboost"]["iteration_curve"])
    for mode in MODES:
        entries = [data["reports"]["product"][y]["product_target"][mode] for y in OUTER]
        result["product_targets"][mode] = {
            "all": pooled([e["metrics"]["validation_usd"] for e in entries]),
            "top10pct": pooled([e["groups"]["top10pct"] for e in entries]),
            "others": pooled([e["groups"]["others"] for e in entries]),
            "top_each": {
                y: e["groups"]["top10pct"] | {"series": e["groups"]["top_count"],
                    "actual_share_percent": e["groups"]["top_actual_share_percent"]}
                for y, e in zip(OUTER, entries, strict=True)
            },
        }
    scores = result["product_targets"]
    assert len({(x["top10pct"]["n"], x["top10pct"]["actual_usd"]) for x in scores.values()}) == 1
    return result


def figure(data, overview):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MaxNLocator

    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False,
                         "axes.spines.right": False, "axes.titleweight": "bold"})
    fig, axes = plt.subplots(4, 2, figsize=(12, 12.8), layout="constrained")
    fig.suptitle("Iowa · Eğitim ve doğrulama performansı", fontsize=18, fontweight="bold")
    colors = ("#166b73", "#9a4731")
    for row, scope in enumerate(("region", "product", "customer", "company")):
        ax, other = axes[row]
        variants = overview["scopes"][scope]["curves"]
        if scope != "company":
            full = data["reports"][scope]
            x = range(1, len(full[OUTER[0]]["tree_logs"]["learn"]["MAE"]) + 1)
            for source, label, col in zip(("learn", "validation"), ("Eğitim", "Doğrulama"), colors, strict=True):
                trails = [full[y]["tree_logs"][source]["MAE"] for y in OUTER]
                ax.plot(x, [mean(v) for v in zip(*trails, strict=True)], label=label, color=col)
            ax.axvline(100, color="#52656c", linestyle="--", linewidth=1, label="Aşama 5 · 100 ağaç")
            ax.set(title=f"{NAMES[scope]} · Ağaç sayısı ve MAE", xlabel="Ağaç sayısı",
                   ylabel="Ağırlıklı normalize MAE")
        else:
            d = variants["damping"]
            values = [float(k) for k in d]
            ax.plot(values, [a["apparent_train"]["wape_percent"] for a in d.values()],
                    "o-", color=colors[0], label="Eğitime görünür uyum")
            ax.plot(values, [a["outer"]["wape_percent"] for a in d.values()],
                    "o-", color=colors[1], label="Doğrulama")
            ax.set(title="Şirket · Sönüm katsayısı ve WAPE", xlabel="Sönüm katsayısı", ylabel="WAPE (%)")
            ax.set_xticks(values)
        ax.legend(frameon=False, fontsize=8)
        history = variants["history"]
        keys = [int(k) for k in history]
        other.plot(keys, [h["outer"]["wape_percent"] for h in history.values()],
                   "o-", color=colors[1], label="Birleşik doğrulama")
        for year, style in zip(OUTER, (":", "--", "-."), strict=True):
            other.plot(keys, [h["outer_wape_each"][year] for h in history.values()],
                       linestyle=style, color="#56737d", alpha=.8, label=year)
        other.set(title=f"{NAMES[scope]} · Eğitim geçmişi ve WAPE", xlabel="Eğitim geçmişi (ay)",
                  ylabel="Doğrulama WAPE (%)")
        other.set_xticks(keys)
        other.yaxis.set_major_locator(MaxNLocator(5))
        other.legend(frameon=False, fontsize=8, ncols=2)
        for axis in (ax, other):
            axis.grid(axis="y", alpha=.22)
    fig.supxlabel("Kaynak · Iowa aylık geliştirme paneli, 2021–2023 dış doğrulama yılları. "
                  "Normalize MAE için yıl ortalaması, birleşik WAPE için ciro ağırlıklı hesap.",
                  fontsize=9)
    fig.savefig(OUT / "egri-ozeti.png", dpi=180)
    plt.close(fig)


def formatted(x, digits=2):
    return f"{x:,.{digits}f}".translate(str.maketrans(".,", ",."))


def canvas_data(data, overview, spec):
    rows = {}
    for scope, years in data["reports"].items():
        rows[scope] = {}
        for year, point in years.items():
            graphs = {}
            for axis, values in point["curves"].items():
                graphs[axis] = {
                    "keys": list(values),
                    "train": [value["train_usd"]["wape_percent"] for value in values.values()],
                    "val": [value["validation_usd"]["wape_percent"] for value in values.values()],
                    "table": [[key, formatted(value["train_usd"]["wape_percent"]),
                               formatted(value["validation_usd"]["wape_percent"]),
                               formatted(value["validation_usd"]["mae_usd"]),
                               formatted(value["validation_usd"]["rmse_usd"])]
                              for key, value in values.items()],
                }
            record = {"graphs": graphs}
            if scope != "company":
                steps = spec["catboost"]["iteration_curve"]
                record["native"] = {
                    "keys": list(map(str, steps)),
                    "train": [point["tree_logs"]["learn"]["MAE"][i - 1] for i in steps],
                    "val": [point["tree_logs"]["validation"]["MAE"][i - 1] for i in steps],
                }
            rows[scope][year] = record
    effectiveness = {}
    for scope, report in overview["scopes"].items():
        summary_rows = []
        for name, label in (("reference", "Aşama 5 ayarı"), ("seasonal_naive", "Seasonal Naive"),
                            ("nested_fixed", "İç yılın seçtiği sabit ayar"),
                            ("nested_early", "İç yılın seçtiği ağaç sayısı")):
            if name in report["outer"]:
                m = report["outer"][name]
                summary_rows.append([label, formatted(m["wape_percent"]), formatted(m["mae_usd"]),
                                     formatted(m["rmse_usd"]), formatted(m["bias_percent"])])
        effectiveness[scope] = summary_rows
    product = [[label, cat, formatted(o["wape_percent"]), formatted(o["rmse_usd"]),
                formatted(o["bias_percent"])]
               for mode, label in MODES.items()
               for cat, o in (("En yüksek cirolu %10", overview["product_targets"][mode]["top10pct"]),
                              ("Diğer SKU’lar", overview["product_targets"][mode]["others"]))]
    return {"scopes": NAMES, "data": rows, "product": product, "effectiveness": effectiveness}


CANVAS = '''
import { Divider, H1, H2, LineChart, Row, Select, Stack, Table, Text, useState } from "cursor/canvas";

const source = __DATA__;
type Scope = keyof typeof source.scopes;
type Year = keyof typeof source.data.region;
type Curve = { keys: string[]; train: number[]; val: number[]; table?: string[][] };
const axes: Record<string, { title: string; unit: string }> = {
  iteration: { title: "Ağaç sayısı ve USD WAPE", unit: "Ağaç sayısı" },
  depth: { title: "Ağaç derinliği ve USD WAPE", unit: "Ağaç derinliği" },
  l2: { title: "L2 düzenlileştirme ve USD WAPE", unit: "L2 katsayısı" },
  history: { title: "Eğitim geçmişi ve USD WAPE", unit: "Eğitim geçmişi (ay)" },
  damping: { title: "Reel düzey sönümü ve USD WAPE", unit: "Sönüm katsayısı" },
};

function CurvePlot({ title, x, y, suffix, fit, curve }: {
  title: string; x: string; y: string; suffix?: string; fit: string; curve: Curve;
}) {
  return <Stack gap={8}>
    <H2>{title}</H2>
    <Text>X ekseni {x}. Y ekseni {y}.</Text>
    <LineChart categories={curve.keys} series={[
      { name: fit, data: curve.train, tone: "info" },
      { name: "Doğrulama", data: curve.val, tone: "warning" },
    ]} beginAtZero={false} height={235} valueSuffix={suffix} />
  </Stack>;
}

export default function IowaDirectOverfit() {
  const [scope, setScope] = useState<Scope>("product");
  const [year, setYear] = useState<Year>("2023");
  const picked = source.data[scope][year] as {
    native?: Curve; graphs: Record<string, Curve>;
  };
  const fit = scope === "company" ? "Eğitime görünür uyum" : "Eğitim";
  return <Stack gap={20} style={{ maxWidth: 1060, margin: "0 auto", padding: 24 }}>
    <H1>Iowa aşırı uyum denetimi</H1>
    <Text>Ayar seçimi önceki yılda yapıldı. 2021–2023 dış sonuçları geliştirme kanıtıdır.</Text>
    <Row gap={12}>
      <Stack gap={4}><Text>Kapsam</Text><Select value={scope} onChange={(v) => setScope(v as Scope)}
        options={Object.entries(source.scopes).map(([value, label]) => ({ value, label }))} /></Stack>
      <Stack gap={4}><Text>Doğrulama yılı</Text><Select value={year} onChange={(v) => setYear(v as Year)}
        options={Object.keys(source.data.region).map((value) => ({ value, label: value }))} /></Stack>
    </Row>
    <H2>Birleşik dış doğrulama · 2021–2023</H2>
    <Table headers={["Yöntem", "WAPE (%)", "MAE (USD)", "RMSE (USD)", "Bias (%)"]}
      rows={source.effectiveness[scope]} striped />
    <Divider />
    <Text>Kaynak · Iowa aylık geliştirme paneli ve aynı yılın kohortu. Panel {year} Ocak–Aralık doğrulamasını gösteriyor.</Text>
    {picked.native && <CurvePlot title="Ağaç sayısı ve CatBoost eğitim kaybı" x="ağaç sayısı"
      y="ağırlıklı normalize MAE (boyutsuz)" fit={fit} curve={picked.native} />}
    {Object.entries(picked.graphs).map(([axis, curve]) => <Stack key={axis} gap={10}>
      <CurvePlot title={axes[axis].title} x={axes[axis].unit} y="nominal USD üzerinden hesaplanan WAPE (%)"
        suffix="%" fit={fit} curve={curve} />
      {curve.table && <Table headers={[axes[axis].unit, "Eğitim WAPE (%)", "Doğrulama WAPE (%)",
        "Doğrulama MAE (USD)", "Doğrulama RMSE (USD)"]} rows={curve.table} striped />}
    </Stack>)}
    {scope === "company" && <Text>Eğitim eğrisi, kestirilen geçmiş satışların yeniden kurulmasından gelir.</Text>}
    {scope === "product" && <>
      <Divider /><H2>Hedef normalizasyonu · 2021–2023</H2>
      <Text>SKU grupları tahmin öncesindeki 12 aylık cirodan oluşturuldu. Dış skorlar nominal USD üzerinden hesaplandı.</Text>
      <Table headers={["Hedef ve ağırlık", "Kohort", "WAPE (%)", "RMSE (USD)", "Bias (%)"]}
        rows={source.product} striped />
    </>}
  </Stack>;
}
'''


def main():
    data, spec = read("results.json"), read("protocol.json")
    overview = summary(data, spec)
    with (OUT / "summary.json").open("x", encoding="utf-8") as handle:
        json.dump(overview, handle, indent=2, ensure_ascii=False, allow_nan=False)
        handle.write("\n")
    encoded = json.dumps(canvas_data(data, overview, spec), separators=(",", ":"), ensure_ascii=False)
    with (OUT / "iowa-dogrudan-overfitting.canvas.tsx").open("x", encoding="utf-8") as handle:
        handle.write(CANVAS.replace("__DATA__", encoded))
    figure(data, overview)


if __name__ == "__main__":
    main()
