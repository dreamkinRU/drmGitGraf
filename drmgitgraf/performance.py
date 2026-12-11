"""Repeated measured durations, never infer causality from one run."""
from statistics import median
import math

def summarize(samples):
    values = tuple(samples)
    if len(values) < 3 or any(type(v) not in (int,float) or not math.isfinite(v) or v <= 0 for v in values):
        raise ValueError("at least three positive measured durations required")
    return dict(count=len(values),minimum=min(values),median=median(values),maximum=max(values))

def compare(baseline,candidate):
    a,b = summarize(baseline),summarize(candidate)
    return dict(baseline=a,candidate=b,median_delta_seconds=b["median"]-a["median"],
                overlapping_ranges=max(a["minimum"],b["minimum"]) <= min(a["maximum"],b["maximum"]))
