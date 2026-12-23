"""T0. How many error patterns are real? Marchenko-Pastur edge (1+sqrt(g))^2, spiked-model inflation l + g l/(l-1), Davis-Kahan style angle between the leading spaces
of the 2021 refit and the served matrix. Small files only (tables + work_copulas), no sample read. Report-only, no kill rule."""
from common import *
K = np.load("docs/ideas/forecast_research_2026-12-22/scripts_math_algebra/work_copulas.npz")
for b in BN:
    w, V = np.linalg.eigh(CS[b]); w, V = w[::-1], V[:, ::-1]; w2, V2 = np.linalg.eigh(K["N"][b - 1]); w2, V2 = w2[::-1], V2[:, ::-1]
    wz = np.stack([np.linalg.eigvalsh(c)[::-1] for c in K["MZ"][b - 1]])
    print(BN[b], "effective rank (sum^2/sum sq)", round(w.sum() ** 2 / (w ** 2).sum(), 1), "| top 8", np.round(w[:8], 1), "| patterns for 90/95/99 %", [int(np.searchsorted(np.cumsum(w) / w.sum(), q)) + 1 for q in (.9, .95, .99)],
          "| zones eff. rank", np.round(wz.sum(1) ** 2 / (wz ** 2).sum(1), 1))
    print("   worst cosine between leading spaces, served against 2021 refit:", {k: round(float(np.linalg.svd(V[:, :k].T @ V2[:, :k])[1].min()), 3) for k in (3, 6, 10, 20, 30)})
    for ne in (300, 1500, 6000):
        g = D / ne; print(f"   if {ne} independent profiles: noise edge {(1+g**.5)**2:.2f}, patterns above it {(w > (1+g**.5)**2).sum()}, inflation of pattern 1 {g*w[0]/(w[0]-1)/w[0]*100:.1f} %, of a pattern with value 3: {g*3/2/3*100:.0f} %")
    # Kronecker test: nearest variable (4x4) x height (44x44) product
    A = CS[b].reshape(4, 44, 4, 44).transpose(0, 2, 1, 3).reshape(16, -1); s = np.linalg.svd(A, compute_uv=False); print("   share of squared entries caught by 1, 2, 3, 4 Kronecker terms:", np.round(np.cumsum(s ** 2)[:4] / (s ** 2).sum(), 3))
