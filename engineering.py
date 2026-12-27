"""Historical screening tools. Rates are calendar-day averages in bbl/day."""

import numpy as np
from scipy.optimize import minimize_scalar

MODELS = ["forest", "flat", "decline", "exponential", "hyperbolic", "harmonic"]
COLUMNS = [
    "month",
    "actual",
    *MODELS,
    "p10",
    "p50",
    "p90",
    "fallback",
    "training_min",
    "training_max",
]


def arps_shape(time, decline, b):
    """Unit initial rate, nominal decline per month, fixed Arps exponent."""
    if b == 0:
        return np.exp(-decline * time)
    return (1 + b * decline * time) ** (-1 / b)


def arps_next(window, b):
    """Fit log rate by eliminating log(q_i) analytically at each trial decline."""
    q = np.asarray(window, dtype=float)
    if len(q) != 6 or np.any(q <= 0):
        raise ValueError("Need six positive monthly rates")
    t = np.arange(6)

    def residual(d):
        return np.log(q) - np.log(arps_shape(t, d, b))

    def objective(d):
        return np.var(residual(d))

    optimum = minimize_scalar(objective, bounds=(0, 1), method="bounded")
    d = min((0, optimum.x, 1), key=objective)
    return float(np.exp(residual(d).mean()) * arps_shape(6, d, b))


def distribution(prior):
    """Empirical next-rate percentiles using up to 24 preceding monthly changes."""
    delta = np.diff(np.asarray(prior[-25:]))
    return np.maximum(0, prior[-1] + np.quantile(delta, [0.1, 0.5, 0.9])).tolist()


def flags(history):
    """Flag large deviations from recent changes using robust scale and a rate floor."""
    events = []
    rates = np.array([row[4] for row in history])
    for i in range(7, len(rates)):
        prior = rates[max(0, i - 13) : i]
        if np.count_nonzero(prior) < 6:
            continue
        delta = np.diff(prior)
        middle = np.median(delta)
        scale = max(1.4826 * np.median(abs(delta - middle)), 0.05 * np.median(prior), 1)
        score = (rates[i] - rates[i - 1] - middle) / scale
        if abs(score) >= 3:
            events.append([history[i][0], rates[i - 1], rates[i], float(score)])
    return events
