"""Zero-dependency SI/IEC electrical engineering physics calculator.

Reference electrical physics calculator only — does not verify BS 7671
regulatory compliance or replace design/sign-off by a qualified electrician.
"""

from .physics import (
    DISCLAIMER,
    AdiabaticResult,
    ConduitFillResult,
    EvChargingResult,
    OhmsLawResult,
    PowerCurrentResult,
    PowerFactorCorrectionResult,
    RingFinalResult,
    RingReadings,
    ThreePhaseImbalanceResult,
    TrunkingFillResult,
    VoltageDropResult,
    adiabatic_csa,
    conduit_fill,
    ev_charging,
    ohms_law,
    power_current,
    power_factor_correction,
    ring_final_continuity,
    three_phase_imbalance,
    trunking_fill,
    voltage_drop,
)

__version__ = "1.0.0"

__all__ = [
    "__version__",
    "DISCLAIMER",
    "AdiabaticResult",
    "ConduitFillResult",
    "EvChargingResult",
    "OhmsLawResult",
    "PowerCurrentResult",
    "PowerFactorCorrectionResult",
    "RingFinalResult",
    "RingReadings",
    "ThreePhaseImbalanceResult",
    "TrunkingFillResult",
    "VoltageDropResult",
    "adiabatic_csa",
    "conduit_fill",
    "ev_charging",
    "ohms_law",
    "power_current",
    "power_factor_correction",
    "ring_final_continuity",
    "three_phase_imbalance",
    "trunking_fill",
    "voltage_drop",
]
