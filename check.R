# The project's check: the poll results recomputed in R from results/polls.csv.
#   Rscript check.R
# Summary numbers and cycle means exactly; the sample-size fit with lm; the variance split with lme4 (crossed random
# intercepts for cycle and race, REML), which must agree with statsmodels' nested fit to within 1%.
suppressMessages({library(tidyverse); library(lme4)})
d <- read_csv("results/polls.csv", show_col_types = FALSE)
s <- read_csv("results/summary.csv", show_col_types = FALSE)
stopifnot(nrow(d) == s$polls, abs(sqrt(mean(d$error^2)) - s$rmse) < 1e-4, abs(sqrt(mean(d$sampling_se^2)) - s$rmse_if_only_sampling) < 1e-4,
          abs(100 * mean(d$outside_moe) - s$pct_outside_stated_moe) < 1e-3)
cy <- read_csv("results/by_cycle.csv", show_col_types = FALSE)
mine <- d |> group_by(cycle) |> summarise(m = mean(error)) |> inner_join(cy, by = "cycle")
stopifnot(nrow(mine) == nrow(cy), all(abs(mine$m - mine$mean_error) < 1e-4))
fit <- lm(I(error^2) ~ I(1 / samplesize), data = d)
ss <- read_csv("results/sample_size.csv", show_col_types = FALSE)
stopifnot(abs(sqrt(coef(fit)[1]) - ss$floor_rmse_from_fit[1]) < 1e-3, abs(coef(fit)[2] - ss$fit_k[1]) < 1e-2)
m <- lmer(error ~ 1 + (1 | cycle) + (1 | race_id), data = d, REML = TRUE)
vc <- as.data.frame(VarCorr(m))
r_var <- c(cycle = vc$vcov[vc$grp == "cycle"], race = vc$vcov[vc$grp == "race_id"], poll = vc$vcov[vc$grp == "Residual"])
py <- read_csv("results/variance.csv", show_col_types = FALSE)$variance
stopifnot(all(abs(r_var - py) / py < 0.01))
cat(sprintf("OK: %d polls; RMSE %.2f vs %.2f from sampling alone; %d cycle means, the sample-size fit and the variance split (cycle %.2f, race %.2f, poll %.2f) match in R\n",
            nrow(d), s$rmse, s$rmse_if_only_sampling, nrow(cy), r_var[1], r_var[2], r_var[3]))
