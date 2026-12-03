# =============================================================================
# Did dropping forward guidance shift market attention from the Fed to data?
# Event-study / difference-in-differences analysis of daily Treasury yields,
# FOMC announcement days vs. CPI and payroll release days, before and after
# the June 17, 2026 FOMC meeting (first meeting chaired by Kevin Warsh, first
# statement without forward guidance).
#
# Data sources
#   Yields, S&P 500, VIX : FRED (DGS2, DGS3MO, DGS10, SP500, VIXCLS)
#   FOMC dates           : Federal Reserve Board, FOMC meeting calendars
#   CPI release dates    : ALFRED vintage dates for CPIAUCSL
#   Jobs release dates   : ALFRED vintage dates for PAYEMS
#   Statement texts      : Federal Reserve Board press releases
#
# Input file  : data/fred.csv (yields in bp, S&P index rounded, VIX x10)
# Run         : Rscript warsh_fg_study.R      (from the study/ folder)
# Packages    : sandwich, lmtest, ggplot2
# =============================================================================

suppressPackageStartupMessages({
  library(sandwich); library(lmtest); library(ggplot2)
})
set.seed(20261019)
dir.create("out", showWarnings = FALSE)
dir.create("fig", showWarnings = FALSE)

# ---------------------------------------------------------------------------
# 1. Market data
# ---------------------------------------------------------------------------
raw <- read.csv("data/fred.csv", colClasses = "character")
num <- function(x) suppressWarnings(as.numeric(x))
d <- data.frame(
  date = as.Date(raw$d, "%y%m%d"),
  y2   = num(raw$y2),          # 2-year yield, basis points
  y3m  = num(raw$y3m),         # 3-month yield, bp
  y10  = num(raw$y10),         # 10-year yield, bp
  sp   = num(raw$sp),          # S&P 500 close
  vix  = num(raw$vix10) / 10   # VIX close
)
d <- d[order(d$date), ]
lag1 <- function(x) c(NA, head(x, -1))

d$dy2   <- d$y2  - lag1(d$y2)     # daily change, bp
d$dy3m  <- d$y3m - lag1(d$y3m)
d$dy10  <- d$y10 - lag1(d$y10)
d$ret   <- 1e4 * (log(d$sp) - log(lag1(d$sp)))   # S&P log return, bp
d$vix_l <- lag1(d$vix)                            # previous day's VIX

# ---------------------------------------------------------------------------
# 2. Event calendar
# ---------------------------------------------------------------------------
fomc <- data.frame(
  date = as.Date(c(
    "2022-01-26","2022-03-16","2022-05-04","2022-06-15","2022-07-27","2022-09-21","2022-11-02","2022-12-14",
    "2023-02-01","2023-03-22","2023-05-03","2023-06-14","2023-07-26","2023-09-20","2023-11-01","2023-12-13",
    "2024-01-31","2024-03-20","2024-05-01","2024-06-12","2024-07-31","2024-09-18","2024-11-07","2024-12-18",
    "2025-01-29","2025-03-19","2025-05-07","2025-06-18","2025-07-30","2025-09-17","2025-10-29","2025-12-10",
    "2026-01-28","2026-03-18","2026-04-29","2026-06-17","2026-07-29","2026-09-16")),
  # change in the target range at the meeting, bp
  move = c(0,25,50,75,75,75,75,50,
           25,25,25,0,25,0,0,0,
           0,0,0,0,0,-50,-25,-25,
           0,0,0,0,0,-25,-25,-25,
           0,0,0,0,0,25),
  # statement length (words, excluding vote tally) from the Fed's press releases
  words = c(388,277,324,290,271,272,333,333,
            292,326,292,302,294,296,302,313,
            290,284,362,298,304,288,274,279,
            262,294,269,251,251,267,281,300,
            225,240,247,144,180,144)
)
fomc$sep <- as.integer(format(fomc$date, "%m") %in% c("03","06","09","12"))
fomc$guidance <- as.integer(fomc$date < as.Date("2026-06-17"))

cpi_dates <- as.Date(c(
  "2022-01-12","2022-02-10","2022-03-10","2022-04-12","2022-05-11","2022-06-10","2022-07-13","2022-08-10",
  "2022-09-13","2022-10-13","2022-11-10","2022-12-13","2023-01-12","2023-02-14","2023-03-14","2023-04-12",
  "2023-05-10","2023-06-13","2023-07-12","2023-08-10","2023-09-13","2023-10-12","2023-11-14","2023-12-12",
  "2024-01-11","2024-02-13","2024-03-12","2024-04-10","2024-05-15","2024-06-12","2024-07-11","2024-08-14",
  "2024-09-11","2024-10-10","2024-11-13","2024-12-11","2025-01-15","2025-02-12","2025-03-12","2025-04-10",
  "2025-05-13","2025-06-11","2025-07-15","2025-08-12","2025-09-11","2025-10-24","2025-12-18","2026-01-13",
  "2026-02-13","2026-03-11","2026-04-10","2026-05-12","2026-06-10","2026-07-14","2026-08-12","2026-09-11",
  "2026-10-14"))
jobs_dates <- as.Date(c(
  "2022-01-07","2022-02-04","2022-03-04","2022-04-01","2022-05-06","2022-06-03","2022-07-08","2022-08-05",
  "2022-09-02","2022-10-07","2022-11-04","2022-12-02","2023-01-06","2023-02-03","2023-03-10","2023-04-07",
  "2023-05-05","2023-06-02","2023-07-07","2023-08-04","2023-09-01","2023-10-06","2023-11-03","2023-12-08",
  "2024-01-05","2024-02-02","2024-03-08","2024-04-05","2024-05-03","2024-06-07","2024-07-05","2024-08-02",
  "2024-09-06","2024-10-04","2024-11-01","2024-12-06","2025-01-10","2025-02-07","2025-03-07","2025-04-04",
  "2025-05-02","2025-06-06","2025-07-03","2025-08-01","2025-09-05","2025-11-20","2025-12-16","2026-01-09",
  "2026-02-11","2026-03-06","2026-04-03","2026-05-08","2026-06-05","2026-07-02","2026-08-07","2026-09-04",
  "2026-10-02"))

TREAT <- as.Date("2026-06-17")
d$fomc <- as.integer(d$date %in% fomc$date)
d$cpi  <- as.integer(d$date %in% cpi_dates)
d$jobs <- as.integer(d$date %in% jobs_dates)
d$data <- as.integer(d$cpi == 1 | d$jobs == 1)
d$sep  <- as.integer(d$date %in% fomc$date[fomc$sep == 1])
d$post <- as.integer(d$date >= TREAT)
d$type <- ifelse(d$fomc == 1, "FOMC", ifelse(d$data == 1, "Data", "Ordinary"))

stopifnot(all(fomc$date %in% d$date), all(cpi_dates %in% d$date), all(jobs_dates %in% d$date))

s <- subset(d, date >= as.Date("2022-01-03") & !is.na(dy2))
s$a2  <- abs(s$dy2); s$a3m <- abs(s$dy3m); s$a10 <- abs(s$dy10)
cat("Sample:", format(min(s$date)), "to", format(max(s$date)), " N =", nrow(s), "\n")
cat("Overlap days (FOMC and data release same day):",
    paste(format(s$date[s$fomc == 1 & s$data == 1]), collapse = ", "), "\n")

# ---------------------------------------------------------------------------
# 3. Descriptive table: mean |change| by day type and period
# ---------------------------------------------------------------------------
desc_row <- function(x, v) c(N = sum(!is.na(x[[v]])), Mean = mean(x[[v]], na.rm = TRUE),
                              Median = median(x[[v]], na.rm = TRUE), SD = sd(x[[v]], na.rm = TRUE))
desc <- do.call(rbind, lapply(c("a2", "a10", "a3m"), function(v)
  do.call(rbind, lapply(c(0, 1), function(p)
    do.call(rbind, lapply(c("FOMC", "Data", "Ordinary"), function(t) {
      x <- s[s$post == p & s$type == t, ]
      data.frame(series = v, period = ifelse(p == 1, "Post (Jun 17-Oct 16, 2026)", "Pre (Jan 2022-Jun 16, 2026)"),
                 day_type = t, t(round(desc_row(x, v), 2)))
    }))))))
write.csv(desc, "out/table1_descriptive.csv", row.names = FALSE)
print(desc[desc$series == "a2", ])

# Event-day volatility relative to ordinary days in the same period
ratio_tab <- do.call(rbind, lapply(c(0, 1), function(p) {
  x <- s[s$post == p, ]
  base <- mean(x$a2[x$type == "Ordinary"])
  data.frame(period = ifelse(p == 1, "Post", "Pre"),
             fomc_ratio = mean(x$a2[x$type == "FOMC"]) / base,
             data_ratio = mean(x$a2[x$type == "Data"]) / base,
             fomc_to_data = mean(x$a2[x$type == "FOMC"]) / mean(x$a2[x$type == "Data"]))
}))
ratio_tab[, -1] <- round(ratio_tab[, -1], 2)
write.csv(ratio_tab, "out/table2_ratios.csv", row.names = FALSE)
print(ratio_tab)

# ---------------------------------------------------------------------------
# 4. Main regressions (difference-in-differences in volatility)
#    |dy_t| = a + b1 FOMC + b2 Data + b3 Post + b4 FOMC*Post + b5 Data*Post (+ controls)
#    Newey-West (HAC) standard errors, 5 lags
# ---------------------------------------------------------------------------
nw <- function(m) coeftest(m, vcov. = NeweyWest(m, lag = 5, prewhite = FALSE))
f_base <- . ~ fomc + data + post + fomc:post + data:post
f_ctrl <- . ~ fomc + data + post + fomc:post + data:post + sep + vix_l

m1 <- lm(update(f_base, a2  ~ .), data = s)
m2 <- lm(update(f_ctrl, a2  ~ .), data = s)
m3 <- lm(update(f_ctrl, a10 ~ .), data = s)
m4 <- lm(update(f_ctrl, a3m ~ .), data = s)

# Robustness: compare only with the 2022 high-inflation hiking year
s22 <- subset(s, date <= as.Date("2022-12-31") | post == 1)
m5 <- lm(update(f_ctrl, a2 ~ .), data = s22)

# Placebo: pretend guidance was dropped at the June 18, 2025 meeting,
# using a window of the same length and no actual post-Warsh data
sp_ <- subset(s, date <= as.Date("2025-10-17"))
sp_$post <- as.integer(sp_$date >= as.Date("2025-06-18"))
m6 <- lm(update(f_ctrl, a2 ~ .), data = sp_)

# Robustness: compare only with the most recent guidance period (Jan 1 - Jun 16, 2026),
# which removes slow-moving trends in how much markets react to data
s26 <- subset(s, date >= as.Date("2026-01-01"))
m7 <- lm(update(f_ctrl, a2 ~ .), data = s26)

models <- list(`(1) 2y base` = m1, `(2) 2y controls` = m2, `(3) 10y` = m3,
               `(4) 3m` = m4, `(5) 2y vs 2022` = m5, `(6) 2y placebo 2025` = m6,
               `(7) 2y vs H1 2026` = m7)
keep <- c("(Intercept)", "fomc", "data", "post", "fomc:post", "data:post", "sep", "vix_l")
reg_tab <- do.call(cbind, lapply(names(models), function(n) {
  ct <- nw(models[[n]])
  col <- sapply(keep, function(k) if (k %in% rownames(ct)) {
    p <- ct[k, 4]; st <- ifelse(p < .01, "***", ifelse(p < .05, "**", ifelse(p < .1, "*", "")))
    sprintf("%.2f%s (%.2f)", ct[k, 1], st, ct[k, 2])
  } else "")
  col <- c(col, N = nobs(models[[n]]), R2 = sprintf("%.3f", summary(models[[n]])$r.squared))
  setNames(data.frame(col, stringsAsFactors = FALSE), n)
}))
rownames(reg_tab) <- c(keep, "N", "R2")
write.csv(reg_tab, "out/table3_regressions.csv")
print(reg_tab)
for (n in names(models)) { cat("\n====", n, "====\n"); print(nw(models[[n]])) }

# Joint test of the "markets now watch data" pattern (b4 < 0 and b5 > 0) in model 2:
# one-sided test on the contrast b5 - b4 (data-day gain relative to FOMC-day gain)
V2 <- NeweyWest(m2, lag = 5, prewhite = FALSE); b <- coef(m2)
cvec <- setNames(rep(0, length(b)), names(b)); cvec["data:post"] <- 1; cvec["fomc:post"] <- -1
contrast <- sum(cvec * b); se_c <- sqrt(drop(t(cvec) %*% V2 %*% cvec))
cat(sprintf("\nContrast b5 - b4 = %.2f bp (NW SE %.2f), one-sided p = %.3f\n",
            contrast, se_c, 1 - pnorm(contrast / se_c)))

# ---------------------------------------------------------------------------
# 5. Abnormal volatility per event + permutation tests
#    AR = |dy2| on the event day / mean |dy2| on ordinary days within
#    +/- 30 trading days (event days excluded), so each event is compared
#    with its own local baseline.
# ---------------------------------------------------------------------------
s$idx <- seq_len(nrow(s))
abn <- function(i) {
  w <- s[abs(s$idx - i) <= 30 & s$idx != i & s$type == "Ordinary", "a2"]
  s$a2[i] / mean(w)
}
s$AR <- NA; ev <- which(s$type != "Ordinary"); s$AR[ev] <- sapply(ev, abn)

fe <- s[s$fomc == 1, c("date", "dy2", "a2", "AR", "dy3m", "dy10", "ret", "post", "sep")]
fe <- merge(fe, fomc[, c("date", "move", "words")], by = "date")
de <- s[s$data == 1 & s$fomc == 0, c("date", "dy2", "a2", "AR", "cpi", "jobs", "post")]
write.csv(fe, "out/fomc_events.csv", row.names = FALSE)
write.csv(de, "out/data_events.csv", row.names = FALSE)

# (a) FOMC: exact permutation over every set of 3 pre-period meetings
pre_f <- fe$AR[fe$post == 0]; post_f <- fe$AR[fe$post == 1]
combos <- combn(pre_f, length(post_f), FUN = mean)
p_fomc <- mean(combos <= mean(post_f))
cat(sprintf("\nFOMC abnormal volatility: post mean %.2f, pre mean %.2f; percentile of post in %d combos = %.3f\n",
            mean(post_f), mean(pre_f), length(combos), p_fomc))

# (b) Data days: Monte Carlo permutation over sets of k pre-period releases
pre_d <- de$AR[de$post == 0]; post_d <- de$AR[de$post == 1]
draws <- replicate(50000, mean(sample(pre_d, length(post_d))))
p_data <- mean(draws >= mean(post_d))
cat(sprintf("Data-day abnormal volatility: post mean %.2f (k=%d), pre mean %.2f; share of draws >= post = %.3f\n",
            mean(post_d), length(post_d), mean(pre_d), p_data))

# (c) Placebo version of (a): the three meetings Jun-Sep 2025 vs. the earlier ones
plc <- fe$date >= as.Date("2025-06-18") & fe$date <= as.Date("2025-09-17")
pre_plc <- fe$AR[fe$date < as.Date("2025-06-18")]
p_plc <- mean(combn(pre_plc, 3, FUN = mean) <= mean(fe$AR[plc]))
cat(sprintf("Placebo FOMC (Jun-Sep 2025): mean AR %.2f, percentile %.3f\n", mean(fe$AR[plc]), p_plc))

# (d) Data days vs. only the recent guidance period (Jan-Jun 2026): exact permutation
pre_d26 <- de$AR[de$post == 0 & de$date >= as.Date("2026-01-01")]
c26 <- combn(pre_d26, length(post_d), FUN = mean)
p_d26 <- mean(c26 >= mean(post_d))
cat(sprintf("Data days vs H1 2026 only: post %.2f, H1-2026 mean %.2f (n=%d); share of sets >= post = %.3f\n",
            mean(post_d), mean(pre_d26), length(pre_d26), p_d26))

perm <- data.frame(test = c("FOMC days (exact, all 3-meeting sets, 2022-Apr 2026)",
                            "Data days (50,000 random draws, 2022-Jun 2026)",
                            "Data days vs Jan-Jun 2026 only (exact)",
                            "Placebo FOMC, Jun-Sep 2025"),
                   post_mean_AR = round(c(mean(post_f), mean(post_d), mean(post_d), mean(fe$AR[plc])), 2),
                   pre_mean_AR  = round(c(mean(pre_f), mean(pre_d), mean(pre_d26), mean(pre_plc)), 2),
                   n_post = c(length(post_f), length(post_d), length(post_d), 3),
                   p_value = round(c(p_fomc, p_data, p_d26, p_plc), 3),
                   direction = c("share of pre sets with mean <= post",
                                 "share of pre draws with mean >= post",
                                 "share of pre sets with mean >= post",
                                 "share of pre sets with mean <= placebo"))
write.csv(perm, "out/table4_permutation.csv", row.names = FALSE)
print(perm)

# ---------------------------------------------------------------------------
# 6. Secondary checks
# ---------------------------------------------------------------------------
# (a) Pre-meeting drift: 5-day change in 2y yield before each meeting vs. the day itself
fe$drift5 <- sapply(fe$date, function(x) {
  i <- which(s$date == x); s$y2[i - 1] - s$y2[i - 6]
})
fe$share_on_day <- fe$a2 / (abs(fe$drift5) + fe$a2)
# (b) Short end vs 2-year on FOMC days
fe$a3m <- abs(fe$dy3m)
# (c) Sign agreement: yields up & stocks up suggests an "information effect"
fe$same_sign <- as.integer(sign(fe$dy2) == sign(fe$ret) & fe$dy2 != 0)
sec <- aggregate(cbind(drift_abs = abs(drift5), day_abs = a2, share_on_day, a3m, same_sign) ~ post,
                 data = fe, FUN = function(z) round(mean(z, na.rm = TRUE), 2))
write.csv(sec, "out/table5_secondary.csv", row.names = FALSE)
print(sec)
print(fe[fe$post == 1 | fe$date >= as.Date("2026-01-01"),
         c("date", "move", "words", "dy2", "dy3m", "dy10", "ret", "drift5", "AR")])

# ---------------------------------------------------------------------------
# 7. Figures
# ---------------------------------------------------------------------------
pal <- c(pre = "#2a78d6", post = "#eb6834", grey = "#8a8984")
ink <- "#0b0b0b"; ink2 <- "#52514e"; surf <- "#fcfcfb"
th <- theme_minimal(base_size = 11) +
  theme(plot.background = element_rect(fill = surf, colour = NA),
        panel.grid.minor = element_blank(), panel.grid.major.x = element_blank(),
        panel.grid.major.y = element_line(colour = "#e6e5e1", linewidth = 0.3),
        axis.text = element_text(colour = ink2), axis.title = element_text(colour = ink2),
        plot.title = element_text(colour = ink, face = "bold", size = 12),
        plot.subtitle = element_text(colour = ink2, size = 9.5),
        plot.caption = element_text(colour = ink2, size = 8, hjust = 0),
        legend.position = "top", legend.title = element_blank(),
        plot.margin = margin(10, 14, 8, 10))
save <- function(p, f, w = 7.5, h = 4.2) ggsave(file.path("fig", f), p, width = w, height = h, dpi = 200, bg = surf)

# Figure 1: statement length and guidance language
fomc$regime <- ifelse(fomc$guidance == 1, "Statement contains forward-guidance language", "No forward-guidance language")
p1 <- ggplot(fomc, aes(date, words)) +
  geom_vline(xintercept = TREAT, linetype = "dashed", colour = ink2, linewidth = 0.4) +
  geom_line(colour = "#c9c8c2", linewidth = 0.5) +
  geom_point(aes(colour = regime), size = 2.6) +
  scale_colour_manual(values = c("Statement contains forward-guidance language" = pal[["pre"]],
                                 "No forward-guidance language" = pal[["post"]]),
                      breaks = c("Statement contains forward-guidance language", "No forward-guidance language")) +
  annotate("text", x = TREAT, y = 395, label = "June 17, 2026\nfirst Warsh meeting", hjust = 1.05, size = 3, colour = ink2) +
  scale_y_continuous(limits = c(0, 410)) +
  labs(title = "Figure 1. The treatment: FOMC statements got shorter and lost their guidance",
       subtitle = "Words in each post-meeting statement (vote tally excluded)",
       x = NULL, y = "Words",
       caption = "Source: Federal Reserve Board press releases. Guidance language = phrases such as 'anticipates', 'ongoing increases',\n'additional policy firming', 'extent and timing of additional adjustments'.") + th
save(p1, "fig1_statements.png")

# Figure 2: 2-year yield with event days
p2 <- ggplot(s, aes(date, y2 / 100)) +
  annotate("rect", xmin = TREAT, xmax = max(s$date), ymin = -Inf, ymax = Inf, fill = pal[["post"]], alpha = 0.08) +
  geom_line(colour = ink2, linewidth = 0.45) +
  geom_point(data = s[s$fomc == 1, ], aes(colour = ifelse(post == 1, "FOMC day, no guidance", "FOMC day, with guidance")), size = 1.9) +
  scale_colour_manual(values = c("FOMC day, with guidance" = pal[["pre"]], "FOMC day, no guidance" = pal[["post"]]),
                      breaks = c("FOMC day, with guidance", "FOMC day, no guidance")) +
  labs(title = "Figure 2. The 2-year Treasury yield, 2022 to October 2026",
       subtitle = "Shaded region: post-treatment period (from June 17, 2026)",
       x = NULL, y = "Percent", caption = "Source: FRED, series DGS2.") + th
save(p2, "fig2_yield.png")

# Figure 3: mean |dy2| by day type and period, with 95% CIs
agg <- do.call(rbind, lapply(split(s, list(s$type, s$post)), function(x)
  data.frame(type = x$type[1], post = x$post[1], m = mean(x$a2), se = sd(x$a2) / sqrt(nrow(x)), n = nrow(x))))
agg$period <- factor(ifelse(agg$post == 1, "Post (no guidance)", "Pre (with guidance)"),
                     levels = c("Pre (with guidance)", "Post (no guidance)"))
agg$type <- factor(agg$type, levels = c("FOMC", "Data", "Ordinary"),
                   labels = c("FOMC announcement", "CPI or jobs report", "Ordinary day"))
p3 <- ggplot(agg, aes(type, m, fill = period)) +
  geom_col(position = position_dodge(width = 0.75), width = 0.68, colour = surf, linewidth = 0.8) +
  geom_errorbar(aes(ymin = pmax(m - 1.96 * se, 0), ymax = m + 1.96 * se),
                position = position_dodge(width = 0.75), width = 0.15, colour = ink2, linewidth = 0.4) +
  geom_text(aes(label = sprintf("%.1f\nn=%d", m, n), y = m + 1.96 * se + 0.6),
            position = position_dodge(width = 0.75), size = 2.8, colour = ink2, lineheight = 0.9, vjust = 0) +
  scale_fill_manual(values = c("Pre (with guidance)" = pal[["pre"]], "Post (no guidance)" = pal[["post"]])) +
  scale_y_continuous(expand = expansion(mult = c(0, 0.15))) +
  labs(title = "Figure 3. How much does the 2-year yield move on each kind of day?",
       subtitle = "Mean absolute daily change in basis points, with 95% confidence intervals",
       x = NULL, y = "Mean |change| (bp)", caption = "Source: FRED (DGS2); author's calculations.") + th
save(p3, "fig3_daytype.png")

# Figure 4: abnormal volatility of every FOMC meeting
fe$label <- ifelse(fe$post == 1, format(fe$date, "%b %Y"), "")
p4 <- ggplot(fe, aes(date, AR)) +
  geom_hline(yintercept = 1, colour = ink2, linewidth = 0.35, linetype = "dotted") +
  geom_hline(yintercept = mean(pre_f), colour = pal[["pre"]], linewidth = 0.4, linetype = "dashed") +
  geom_segment(aes(xend = date, y = 0, yend = AR, colour = ifelse(post == 1, "Post", "Pre")), linewidth = 0.6) +
  geom_point(aes(colour = ifelse(post == 1, "Post", "Pre")), size = 2.2) +
  scale_colour_manual(values = c(Pre = pal[["pre"]], Post = pal[["post"]]),
                      labels = c(Pre = "With guidance", Post = "Without guidance"), breaks = c("Pre", "Post")) +
  labs(title = "Figure 4. FOMC-day yield moves relative to normal days",
       subtitle = "|Change in 2-year yield| on meeting day / average on ordinary days within 30 trading days.\nDashed line = pre-period average; dotted line = 1 (no more than a normal day)",
       x = NULL, y = "Abnormal volatility ratio",
       caption = "Source: FRED (DGS2); author's calculations. Orange stems, left to right: June 17, July 29, September 16, 2026.") + th
save(p4, "fig4_fomc_ar.png")

# Figure 5: permutation distributions
pd <- rbind(data.frame(test = "FOMC days: all sets of 3 pre-period meetings", v = combos),
            data.frame(test = sprintf("Data days: random sets of %d pre-period releases", length(post_d)), v = draws))
obs <- data.frame(test = unique(pd$test), v = c(mean(post_f), mean(post_d)))
p5 <- ggplot(pd, aes(v)) +
  geom_histogram(bins = 45, fill = pal[["pre"]], colour = surf, linewidth = 0.3) +
  geom_vline(data = obs, aes(xintercept = v), colour = pal[["post"]], linewidth = 0.9) +
  facet_wrap(~test, ncol = 1, scales = "free") +
  labs(title = "Figure 5. Is the post-June pattern unusual? Permutation tests",
       subtitle = "Blue: what the average abnormal ratio looks like for randomly chosen pre-period events.\nOrange line: the actual post-June average.",
       x = "Mean abnormal volatility ratio", y = "Count", caption = "Author's calculations.") +
  th + theme(strip.text = element_text(colour = ink, hjust = 0, face = "bold"))
save(p5, "fig5_permutation.png", h = 5.2)

# Figure 6: pre-meeting drift vs announcement day
fe$period <- ifelse(fe$post == 1, "Without guidance", "With guidance")
p6 <- ggplot(fe, aes(abs(drift5), a2, colour = period)) +
  geom_abline(slope = 1, intercept = 0, colour = "#c9c8c2", linewidth = 0.4) +
  geom_point(size = 2.4, alpha = 0.9) +
  geom_text(data = fe[fe$post == 1, ], aes(label = format(date, "%b %Y")), vjust = -1, size = 2.8, colour = ink2, show.legend = FALSE) +
  scale_colour_manual(values = c("With guidance" = pal[["pre"]], "Without guidance" = pal[["post"]]),
                      breaks = c("With guidance", "Without guidance")) +
  labs(title = "Figure 6. Was the news priced in before the meeting?",
       subtitle = "|2-year change| over the 5 trading days before each meeting vs. on the day itself.\nPoints below the grey line: more movement before the meeting than on it",
       x = "|Pre-meeting drift| (bp)", y = "|Announcement-day change| (bp)",
       caption = "Source: FRED (DGS2); author's calculations.") + th
save(p6, "fig6_drift.png", w = 6.5, h = 4.6)

# Figure 7: the trend check -- mean |dy2| by half-year and day type
s$half <- paste0(format(s$date, "%Y"), ifelse(as.integer(format(s$date, "%m")) <= 6, " H1", " H2"))
s$half[s$post == 1] <- "2026 post"
s$half[s$date >= as.Date("2026-06-01") & s$post == 0] <- "2026 H1"
hy <- aggregate(a2 ~ half + type, data = s, FUN = mean)
hy$type <- factor(hy$type, levels = c("FOMC", "Data", "Ordinary"),
                  labels = c("FOMC announcement", "CPI or jobs report", "Ordinary day"))
lv <- sort(unique(s$half)); hy$half <- factor(hy$half, levels = lv)
write.csv(reshape(hy, idvar = "half", timevar = "type", direction = "wide"), "out/table6_halfyear.csv", row.names = FALSE)
p7 <- ggplot(hy, aes(half, a2, colour = type, group = type)) +
  geom_line(linewidth = 0.7) + geom_point(size = 2.4) +
  annotate("rect", xmin = length(lv) - 0.5, xmax = length(lv) + 0.5, ymin = -Inf, ymax = Inf,
           fill = pal[["post"]], alpha = 0.08) +
  scale_colour_manual(values = c("FOMC announcement" = "#1baf7a", "CPI or jobs report" = pal[["pre"]],
                                 "Ordinary day" = pal[["grey"]])) +
  scale_y_continuous(limits = c(0, NA)) +
  labs(title = "Figure 7. Trend check: data days were losing their punch before Warsh",
       subtitle = "Mean |daily change| in the 2-year yield (bp) by half-year. Shaded: post-treatment period (Jun 17-Oct 16, 2026)",
       x = NULL, y = "Mean |change| (bp)",
       caption = "Source: FRED (DGS2); author's calculations. FOMC averages rest on 3-4 meetings per half-year.") +
  th + theme(axis.text.x = element_text(angle = 0, size = 8))
save(p7, "fig7_trend.png", w = 8, h = 4.3)

saveRDS(list(s = s, fe = fe, de = de, models = models), "out/results.rds")
cat("\nDone.\n")
