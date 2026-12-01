r"""Power of the two primary tests of the ESPRIT study: verification sensitivity (H2) and concept scores (H3).

  * H2 is the policy effect on verification SENSITIVITY (theta), estimated with an item-level
    signal-detection (probit) model. The share of appropriate judgments is computed for comparison.
  * Verification and concept scores are simulated jointly in the same learners and activities
    (shared policy sequence, dropout and assistant uptake), so that two testing procedures can be compared:
      fixed sequence : H2 at .05; H3 at .05 only if H2 is rejected
      fallback       : H2 at .04; H3 at .05 if H2 is rejected, otherwise at .01 (Wiens, 2003)
    Both keep the family-wise error rate at 5%.
  * 2 or 4 AI-output items per activity.

Design (as in ../simulate.py): 6 activities, balanced 3 + 3 policy sequences in permuted blocks of all 20,
dropout hazard 0.15 per activity, scenarios defined by learners completing 4+ activities (25 / 40 / 60).

Verification data-generating model (equal-variance signal detection, probit scale), item k of activity j, learner i:
  P(judged flawed) = Phi( k_i + a_j + lam*T*U + (d0 + s_i + theta*T*U) * (f - 1/2) )
  f = 1 if the item is flawed (probability 0.5, independently per item)
  base rates: 50% detection of flawed items, 70% acceptance of correct items
      -> d0 = z(0.5) - z(0.3) = 0.524, mean criterion term k0 = (z(0.5) + z(0.3)) / 2 = -0.262
  k_i ~ N(k0, sk^2) learner criterion, s_i ~ N(0, 0.3^2) learner sensitivity, a_j ~ N(0, 0.2^2)
  T = guided inquiry assigned, U = assistant used in that activity (uptake 100% or 70%)
  theta = 0.84 corresponds to an odds ratio of 2 on both item types; 0.5 and 0.3 are smaller effects.
  lam = criterion shift (more rejection of AI output) without a change in sensitivity.
Concept data-generating model (as in ../simulate.py): y_ij = a_j + u_i + d*T*U + e_ij, ICC rho, a_j ~ N(0, 0.3^2).
Heterogeneity levels: low (sk 0.5, rho 0.3) and high (sk 0.8, rho 0.5).

Analyses
  H2 (primary): pooled probit of 'judged flawed' on f-1/2, T, T*(f-1/2) and activity indicators;
      theta-hat = coefficient of T*(f-1/2); CR1 cluster-robust SE by learner, t(G-1) reference.
  H2 accuracy (for comparison): linear probability model of the appropriate judgment with
      learner and activity fixed effects and the item-type indicator; model-based t test.
  H3: concept scores, learner and activity fixed effects, model-based t test (as in ../simulate.py).

  Run from this folder:
  python sdt_power.py --reps 2000                                   -> results_sdt.csv
  python sdt_power.py --calibration --reps 20000 --out results_calibration.csv
"""
import argparse, itertools, csv
from multiprocessing import Pool
import numpy as np
from scipy import stats
from scipy.special import ndtr

K = 6
SEQS = np.array([s for s in itertools.product((0, 1), repeat=K) if sum(s) == 3])
SCEN = (("Conservative", 25), ("Moderate", 40), ("Optimistic", 60))
H = 0.15
D0 = 0.0 - stats.norm.ppf(0.3)            # 0.524
K0 = (0.0 + stats.norm.ppf(0.3)) / 2      # -0.262
JOINT = {  # name: (theta, lam, d_concept)
    "null": (0.0, 0.0, 0.0),
    "sens0.84_d0.3": (0.84, 0.0, 0.3),
    "sens0.5_d0.3": (0.5, 0.0, 0.3),
    "sens0.3_d0.3": (0.3, 0.0, 0.3),
    "sens0_d0.3": (0.0, 0.0, 0.3),
    "criterion0.5_only": (0.0, 0.5, 0.0),
}
HET = {"low": (0.5, 0.3), "high": (0.8, 0.5)}


def centre(i_, n, a):
    s = np.zeros((n,) + a.shape[1:]); np.add.at(s, i_, a)
    c = np.bincount(i_, minlength=n).astype(float)
    return a - (s / np.maximum(c, 1).reshape((-1,) + (1,) * (a.ndim - 1)))[i_]


def fe_t(i_, n, y, X, idx=0):
    Xc, yc = centre(i_, n, X), centre(i_, n, y)
    nl = len(np.unique(i_))
    XtX = Xc.T @ Xc
    b = np.linalg.solve(XtX, Xc.T @ yc)
    e = yc - Xc @ b
    df = len(yc) - Xc.shape[1] - nl
    se = np.sqrt(e @ e / df * np.linalg.inv(XtX)[idx, idx])
    return b[idx] / se, df


def probit_cr(i_, X, y, idx, iters=25):
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        eta = X @ b
        p = np.clip(ndtr(eta), 1e-10, 1 - 1e-10)
        phi = np.exp(-0.5 * eta ** 2) / np.sqrt(2 * np.pi)
        w = phi ** 2 / (p * (1 - p))
        g = X.T @ ((y - p) * phi / (p * (1 - p)))
        Hm = (X * w[:, None]).T @ X
        step = np.linalg.solve(Hm, g)
        b += step
        if np.max(np.abs(step)) < 1e-8:
            break
    eta = X @ b
    p = np.clip(ndtr(eta), 1e-10, 1 - 1e-10)
    phi = np.exp(-0.5 * eta ** 2) / np.sqrt(2 * np.pi)
    w = phi ** 2 / (p * (1 - p))
    Binv = np.linalg.inv((X * w[:, None]).T @ X)
    sc_i = X * ((y - p) * phi / (p * (1 - p)))[:, None]
    G = i_.max() + 1
    S = np.zeros((G, X.shape[1])); np.add.at(S, i_, sc_i)
    S = S[np.any(S != 0, axis=1)]
    g = S.shape[0]; nobs, k = X.shape
    corr = g / (g - 1) * (nobs - 1) / (nobs - k)
    V = Binv @ (S.T @ S) @ Binv * corr
    return b[idx] / np.sqrt(V[idx, idx]), g - 1


def one(rng, n, theta, lam, dcon, sk, rho, uptake, items):
    blocks = -(-n // len(SEQS))
    seq = SEQS[np.concatenate([rng.permutation(len(SEQS)) for _ in range(blocks)])[:n]]
    cont = rng.random((n, K - 1)) >= H
    last = 1 + np.cumprod(cont, axis=1).sum(axis=1)
    i_, j_ = np.nonzero(np.arange(K)[None, :] < last[:, None])
    t = seq[i_, j_].astype(float)
    used = (rng.random(len(i_)) < uptake).astype(float)
    acts = np.eye(K)[j_][:, 1:]
    # concept scores
    u = rng.normal(0, np.sqrt(rho), n)
    a_c = rng.normal(0, 0.3, K)
    y = a_c[j_] + u[i_] + dcon * t * used + rng.normal(0, np.sqrt(1 - rho), len(i_))
    z3, df3 = fe_t(i_, n, y, np.column_stack([t, acts]))
    p3 = 2 * stats.t.sf(abs(z3), df3)
    # verification judgments
    ki = rng.normal(K0, sk, n); si = rng.normal(0, 0.3, n); a_v = rng.normal(0, 0.2, K)
    ii, jj, tt, uu = (np.repeat(v, items) for v in (i_, j_, t, used))
    f = (rng.random(len(ii)) < 0.5).astype(float); fc = f - 0.5
    eta = ki[ii] + a_v[jj] + lam * tt * uu + (D0 + si[ii] + theta * tt * uu) * fc
    r = (rng.random(len(ii)) < ndtr(eta)).astype(float)
    av = np.eye(K)[jj][:, 1:]
    X = np.column_stack([tt * fc, np.ones(len(ii)), fc, tt, av])
    z2, df2 = probit_cr(ii, X, r, 0)
    p2 = 2 * stats.t.sf(abs(z2), df2)
    appr = np.where(f == 1, r, 1 - r)
    za, dfa = fe_t(ii, n, appr, np.column_stack([tt, f, av]))
    pa = 2 * stats.t.sf(abs(za), dfa)
    h2_seq = p2 < 0.05
    h3_seq = h2_seq and p3 < 0.05
    h2_fb = p2 < 0.04
    h3_fb = (p3 < 0.05) if h2_fb else (p3 < 0.01)
    return (h2_seq, h3_seq, h2_fb, h3_fb, h2_seq or h3_seq, h2_fb or h3_fb, pa < 0.05, p3 < 0.05)


def run(job):
    (name, a4), jname, het, uptake, items, reps, seed = job
    theta, lam, dcon = JOINT[jname]; sk, rho = HET[het]
    rng = np.random.default_rng(seed)
    n = int(np.ceil(a4 / (1 - H) ** 3))
    res = np.array([one(rng, n, theta, lam, dcon, sk, rho, uptake, items) for _ in range(reps)], float).mean(axis=0)
    return dict(scenario=name, completers_target=a4, randomized=n, pattern=jname, theta=theta, lam=lam,
                d_concept=dcon, heterogeneity=het, uptake=uptake, items_per_activity=items,
                h2_sens_a05=res[0], h3_fixed_sequence=res[1], h2_sens_a04=res[2], h3_fallback=res[3],
                any_reject_fixed=res[4], any_reject_fallback=res[5], h2_accuracy_a05=res[6],
                h3_alone_a05=res[7], reps=reps)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--reps", type=int, default=2000)
    ap.add_argument("--calibration", action="store_true", help="null and criterion-only cells of the moderate scenario")
    ap.add_argument("--out", default="results_sdt.csv"); a = ap.parse_args()
    scen = SCEN[1:2] if a.calibration else SCEN
    pats = ("null", "criterion0.5_only") if a.calibration else tuple(JOINT)
    cells = list(itertools.product(scen, pats, HET, (1.0, 0.7), (2, 4)))
    seeds = np.random.SeedSequence(20261201 + (1 if a.calibration else 0)).spawn(len(cells))
    jobs = [c + (a.reps, s) for c, s in zip(cells, seeds)]
    with Pool() as pool:
        rows = pool.map(run, jobs)
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
    print("done", len(rows))


if __name__ == "__main__":
    main()
