# How wrong are election polls, and why?

Every poll comes with a margin of error. This project checks that promise against 17,226 general-election polls from
1998 to 2022, each with the result it was trying to predict. It asks:
- how big the real errors are;
- why they don't shrink with bigger samples;
- why averaging many polls helps less than you'd expect.

Build log: https://mrrishit909.github.io/projects/poll-accuracy/

## Data

FiveThirtyEight's pollster-ratings database (`raw_polls.csv` on their GitHub; it does not include 2024):
- polls taken 1–61 days before the election, with the actual result;
- kept here: Democrat-vs-Republican races for president, Senate, governor and House.

That gives 17,226 polls of 2,135 races in 25 cycles.

The error is the poll margin minus the actual margin, in points of D minus R, so a positive error overstated the
Democrat. A poll's own sampling error of the margin is √((p₁ + p₂ − (p₁ − p₂)²) / n). Its stated margin of error is
1.96 times that.

## Steps

| Step | File | What it does |
|---|---|---|
| 1 | `download.py` | the polls file |
| 2-5 | `analyze.py` | errors against each poll's own margin of error; sample size; a mixed model of where error lives; bias by cycle (clustered by race); averaging |
| 6 | `check.R` | everything recomputed in R (lm, lme4) |
| 7 | `charts.py` | charts |

## Results

**Twice the advertised error.** Polls miss the final margin by 7.0 points (RMSE). If sampling were the only error, it
would be 3.7. And 29% of polls miss by more than their own margin of error, where 5% would be expected.

![vs moe](charts/01_vs_moe.png)

**A floor that sample size can't remove.** Error falls from 8.7 points for polls of about 400 people to 6.1 for about
1,300. But a fit of squared error against 1/n leaves a floor of 4.7 points that would remain at any sample size.

![sample size](charts/02_sample_size.png)

**Where the error lives.** A mixed model with random effects for the election year and for the race splits the
variance of poll errors:

| Level | Share | SD |
|---|---|---|
| shared by every poll of the same race | 50% | 5.5 pts |
| the individual poll | 38% | 4.8 pts |
| shared by every race that year | 12% | 2.7 pts |

![variance](charts/03_variance.png)

**So averaging stops helping.** In 473 races with 10 or more polls, averaging 10 polls cuts the typical miss from
5.3 to 4.0 points. With independent errors it would fall to 1.7.

![averaging](charts/05_averaging.png)

**The direction changes.** The average error by cycle, with confidence intervals clustered by race:
- polls overstated **Republicans** in 1998 (−5.7 points) and 2012 (−2.6);
- they overstated **Democrats** in 2014 (+3.3), 2016 (+3.6) and 2020 (+4.8).

![cycles](charts/04_cycles.png)

## The check

`check.R` recomputes everything in R from `results/polls.csv`:
- the summary (RMSE, expected RMSE, share outside the margin of error);
- every cycle's mean;
- the sample-size fit (`lm`);
- the variance split, with `lme4` crossed random effects, which agrees with statsmodels' nested fit to within 1%.

## Not done

- 2024 is not in the database.
- No adjustment for pollster quality or house effects; methodology is left for later.
- Races with one poll count the same as heavily polled ones in the overall error.
