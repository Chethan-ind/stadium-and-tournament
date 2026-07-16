"""
Lightweight crowd-growth prediction model.

Uses scikit-learn's linear regression trained on-the-fly from recent
CrowdHistory rows for a given zone. Falls back to a simple heuristic
(momentum-based extrapolation) when there isn't enough history yet,
so the endpoint always returns a usable prediction.
"""
from typing import List, Tuple

import numpy as np
from sklearn.linear_model import LinearRegression


def predict_next_30min(history_counts: List[int], capacity: int) -> dict:
    """history_counts: chronological list of people counts (oldest -> newest)."""
    if len(history_counts) < 3:
        # Not enough data: heuristic guess based on last known value
        last = history_counts[-1] if history_counts else 0
        predicted = int(last * 1.10)
    else:
        X = np.arange(len(history_counts)).reshape(-1, 1)
        y = np.array(history_counts)
        model = LinearRegression()
        model.fit(X, y)
        next_index = np.array([[len(history_counts) + 3]])  # ~30 min ahead assuming 10-min samples
        predicted = int(max(0, model.predict(next_index)[0]))

    last_value = history_counts[-1] if history_counts else 0
    increase_percent = 0.0
    if last_value > 0:
        increase_percent = round(((predicted - last_value) / last_value) * 100, 1)

    occupancy_percent = min(100.0, round((predicted / capacity) * 100, 1)) if capacity else 0.0

    if occupancy_percent >= 85:
        risk = "HIGH"
    elif occupancy_percent >= 60:
        risk = "MODERATE"
    else:
        risk = "LOW"

    return {
        "predicted_people_30min": predicted,
        "predicted_increase_percent": increase_percent,
        "risk": risk,
    }


def recommend_gate(gate_loads: dict) -> Tuple[str, float]:
    """gate_loads: {"Gate A": 90, "Gate B": 40, ...} (percent occupancy).
    Returns (best_gate_name, expected_congestion_reduction_percent)."""
    if not gate_loads:
        return "N/A", 0.0

    busiest_gate = max(gate_loads, key=gate_loads.get)
    quietest_gate = min(gate_loads, key=gate_loads.get)

    busiest_load = gate_loads[busiest_gate]
    quietest_load = gate_loads[quietest_gate]

    reduction = round(max(0.0, (busiest_load - quietest_load) / 2), 1)

    return quietest_gate, reduction
