# Verification sensitivity and fallback testing

Power for the study's two primary tests:
- **H2:** the policy effect on verification **sensitivity**, the ability to tell correct AI explanations from flawed ones. It is estimated with an item-level signal-detection (probit) model, which separates sensitivity from a general tendency to reject AI output (criterion).
- **H3:** the policy effect on concept scores.

Both outcomes are simulated jointly in the same learners, with a shared policy sequence, dropout and assistant uptake. Two testing procedures are compared:
- **Fixed sequence:** H2 at α = .05, and H3 at .05 only if H2 is rejected.
- **Fallback procedure (Wiens, 2003):** H2 at α = .04, and H3 at .05 if H2 is rejected, otherwise at .01.

Both keep the family-wise error rate at 5%.

Run from this folder, with the packages in `../requirements.txt`:

    python sdt_power.py --reps 2000                                   # -> results_sdt.csv (144 cells)
    python sdt_power.py --calibration --reps 20000 --out results_calibration.csv
    python mdes.py --reps 2000                                        # -> results_mdes.csv

The docstring of `sdt_power.py` gives the model. Its design, dropout hazard, scenarios and concept-score model are those of `../simulate.py`. The base rates are 50% detection of flawed items and 70% acceptance of correct items. A sensitivity effect of θ = 0.84 (probit scale) corresponds to an odds ratio of 2 on both flawed and correct items.

## Moderate scenario (40 learners with 4+ activities, 66 randomized)
Ranges are over low and high heterogeneity: criterion SD 0.5 or 0.8, concept ICC 0.3 or 0.5. Each cell has 2,000 replications.

| Pattern | Uptake | H2 at .05, 2 items | H2 at .05, 4 items | H3, fixed sequence (2 / 4 items) | H3, fallback (2 / 4 items) |
|---|---|---|---|---|---|
| θ = 0.84, d = 0.3 | 100% | 0.83–0.90 | 0.98–1.00 | 0.72–0.76 / 0.79–0.90 | 0.79–0.88 / 0.79–0.92 |
| θ = 0.84, d = 0.3 | 70% | 0.52–0.60 | 0.79–0.88 | 0.32–0.34 / 0.44–0.49 | 0.41–0.52 / 0.47–0.57 |
| θ = 0.5, d = 0.3 | 100% | 0.42–0.51 | 0.69–0.80 | 0.39–0.40 / 0.62–0.64 | 0.67–0.82 / 0.75–0.85 |
| θ = 0, d = 0.3 | 100% | 0.05–0.06 | 0.05–0.06 | 0.05 / 0.04–0.05 | 0.60–0.78 / 0.60–0.77 |
| θ = 0, d = 0.3 | 70% | 0.05–0.06 | 0.04–0.05 | 0.03–0.04 / 0.03 | 0.27–0.42 / 0.26–0.39 |

Under the fallback procedure, H2 is tested at .04. With 4 items, its power is 0.97–0.99 at θ = 0.84 with full uptake, 0.76–0.85 at 70% uptake, and 0.65–0.77 at θ = 0.5 with full uptake (column `h2_sens_a04`).

## Minimum detectable effect
`python mdes.py --reps 2000` writes `results_mdes.csv`. It covers the moderate scenario with H2 at α = .04, over a grid of θ from 0.3 to 1.2. The smallest θ detectable with 80% power, interpolated, is:
- 4 items: 0.54–0.59 at full uptake and 0.78–0.88 at 70% uptake;
- 2 items: 0.75–0.87 at full uptake and 1.14 or more at 70% uptake.

## Calibration
Moderate scenario, 20,000 replications per cell:
- With no effect, the sensitivity test at α = .05 rejected 4.8–5.3% of the time, and either procedure made a false rejection 4.8–5.3% of the time.
- With a pure criterion shift (λ = 0.5, θ = 0), the sensitivity test at α = .05 rejected 4.9–5.4% of the time. So a general tendency to reject AI output is not mistaken for better discrimination.
- At α = .04 (the level used in the fallback procedure), the sensitivity test rejected 3.9–4.3% of the time with no effect and 3.9–4.4% under a pure criterion shift (column `h2_sens_a04`).

The concept test alone at α = .05 (d = 0.3) reaches 0.79–0.92 at full uptake, which is consistent with `../results/results.md`.

All values are planning figures based on assumed parameters. They will be replaced by pilot estimates.

## Reference
Wiens, B. L. (2003). A fixed sequence Bonferroni procedure for testing multiple endpoints. *Pharmaceutical Statistics*, 2(3), 211–215. https://doi.org/10.1002/pst.64
