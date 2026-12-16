# uk-electrical-calc

Zero-dependency MIT Python library and command-line calculator for universal SI/IEC electrical engineering physics equations, maintained by [London Electrical Distributors](https://londonelectricaldistributors.co.uk/).

> **Reference Disclaimer:** Reference electrical physics calculator only — does not verify BS 7671 regulatory compliance or replace design/sign-off by a qualified electrician. This package contains **zero** copyrighted regulatory tables; voltage-drop (`mV/A/m`) and adiabatic (`k`) calculations strictly require caller-supplied constants.

## Features

- **Ohm's Law** (`ohms_law`): solve any two of `V`, `I`, `R`, `P` using exact `Decimal` arithmetic (`V = I * R`, `P = V * I`).
- **Single-Phase, Three-Phase & DC Power/Current** (`power_current`): convert between `kW`, `W`, `kVA`, and `A` (`I = P / (V * pf)` and `I = P / (sqrt(3) * V_LL * pf)`).
- **Power-Factor Correction** (`power_factor_correction`): theoretical capacitor bank sizing (`kVAr = P * (tan(acos(pf1)) - tan(acos(pf2)))`).
- **Ring-Final Continuity Math** (`ring_final_continuity`): expected cross-connected origin, midpoint `(r1 + r2) / 4`, and arbitrary ring-position readings.
- **Three-Phase Current Imbalance** (`three_phase_imbalance`): maximum-deviation percentage across L1/L2/L3 RMS currents.
- **Conduit & Trunking Geometric Fill** (`conduit_fill`, `trunking_fill`): circular and rectangular cross-sectional area ratios.
- **EV Charging Energy, Duration & Cost** (`ev_charging`): grid-side kWh, charge hours, and GBP cost from caller-supplied kWh and pence/kWh.
- **Voltage Drop (Caller-Supplied `mV/A/m`)** (`voltage_drop`): `mV = mV_per_A_m * I * L`.
- **Adiabatic Protective Conductor Sizing (Caller-Supplied `k`)** (`adiabatic_csa`): `S = sqrt(I^2 * t) / k`.

## Quick Start

```python
from uk_electrical_calc import (
    ohms_law,
    power_current,
    power_factor_correction,
    ring_final_continuity,
    conduit_fill,
    ev_charging,
    voltage_drop,
    adiabatic_csa,
)

print(ohms_law(voltage_v=230, current_a=10))
print(power_current(phase="three", voltage_v=400, power_kw=15, power_factor=0.85))
print(power_factor_correction(real_power_kw=100, initial_pf=0.80, target_pf=0.95))
print(ring_final_continuity(r1_ohm="0.52", rn_ohm="0.52", r2_ohm="0.86"))
print(conduit_fill(conduit_id_mm=20, cables=[(5, 4)]))
print(ev_charging(energy_kwh=40, charger_kw=7.4, tariff_pence_per_kwh=24.5, efficiency=0.9))
print(voltage_drop(mv_per_a_m=18, current_a=20, length_m=25, supply_voltage_v=230))
print(adiabatic_csa(fault_current_a=1000, disconnection_time_s=0.1, k_factor=115))
```

## CLI Usage

```bash
uk-electrical-calc ohms-law --voltage 230 --current 10
uk-electrical-calc power --phase three --voltage 400 --kw 15 --pf 0.85
uk-electrical-calc pfc --kw 100 --pf1 0.8 --pf2 0.95
uk-electrical-calc ring --r1 0.52 --rn 0.52 --r2 0.86
uk-electrical-calc conduit --id 20 --cable 5x4
uk-electrical-calc ev --kwh 40 --kw 7.4 --tariff 24.5 --efficiency 0.9
uk-electrical-calc vdrop --mv-per-a-m 18 --amps 20 --length 25 --voltage 230
uk-electrical-calc adiabatic --fault-current 1000 --time 0.1 --k 115
```

## Companion Calculators & Methodology

- Online calculators with worked steps: [https://londonelectricaldistributors.co.uk/tools](https://londonelectricaldistributors.co.uk/tools)
- Calculation methodology & rounding rules: [https://londonelectricaldistributors.co.uk/methodology](https://londonelectricaldistributors.co.uk/methodology)
- London trade counter directory: [https://londonelectricaldistributors.co.uk/distributors](https://londonelectricaldistributors.co.uk/distributors)

## Licence

MIT Licence — Copyright (c) 2026 Known by One, LLC (`contact@londonelectricaldistributors.co.uk`).
