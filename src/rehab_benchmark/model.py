"""Frozen one-state M1 generation and separate scalar Gaussian inference (CPU only)."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Parameters:
    b: float
    D: float
    kappa: float
    tau: float
    sigma: float
    q: float
    observation_gamma: float = 0.3
    learning_gamma: float = 0.5

    def __post_init__(self):
        if any(not math.isfinite(v) for v in asdict(self).values()):
            raise ValueError("Model parameters must be finite")
        if self.tau <= 0 or min(self.b, self.D, self.kappa, self.sigma, self.q) < 0:
            raise ValueError("Positive tau and nonnegative rates/noise parameters required")
        if self.observation_gamma <= 0 or self.learning_gamma <= 0:
            raise ValueError("Dose powers must be positive")


def ou_step(gap: float, tau: float, q: float) -> tuple[float, float]:
    if not all(math.isfinite(v) for v in (gap, tau, q)) or gap < 0 or tau <= 0 or q < 0:
        raise ValueError("Invalid OU inputs")
    return math.exp(-gap / tau), q * tau / 2 * -math.expm1(-2 * gap / tau)


def dose_power(dose: float, gamma: float) -> float:
    if not math.isfinite(dose) or dose < 0:
        raise ValueError("Dose must be finite and nonnegative")
    return dose**gamma if dose else 0.0


@dataclass(frozen=True)
class Transition:
    prior: float
    outcome: float
    post: float


def generate_step(
    p: Parameters,
    post: float,
    gap: float,
    dose: float,
    process_normal: float,
    observation_normal: float,
) -> Transition:
    if not all(math.isfinite(v) for v in (post, process_normal, observation_normal)):
        raise ValueError("State and noise must be finite")
    phi, variance = ou_step(gap, p.tau, p.q)
    prior = phi * post + math.sqrt(variance) * process_normal
    outcome = p.b + prior + p.D * dose_power(dose, p.observation_gamma)
    outcome += p.sigma * observation_normal
    return Transition(prior, outcome, prior + p.kappa * dose_power(dose, p.learning_gamma))


@dataclass(frozen=True)
class Belief:
    mean: float = 0.0
    variance: float = 0.0

    def __post_init__(self):
        if not math.isfinite(self.mean) or not math.isfinite(self.variance) or self.variance < 0:
            raise ValueError("Invalid Gaussian belief")


def filter_step(
    p: Parameters, belief: Belief, gap: float, dose: float, outcome: float | None
) -> tuple[Belief, float, float]:
    """Outcome=None means uncorrected prediction; never changes generator state."""
    phi, variance = ou_step(gap, p.tau, p.q)
    mean = phi * belief.mean
    prior_var = phi * phi * belief.variance + variance
    prediction = p.b + mean + p.D * dose_power(dose, p.observation_gamma)
    innovation = max(prior_var + p.sigma**2, 1e-10)  # frozen Stage-33 convention
    if outcome is not None:
        if not math.isfinite(outcome):
            raise ValueError("Observed outcome must be finite")
        gain = prior_var / innovation
        mean += gain * (outcome - prediction)
        prior_var = max((1 - gain) * prior_var, 0.0)
    return (
        Belief(mean + p.kappa * dose_power(dose, p.learning_gamma), prior_var),
        prediction,
        innovation,
    )
