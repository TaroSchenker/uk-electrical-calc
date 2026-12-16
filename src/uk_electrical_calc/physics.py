"""Pure SI/IEC electrical physics equations using exact Decimal arithmetic.

Contains zero copyrighted regulatory tables. Voltage drop and adiabatic
protective conductor equations require strictly caller-supplied mV/A/m and k
parameters.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, ROUND_UP
from typing import Iterable, Optional, Sequence, Tuple, Union

DISCLAIMER = (
    "Reference electrical physics calculator only — does not verify BS 7671 "
    "regulatory compliance or replace design/sign-off by a qualified electrician."
)

Number = Union[int, float, str, Decimal]
_PI = Decimal("3.1415926535897932384626433832795028841971")
_SQRT3 = Decimal("3").sqrt()


def _to_dec(value: Number, name: str, *, min_val: Optional[Decimal] = None,
            max_val: Optional[Decimal] = None, allow_zero: bool = False) -> Decimal:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a finite number, not bool.")
    try:
        d = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a valid finite number.") from exc
    if not d.is_finite():
        raise ValueError(f"{name} must be finite.")
    if allow_zero:
        if d < 0:
            raise ValueError(f"{name} must be non-negative.")
    else:
        if d <= 0:
            raise ValueError(f"{name} must be strictly positive.")
    if min_val is not None and d < min_val:
        raise ValueError(f"{name} must be >= {min_val}.")
    if max_val is not None and d > max_val:
        raise ValueError(f"{name} must be <= {max_val}.")
    return d


def _round_dp(value: Decimal, places: int, mode: str = ROUND_HALF_UP) -> Decimal:
    quant = Decimal("1").scaleb(-places)
    return value.quantize(quant, rounding=mode)


@dataclass(frozen=True)
class OhmsLawResult:
    voltage_v: Decimal
    current_a: Decimal
    resistance_ohm: Decimal
    power_w: Decimal
    formula: str
    disclaimer: str = DISCLAIMER

    def to_dict(self) -> dict:
        d = asdict(self)
        for k in ("voltage_v", "current_a", "resistance_ohm", "power_w"):
            d[k] = str(d[k])
        return d


def ohms_law(
    *,
    voltage_v: Optional[Number] = None,
    current_a: Optional[Number] = None,
    resistance_ohm: Optional[Number] = None,
    power_w: Optional[Number] = None,
) -> OhmsLawResult:
    """Solve Ohm's law (V = I*R, P = V*I) from exactly two positive quantities."""
    provided = {
        k: v
        for k, v in (
            ("voltage_v", voltage_v),
            ("current_a", current_a),
            ("resistance_ohm", resistance_ohm),
            ("power_w", power_w),
        )
        if v is not None
    }
    if len(provided) != 2:
        raise ValueError("Provide exactly two of voltage_v, current_a, resistance_ohm, power_w.")

    vals = {
        k: _to_dec(v, k, max_val=Decimal("1000000000"))
        for k, v in provided.items()
    }
    v = vals.get("voltage_v")
    i = vals.get("current_a")
    r = vals.get("resistance_ohm")
    p = vals.get("power_w")

    if v is not None and i is not None:
        r = v / i
        p = v * i
        formula = "R = V / I; P = V * I"
    elif v is not None and r is not None:
        i = v / r
        p = (v * v) / r
        formula = "I = V / R; P = V^2 / R"
    elif v is not None and p is not None:
        i = p / v
        r = (v * v) / p
        formula = "I = P / V; R = V^2 / P"
    elif i is not None and r is not None:
        v = i * r
        p = (i * i) * r
        formula = "V = I * R; P = I^2 * R"
    elif i is not None and p is not None:
        v = p / i
        r = p / (i * i)
        formula = "V = P / I; R = P / I^2"
    else:
        assert r is not None and p is not None
        v = (p * r).sqrt()
        i = (p / r).sqrt()
        formula = "V = sqrt(P * R); I = sqrt(P / R)"

    return OhmsLawResult(
        voltage_v=_round_dp(v, 4),
        current_a=_round_dp(i, 4),
        resistance_ohm=_round_dp(r, 4),
        power_w=_round_dp(p, 4),
        formula=formula,
    )


@dataclass(frozen=True)
class PowerCurrentResult:
    phase: str
    voltage_v: Decimal
    power_factor: Decimal
    current_a: Decimal
    current_a_rounded_up: Decimal
    real_power_w: Decimal
    real_power_kw: Decimal
    apparent_power_va: Decimal
    apparent_power_kva: Decimal
    reactive_power_var: Decimal
    reactive_power_kvar: Decimal
    formula: str
    disclaimer: str = DISCLAIMER

    def to_dict(self) -> dict:
        d = asdict(self)
        for k, val in list(d.items()):
            if isinstance(val, Decimal):
                d[k] = str(val)
        return d


def power_current(
    *,
    phase: str,
    voltage_v: Number,
    power_factor: Number = 1,
    power_kw: Optional[Number] = None,
    power_w: Optional[Number] = None,
    apparent_kva: Optional[Number] = None,
    current_a: Optional[Number] = None,
) -> PowerCurrentResult:
    """Convert between kW/W/kVA and Amps for DC, single-phase, or balanced three-phase."""
    phase_norm = phase.strip().lower()
    if phase_norm not in ("dc", "single", "three"):
        raise ValueError("phase must be 'dc', 'single', or 'three'.")

    v = _to_dec(voltage_v, "voltage_v", max_val=Decimal("100000"))
    pf = _to_dec(power_factor, "power_factor", max_val=Decimal("1"))
    if phase_norm == "dc" and pf != Decimal("1"):
        raise ValueError("DC circuits require power_factor == 1.")

    given = [
        (k, val)
        for k, val in (
            ("power_kw", power_kw),
            ("power_w", power_w),
            ("apparent_kva", apparent_kva),
            ("current_a", current_a),
        )
        if val is not None
    ]
    if len(given) != 1:
        raise ValueError("Provide exactly one of power_kw, power_w, apparent_kva, or current_a.")

    kind, raw = given[0]
    val = _to_dec(raw, kind, max_val=Decimal("1000000000"))
    k_u = _SQRT3 * v if phase_norm == "three" else v

    if kind == "current_a":
        amps = val
        apparent_va = k_u * amps
        real_w = apparent_va * pf
        formula = (
            "P = sqrt(3) * V_LL * I * pf"
            if phase_norm == "three"
            else ("P = V * I * pf" if phase_norm == "single" else "P = V * I")
        )
    elif kind == "power_kw":
        real_w = val * Decimal("1000")
        apparent_va = real_w / pf
        amps = real_w / (k_u * pf)
        formula = (
            "I = P / (sqrt(3) * V_LL * pf)"
            if phase_norm == "three"
            else ("I = P / (V * pf)" if phase_norm == "single" else "I = P / V")
        )
    elif kind == "power_w":
        real_w = val
        apparent_va = real_w / pf
        amps = real_w / (k_u * pf)
        formula = (
            "I = P / (sqrt(3) * V_LL * pf)"
            if phase_norm == "three"
            else ("I = P / (V * pf)" if phase_norm == "single" else "I = P / V")
        )
    else:
        apparent_va = val * Decimal("1000")
        amps = apparent_va / k_u
        real_w = apparent_va * pf
        formula = (
            "I = S / (sqrt(3) * V_LL); P = S * pf"
            if phase_norm == "three"
            else "I = S / V; P = S * pf"
        )

    sin_phi = ((Decimal("1") - pf) * (Decimal("1") + pf)).sqrt()
    reactive_var = apparent_va * sin_phi

    return PowerCurrentResult(
        phase=phase_norm,
        voltage_v=_round_dp(v, 2),
        power_factor=_round_dp(pf, 4),
        current_a=_round_dp(amps, 4),
        current_a_rounded_up=_round_dp(amps, 2, ROUND_UP),
        real_power_w=_round_dp(real_w, 2),
        real_power_kw=_round_dp(real_w / Decimal("1000"), 4),
        apparent_power_va=_round_dp(apparent_va, 2),
        apparent_power_kva=_round_dp(apparent_va / Decimal("1000"), 4),
        reactive_power_var=_round_dp(reactive_var, 2),
        reactive_power_kvar=_round_dp(reactive_var / Decimal("1000"), 4),
        formula=formula,
    )


@dataclass(frozen=True)
class PowerFactorCorrectionResult:
    real_power_kw: Decimal
    initial_pf: Decimal
    target_pf: Decimal
    initial_kva: Decimal
    target_kva: Decimal
    kva_reduction: Decimal
    initial_kvar: Decimal
    target_kvar: Decimal
    required_capacitor_kvar: Decimal
    formula: str = "Qc (kVAr) = P_kW * (tan(acos(pf1)) - tan(acos(pf2)))"
    disclaimer: str = DISCLAIMER

    def to_dict(self) -> dict:
        d = asdict(self)
        for k, val in list(d.items()):
            if isinstance(val, Decimal):
                d[k] = str(val)
        return d


def power_factor_correction(
    *,
    real_power_kw: Number,
    initial_pf: Number,
    target_pf: Number,
) -> PowerFactorCorrectionResult:
    """Calculate theoretical reactive compensation (kVAr) for a sinusoidal lagging load."""
    p = _to_dec(real_power_kw, "real_power_kw", max_val=Decimal("1000000"))
    pf1 = _to_dec(initial_pf, "initial_pf", max_val=Decimal("1"))
    pf2 = _to_dec(target_pf, "target_pf", max_val=Decimal("1"))
    if pf2 < pf1:
        raise ValueError("target_pf must be greater than or equal to initial_pf.")

    tan1 = ((Decimal("1") - pf1) * (Decimal("1") + pf1)).sqrt() / pf1
    tan2 = ((Decimal("1") - pf2) * (Decimal("1") + pf2)).sqrt() / pf2
    q1 = p * tan1
    q2 = p * tan2
    qc = q1 - q2
    s1 = p / pf1
    s2 = p / pf2

    return PowerFactorCorrectionResult(
        real_power_kw=_round_dp(p, 4),
        initial_pf=_round_dp(pf1, 4),
        target_pf=_round_dp(pf2, 4),
        initial_kva=_round_dp(s1, 3),
        target_kva=_round_dp(s2, 3),
        kva_reduction=_round_dp(s1 - s2, 3),
        initial_kvar=_round_dp(q1, 3),
        target_kvar=_round_dp(q2, 3),
        required_capacitor_kvar=_round_dp(qc, 3),
    )


@dataclass(frozen=True)
class RingReadings:
    at_origin_ohm: Decimal
    at_midpoint_ohm: Decimal
    at_position_ohm: Optional[Decimal]


@dataclass(frozen=True)
class RingFinalResult:
    r1_ohm: Decimal
    rn_ohm: Decimal
    r2_ohm: Decimal
    line_neutral: RingReadings
    line_cpc: RingReadings
    formula: str = "Midpoint = (r1 + r2) / 4; Origin = (r1 * r2) / (r1 + r2)"
    disclaimer: str = DISCLAIMER

    def to_dict(self) -> dict:
        return {
            "r1_ohm": str(self.r1_ohm),
            "rn_ohm": str(self.rn_ohm),
            "r2_ohm": str(self.r2_ohm),
            "line_neutral": {
                "at_origin_ohm": str(self.line_neutral.at_origin_ohm),
                "at_midpoint_ohm": str(self.line_neutral.at_midpoint_ohm),
                "at_position_ohm": (
                    str(self.line_neutral.at_position_ohm)
                    if self.line_neutral.at_position_ohm is not None
                    else None
                ),
            },
            "line_cpc": {
                "at_origin_ohm": str(self.line_cpc.at_origin_ohm),
                "at_midpoint_ohm": str(self.line_cpc.at_midpoint_ohm),
                "at_position_ohm": (
                    str(self.line_cpc.at_position_ohm)
                    if self.line_cpc.at_position_ohm is not None
                    else None
                ),
            },
            "formula": self.formula,
            "disclaimer": self.disclaimer,
        }


def _ring_pair(a: Decimal, b: Decimal, pos: Optional[Decimal]) -> RingReadings:
    total = a + b
    midpoint = _round_dp(total / Decimal("4"), 4)
    origin = midpoint if a == b else _round_dp((a * b) / total, 4)
    at_pos: Optional[Decimal] = None
    if pos is not None:
        x = Decimal("1") - pos if pos > Decimal("0.5") else pos
        if a == b or x == Decimal("0.5"):
            at_pos = midpoint
        elif x == 0:
            at_pos = origin
        else:
            comp = Decimal("1") - x
            first = comp * a + x * b
            second = x * a + comp * b
            at_pos = _round_dp((first * second) / total, 4)
    return RingReadings(at_origin_ohm=origin, at_midpoint_ohm=midpoint, at_position_ohm=at_pos)


def ring_final_continuity(
    *,
    r1_ohm: Number,
    rn_ohm: Number,
    r2_ohm: Number,
    position: Optional[Number] = None,
) -> RingFinalResult:
    """Compute expected ring-final cross-connection continuity readings from r1, rn, r2."""
    r1 = _to_dec(r1_ohm, "r1_ohm", max_val=Decimal("10"))
    rn = _to_dec(rn_ohm, "rn_ohm", max_val=Decimal("10"))
    r2 = _to_dec(r2_ohm, "r2_ohm", max_val=Decimal("10"))
    pos = (
        _to_dec(position, "position", min_val=Decimal("0"), max_val=Decimal("1"), allow_zero=True)
        if position is not None
        else None
    )
    return RingFinalResult(
        r1_ohm=_round_dp(r1, 4),
        rn_ohm=_round_dp(rn, 4),
        r2_ohm=_round_dp(r2, 4),
        line_neutral=_ring_pair(r1, rn, pos),
        line_cpc=_ring_pair(r1, r2, pos),
    )


@dataclass(frozen=True)
class ThreePhaseImbalanceResult:
    l1_a: Decimal
    l2_a: Decimal
    l3_a: Decimal
    average_a: Decimal
    max_deviation_a: Decimal
    imbalance_pct: Decimal
    formula: str = "Imbalance % = max(|I - mean(I)|) / mean(I) * 100"
    disclaimer: str = DISCLAIMER

    def to_dict(self) -> dict:
        d = asdict(self)
        for k, val in list(d.items()):
            if isinstance(val, Decimal):
                d[k] = str(val)
        return d


def three_phase_imbalance(
    *,
    l1_a: Number,
    l2_a: Number,
    l3_a: Number,
) -> ThreePhaseImbalanceResult:
    """Calculate maximum-deviation percentage imbalance across three RMS line currents."""
    a = _to_dec(l1_a, "l1_a", max_val=Decimal("100000"), allow_zero=True)
    b = _to_dec(l2_a, "l2_a", max_val=Decimal("100000"), allow_zero=True)
    c = _to_dec(l3_a, "l3_a", max_val=Decimal("100000"), allow_zero=True)
    total = a + b + c
    if total == 0:
        raise ValueError("At least one phase current must be positive.")
    avg = total / Decimal("3")
    max_dev = max(abs(a - avg), abs(b - avg), abs(c - avg))
    pct = (max_dev / avg) * Decimal("100")
    return ThreePhaseImbalanceResult(
        l1_a=_round_dp(a, 2),
        l2_a=_round_dp(b, 2),
        l3_a=_round_dp(c, 2),
        average_a=_round_dp(avg, 3),
        max_deviation_a=_round_dp(max_dev, 3),
        imbalance_pct=_round_dp(pct, 2),
    )


@dataclass(frozen=True)
class ConduitFillResult:
    conduit_id_mm: Decimal
    conduit_area_mm2: Decimal
    total_cable_area_mm2: Decimal
    cable_count: int
    fill_pct: Decimal
    formula: str = "Fill % = sum(n * d^2) / D^2 * 100"
    disclaimer: str = DISCLAIMER

    def to_dict(self) -> dict:
        d = asdict(self)
        for k, val in list(d.items()):
            if isinstance(val, Decimal):
                d[k] = str(val)
        return d


def _parse_cable_groups(cables: Sequence[Tuple[Number, int]]) -> Tuple[Decimal, int]:
    if not cables or len(cables) > 50:
        raise ValueError("Provide between 1 and 50 cable groups as (diameter_mm, count) tuples.")
    sum_nd2 = Decimal("0")
    total_count = 0
    for idx, item in enumerate(cables):
        if len(item) != 2:
            raise ValueError(f"Cable group {idx} must be a (diameter_mm, count) pair.")
        d_mm = _to_dec(item[0], f"cables[{idx}].diameter_mm", max_val=Decimal("500"))
        count = item[1]
        if isinstance(count, bool) or not isinstance(count, int) or count <= 0 or count > 10000:
            raise ValueError(f"cables[{idx}].count must be an integer between 1 and 10000.")
        sum_nd2 += Decimal(count) * d_mm * d_mm
        total_count += count
    return sum_nd2, total_count


def conduit_fill(
    *,
    conduit_id_mm: Number,
    cables: Sequence[Tuple[Number, int]],
) -> ConduitFillResult:
    """Calculate geometric cross-sectional area fill % for round cables in a round conduit."""
    d_id = _to_dec(conduit_id_mm, "conduit_id_mm", max_val=Decimal("1000"))
    sum_nd2, total_count = _parse_cable_groups(cables)
    conduit_area = (_PI * d_id * d_id) / Decimal("4")
    cable_area = (_PI * sum_nd2) / Decimal("4")
    fill_pct = (sum_nd2 / (d_id * d_id)) * Decimal("100")
    return ConduitFillResult(
        conduit_id_mm=_round_dp(d_id, 2),
        conduit_area_mm2=_round_dp(conduit_area, 3),
        total_cable_area_mm2=_round_dp(cable_area, 3),
        cable_count=total_count,
        fill_pct=_round_dp(fill_pct, 2),
    )


@dataclass(frozen=True)
class TrunkingFillResult:
    width_mm: Decimal
    height_mm: Decimal
    trunking_area_mm2: Decimal
    total_cable_area_mm2: Decimal
    cable_count: int
    fill_pct: Decimal
    formula: str = "Fill % = sum(n * pi * d^2 / 4) / (W * H) * 100"
    disclaimer: str = DISCLAIMER

    def to_dict(self) -> dict:
        d = asdict(self)
        for k, val in list(d.items()):
            if isinstance(val, Decimal):
                d[k] = str(val)
        return d


def trunking_fill(
    *,
    width_mm: Number,
    height_mm: Number,
    cables: Sequence[Tuple[Number, int]],
) -> TrunkingFillResult:
    """Calculate geometric cross-sectional area fill % for round cables in rectangular trunking."""
    w = _to_dec(width_mm, "width_mm", max_val=Decimal("2000"))
    h = _to_dec(height_mm, "height_mm", max_val=Decimal("2000"))
    sum_nd2, total_count = _parse_cable_groups(cables)
    trunking_area = w * h
    cable_area = (_PI * sum_nd2) / Decimal("4")
    fill_pct = (cable_area / trunking_area) * Decimal("100")
    return TrunkingFillResult(
        width_mm=_round_dp(w, 2),
        height_mm=_round_dp(h, 2),
        trunking_area_mm2=_round_dp(trunking_area, 2),
        total_cable_area_mm2=_round_dp(cable_area, 3),
        cable_count=total_count,
        fill_pct=_round_dp(fill_pct, 2),
    )


@dataclass(frozen=True)
class EvChargingResult:
    usable_energy_kwh: Decimal
    efficiency: Decimal
    grid_energy_kwh: Decimal
    charger_power_kw: Decimal
    charge_time_hours: Decimal
    tariff_pence_per_kwh: Decimal
    session_cost_gbp: Decimal
    formula: str = "Grid kWh = usable_kWh / eff; Time = Grid kWh / kW; Cost (£) = Grid kWh * p/kWh / 100"
    disclaimer: str = DISCLAIMER

    def to_dict(self) -> dict:
        d = asdict(self)
        for k, val in list(d.items()):
            if isinstance(val, Decimal):
                d[k] = str(val)
        return d


def ev_charging(
    *,
    energy_kwh: Number,
    charger_kw: Number,
    tariff_pence_per_kwh: Number,
    efficiency: Number = 1,
) -> EvChargingResult:
    """Calculate EV charging grid energy, duration, and cost from caller-supplied kWh & p/kWh."""
    kwh = _to_dec(energy_kwh, "energy_kwh", max_val=Decimal("5000"))
    kw = _to_dec(charger_kw, "charger_kw", max_val=Decimal("1000"))
    tariff = _to_dec(tariff_pence_per_kwh, "tariff_pence_per_kwh", max_val=Decimal("1000"), allow_zero=True)
    eff = _to_dec(efficiency, "efficiency", min_val=Decimal("0.5"), max_val=Decimal("1"))

    grid_kwh = kwh / eff
    hours = grid_kwh / kw
    cost_gbp = (grid_kwh * tariff) / Decimal("100")
    return EvChargingResult(
        usable_energy_kwh=_round_dp(kwh, 3),
        efficiency=_round_dp(eff, 4),
        grid_energy_kwh=_round_dp(grid_kwh, 3),
        charger_power_kw=_round_dp(kw, 3),
        charge_time_hours=_round_dp(hours, 2),
        tariff_pence_per_kwh=_round_dp(tariff, 2),
        session_cost_gbp=_round_dp(cost_gbp, 2),
    )


@dataclass(frozen=True)
class VoltageDropResult:
    mv_per_a_m: Decimal
    current_a: Decimal
    length_m: Decimal
    supply_voltage_v: Decimal
    drop_mv: Decimal
    drop_v: Decimal
    drop_pct: Decimal
    load_voltage_v: Decimal
    formula: str = "mV = mV_per_A_m * I * L; V_drop = mV / 1000; % = V_drop / V_supply * 100"
    disclaimer: str = DISCLAIMER

    def to_dict(self) -> dict:
        d = asdict(self)
        for k, val in list(d.items()):
            if isinstance(val, Decimal):
                d[k] = str(val)
        return d


def voltage_drop(
    *,
    mv_per_a_m: Number,
    current_a: Number,
    length_m: Number,
    supply_voltage_v: Number = 230,
) -> VoltageDropResult:
    """Calculate circuit voltage drop strictly from caller-supplied mV/A/m coefficient."""
    coeff = _to_dec(mv_per_a_m, "mv_per_a_m", max_val=Decimal("1000"))
    amps = _to_dec(current_a, "current_a", max_val=Decimal("100000"))
    length = _to_dec(length_m, "length_m", max_val=Decimal("10000"))
    v_sup = _to_dec(supply_voltage_v, "supply_voltage_v", max_val=Decimal("100000"))

    drop_mv = coeff * amps * length
    drop_v = drop_mv / Decimal("1000")
    drop_pct = (drop_v / v_sup) * Decimal("100")
    load_v = v_sup - drop_v

    return VoltageDropResult(
        mv_per_a_m=_round_dp(coeff, 4),
        current_a=_round_dp(amps, 3),
        length_m=_round_dp(length, 3),
        supply_voltage_v=_round_dp(v_sup, 2),
        drop_mv=_round_dp(drop_mv, 2),
        drop_v=_round_dp(drop_v, 3),
        drop_pct=_round_dp(drop_pct, 2),
        load_voltage_v=_round_dp(load_v, 3),
    )


@dataclass(frozen=True)
class AdiabaticResult:
    fault_current_a: Decimal
    disconnection_time_s: Decimal
    k_factor: Decimal
    let_through_i2t: Decimal
    min_csa_mm2: Decimal
    min_csa_mm2_rounded_up: Decimal
    formula: str = "S (mm^2) = sqrt(I^2 * t) / k"
    disclaimer: str = DISCLAIMER

    def to_dict(self) -> dict:
        d = asdict(self)
        for k, val in list(d.items()):
            if isinstance(val, Decimal):
                d[k] = str(val)
        return d


def adiabatic_csa(
    *,
    fault_current_a: Number,
    disconnection_time_s: Number,
    k_factor: Number,
) -> AdiabaticResult:
    """Calculate minimum protective conductor CSA from strictly caller-supplied k."""
    fault_i = _to_dec(fault_current_a, "fault_current_a", max_val=Decimal("1000000"))
    time_s = _to_dec(disconnection_time_s, "disconnection_time_s", max_val=Decimal("100"))
    k = _to_dec(k_factor, "k_factor", max_val=Decimal("1000"))

    i2t = (fault_i * fault_i) * time_s
    csa = i2t.sqrt() / k

    return AdiabaticResult(
        fault_current_a=_round_dp(fault_i, 2),
        disconnection_time_s=_round_dp(time_s, 4),
        k_factor=_round_dp(k, 2),
        let_through_i2t=_round_dp(i2t, 2),
        min_csa_mm2=_round_dp(csa, 4),
        min_csa_mm2_rounded_up=_round_dp(csa, 3, ROUND_UP),
    )
