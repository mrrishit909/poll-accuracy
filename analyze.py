"""Steps 2-5: how wrong are election polls, why, and does averaging fix it?

    ./venv/bin/python analyze.py   -> results/polls.csv, summary.csv, by_cycle.csv, sample_size.csv, variance.csv,
                                     averaging.csv, by_type.csv

Polls: FiveThirtyEight's pollster-ratings raw_polls (taken 1 to 61 days before the election, cycles 1998-2022),
general elections for president, Senate, governor and House with a Democrat (candidate 1) against a Republican
(candidate 2). error = poll margin - actual margin, in points of D minus R, so a positive error overstated the Democrat.
A poll's own sampling error of the margin is sqrt((p1 + p2 - (p1 - p2)^2) / n), the margin of error 1.96 times that.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

HERE = Path(__file__).parent
R = HERE / "results"
TYPES = {"Pres-G": "President", "Sen-G": "Senate", "Gov-G": "Governor", "House-G": "House"}


def main():
    R.mkdir(exist_ok=True)
    d = pd.read_csv(HERE / "data" / "raw" / "raw_polls.csv")
    d = d[d["type_simple"].isin(TYPES) & (d["cand1_party"] == "DEM") & (d["cand2_party"] == "REP")].copy()
    d["office"] = d["type_simple"].map(TYPES)
    d["error"] = d["margin_poll"] - d["margin_actual"]
    p1, p2 = d["cand1_pct"] / 100, d["cand2_pct"] / 100
    d["sampling_se"] = 100 * np.sqrt((p1 + p2 - (p1 - p2) ** 2) / d["samplesize"])
    d["outside_moe"] = d["error"].abs() > 1.96 * d["sampling_se"]
    cols = ["poll_id", "race_id", "cycle", "location", "office", "pollster", "methodology", "partisan", "polldate",
            "time_to_election", "samplesize", "margin_poll", "margin_actual", "error", "sampling_se", "outside_moe"]
    d[cols].to_csv(R / "polls.csv", index=False)

    rmse = np.sqrt((d["error"] ** 2).mean())
    expected = np.sqrt((d["sampling_se"] ** 2).mean())
    pd.DataFrame([{"polls": len(d), "races": d["race_id"].nunique(), "cycles": d["cycle"].nunique(),
                   "mean_error": d["error"].mean(), "mean_abs_error": d["error"].abs().mean(), "rmse": rmse,
                   "rmse_if_only_sampling": expected, "ratio": rmse / expected,
                   "pct_outside_stated_moe": 100 * d["outside_moe"].mean()}]).round(4).to_csv(R / "summary.csv", index=False)

    d.groupby("office").agg(polls=("error", "size"), mean_error=("error", "mean"), mean_abs_error=("error", lambda s: s.abs().mean()),
                            pct_outside_moe=("outside_moe", lambda s: 100 * s.mean())).round(3).reset_index().to_csv(R / "by_type.csv", index=False)

    # bias by cycle, with standard errors clustered by race (polls of one race are not independent)
    rows = []
    for cyc, g in d.groupby("cycle"):
        if g["race_id"].nunique() < 10:
            continue
        m = smf.ols("error ~ 1", g).fit(cov_type="cluster", cov_kwds={"groups": g["race_id"]})
        rows.append({"cycle": cyc, "polls": len(g), "races": g["race_id"].nunique(), "mean_error": m.params["Intercept"],
                     "lo95": m.conf_int().loc["Intercept", 0], "hi95": m.conf_int().loc["Intercept", 1], "p": m.pvalues["Intercept"]})
    pd.DataFrame(rows).round(4).to_csv(R / "by_cycle.csv", index=False)

    # does error shrink with sample size as 1/n says? squared error = floor + k / n
    d["inv_n"] = 1 / d["samplesize"]
    m = smf.ols("I(error ** 2) ~ inv_n", d).fit(cov_type="cluster", cov_kwds={"groups": d["race_id"]})
    bins = pd.qcut(d["samplesize"], 6)
    ss = d.groupby(bins, observed=True).agg(polls=("error", "size"), median_n=("samplesize", "median"),
                                            rmse=("error", lambda s: np.sqrt((s ** 2).mean())),
                                            rmse_if_only_sampling=("sampling_se", lambda s: np.sqrt((s ** 2).mean()))).reset_index(drop=True)
    ss["floor_rmse_from_fit"] = np.sqrt(m.params["Intercept"])
    ss["fit_k"] = m.params["inv_n"]
    ss.round(4).to_csv(R / "sample_size.csv", index=False)

    # where the error lives: a mixed model with random intercepts for the election cycle and for the race (nested)
    mm = smf.mixedlm("error ~ 1", d, groups=d["cycle"], re_formula="1", vc_formula={"race": "0 + C(race_id)"}).fit(reml=True)
    comps = {"election cycle (every race that year)": float(mm.cov_re.iloc[0, 0]), "race (every poll of one contest)": float(mm.vcomp[0]),
             "the individual poll": float(mm.scale)}
    v = pd.DataFrame({"level": list(comps), "variance": list(comps.values())})
    v["share"] = v["variance"] / v["variance"].sum()
    v["sd_points"] = np.sqrt(v["variance"])
    v.round(4).to_csv(R / "variance.csv", index=False)

    # averaging: for races with 10+ polls, the error of an average of k randomly chosen polls
    rng = np.random.default_rng(538)
    big = d.groupby("race_id").filter(lambda g: len(g) >= 10)
    out = []
    for k in [1, 2, 3, 5, 10]:
        errs = [abs(rng.choice(g["error"].values, k, replace=False).mean()) for _, g in big.groupby("race_id") for _ in range(20)]
        out.append({"polls_averaged": k, "races": big["race_id"].nunique(), "mean_abs_error": np.mean(errs)})
    pd.DataFrame(out).round(4).to_csv(R / "averaging.csv", index=False)

    for f in ["summary", "by_type", "by_cycle", "sample_size", "variance", "averaging"]:
        print(f"== {f}\n", pd.read_csv(R / f"{f}.csv").to_string(index=False))


if __name__ == "__main__":
    main()
