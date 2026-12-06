import numpy as np
from fastapi import HTTPException
from scipy.optimize import nnls

FEATURES = ("base_n", "top_weight_per_100gsm", "bottom_weight_per_100gsm")


def design(rows):
    return np.array([[1.0, row["top_gsm"] / 100, row["bottom_gsm"] / 100] for row in rows])


def fit(trials, target):
    if len(trials) < 12:
        raise HTTPException(409, "同基材对照试片不足十二份")
    learned = design(trials)
    target_matrix = design([target])
    if np.linalg.matrix_rank(learned) < 3:
        raise HTTPException(409, "试验的上胶和下胶投入不能完全同步变化")
    if np.any(target_matrix < learned.min(axis=0)) or np.any(target_matrix > learned.max(axis=0)):
        raise HTTPException(409, "配方用胶量超出该基材试验覆盖")
    test = np.arange(len(trials)) % 4 == 0
    if np.linalg.matrix_rank(learned[~test]) < 3:
        raise HTTPException(409, "留出后训练观察不能独立估计双面贡献")
    result = {}
    for face in ("top", "bottom"):
        observed = np.array([row[f"{face}_peel_n"] for row in trials])
        audit_coef, _ = nnls(learned[~test], observed[~test])
        coef, _ = nnls(learned, observed)
        error = float(np.abs(learned[test] @ audit_coef - observed[test]).mean())
        result[face] = {
            "predicted_peel_n": float((target_matrix @ coef)[0]),
            "holdout_mae_n": error,
            "coefficients": dict(zip(FEATURES, coef.tolist())),
        }
    return result
