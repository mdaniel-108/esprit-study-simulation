r"""Minimum detectable sensitivity effect (80% power) for H2 at alpha .04, moderate scenario.
Grid of theta values; four or two items per activity; uptake 100% / 70%; low and high heterogeneity.
  Run from this folder:
  python mdes.py --reps 2000   -> results_mdes.csv
"""
import argparse, itertools, csv
from multiprocessing import Pool
import numpy as np
import sdt_power as S

def run(job):
    theta, het, uptake, items, reps, seed = job
    sk, rho = S.HET[het]; rng = np.random.default_rng(seed)
    n = int(np.ceil(40 / (1 - S.H) ** 3))
    r = np.array([S.one(rng, n, theta, 0.0, 0.0, sk, rho, uptake, items) for _ in range(reps)], float).mean(axis=0)
    return dict(theta=theta, heterogeneity=het, uptake=uptake, items_per_activity=items, h2_sens_a04=round(r[2], 4), reps=reps)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--reps", type=int, default=2000); a = ap.parse_args()
    cells = list(itertools.product((0.3, 0.4, 0.5, 0.6, 0.7, 0.84, 1.0, 1.2), S.HET, (1.0, 0.7), (4, 2)))
    seeds = np.random.SeedSequence(20261202).spawn(len(cells))
    with Pool() as p:
        rows = p.map(run, [c + (a.reps, s) for c, s in zip(cells, seeds)])
    with open("results_mdes.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    # interpolate 80% power per condition
    for het, up, it in itertools.product(S.HET, (1.0, 0.7), (4, 2)):
        pts = sorted((r["theta"], r["h2_sens_a04"]) for r in rows if r["heterogeneity"] == het and r["uptake"] == up and r["items_per_activity"] == it)
        md = None
        for (t0, p0), (t1, p1) in zip(pts, pts[1:]):
            if p0 < 0.8 <= p1:
                md = t0 + (0.8 - p0) * (t1 - t0) / (p1 - p0); break
        print(f"het={het} uptake={up} items={it}: MDES(80%) ~ {md if md is None else round(md, 2)}  {pts}")

if __name__ == "__main__":
    main()
