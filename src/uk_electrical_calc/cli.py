"""Command-line interface for uk-electrical-calc."""

from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional, Tuple

from .physics import (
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


def _parse_cable_spec(spec: str) -> Tuple[str, int]:
    parts = spec.lower().split("x")
    if len(parts) != 2:
        raise ValueError(f"Invalid cable spec '{spec}'; expected DIAMETERxCOUNT (e.g. 5x4).")
    return parts[0].strip(), int(parts[1].strip())


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="uk-electrical-calc",
        description="Reference SI/IEC electrical physics calculator CLI (zero regulatory tables).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_ohm = sub.add_parser("ohms-law", help="Solve V = I*R, P = V*I from any two quantities.")
    p_ohm.add_argument("-v", "--voltage", type=str)
    p_ohm.add_argument("-i", "--current", type=str)
    p_ohm.add_argument("-r", "--resistance", type=str)
    p_ohm.add_argument("-p", "--power", type=str)

    p_pow = sub.add_parser("power", help="Convert 1-phase/3-phase/DC kW, kVA, and Amps.")
    p_pow.add_argument("--phase", choices=("dc", "single", "three"), required=True)
    p_pow.add_argument("--voltage", required=True, type=str)
    p_pow.add_argument("--pf", default="1", type=str)
    p_pow.add_argument("--kw", type=str)
    p_pow.add_argument("--watts", type=str)
    p_pow.add_argument("--kva", type=str)
    p_pow.add_argument("--amps", type=str)

    p_pfc = sub.add_parser("pfc", help="Power-factor correction capacitor sizing (kVAr).")
    p_pfc.add_argument("--kw", required=True, type=str)
    p_pfc.add_argument("--pf1", required=True, type=str)
    p_pfc.add_argument("--pf2", required=True, type=str)

    p_ring = sub.add_parser("ring", help="Ring-final end-to-end continuity math (r1, rn, r2).")
    p_ring.add_argument("--r1", required=True, type=str)
    p_ring.add_argument("--rn", required=True, type=str)
    p_ring.add_argument("--r2", required=True, type=str)
    p_ring.add_argument("--position", type=str)

    p_bal = sub.add_parser("balance", help="Three-phase current imbalance percentage.")
    p_bal.add_argument("--l1", required=True, type=str)
    p_bal.add_argument("--l2", required=True, type=str)
    p_bal.add_argument("--l3", required=True, type=str)

    p_cond = sub.add_parser("conduit", help="Circular conduit geometric area fill percentage.")
    p_cond.add_argument("--id", required=True, type=str, help="Conduit inside diameter (mm).")
    p_cond.add_argument("--cable", action="append", required=True, help="DIAMETERxCOUNT (e.g. 5x4).")

    p_trunk = sub.add_parser("trunking", help="Rectangular trunking geometric area fill percentage.")
    p_trunk.add_argument("--width", required=True, type=str)
    p_trunk.add_argument("--height", required=True, type=str)
    p_trunk.add_argument("--cable", action="append", required=True, help="DIAMETERxCOUNT (e.g. 5x4).")

    p_ev = sub.add_parser("ev", help="EV charger grid energy, time, and cost.")
    p_ev.add_argument("--kwh", required=True, type=str)
    p_ev.add_argument("--kw", required=True, type=str)
    p_ev.add_argument("--tariff", required=True, type=str, help="Tariff in pence/kWh.")
    p_ev.add_argument("--efficiency", default="1", type=str)

    p_vd = sub.add_parser("vdrop", help="Voltage drop from caller-supplied mV/A/m.")
    p_vd.add_argument("--mv-per-a-m", required=True, type=str)
    p_vd.add_argument("--amps", required=True, type=str)
    p_vd.add_argument("--length", required=True, type=str)
    p_vd.add_argument("--voltage", default="230", type=str)

    p_ad = sub.add_parser("adiabatic", help="Adiabatic conductor CSA from caller-supplied k.")
    p_ad.add_argument("--fault-current", required=True, type=str)
    p_ad.add_argument("--time", required=True, type=str)
    p_ad.add_argument("--k", required=True, type=str)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "ohms-law":
            res = ohms_law(
                voltage_v=args.voltage,
                current_a=args.current,
                resistance_ohm=args.resistance,
                power_w=args.power,
            )
        elif args.command == "power":
            res = power_current(
                phase=args.phase,
                voltage_v=args.voltage,
                power_factor=args.pf,
                power_kw=args.kw,
                power_w=args.watts,
                apparent_kva=args.kva,
                current_a=args.amps,
            )
        elif args.command == "pfc":
            res = power_factor_correction(
                real_power_kw=args.kw, initial_pf=args.pf1, target_pf=args.pf2
            )
        elif args.command == "ring":
            res = ring_final_continuity(
                r1_ohm=args.r1, rn_ohm=args.rn, r2_ohm=args.r2, position=args.position
            )
        elif args.command == "balance":
            res = three_phase_imbalance(l1_a=args.l1, l2_a=args.l2, l3_a=args.l3)
        elif args.command == "conduit":
            cables = [_parse_cable_spec(c) for c in args.cable]
            res = conduit_fill(conduit_id_mm=args.id, cables=cables)
        elif args.command == "trunking":
            cables = [_parse_cable_spec(c) for c in args.cable]
            res = trunking_fill(width_mm=args.width, height_mm=args.height, cables=cables)
        elif args.command == "ev":
            res = ev_charging(
                energy_kwh=args.kwh,
                charger_kw=args.kw,
                tariff_pence_per_kwh=args.tariff,
                efficiency=args.efficiency,
            )
        elif args.command == "vdrop":
            res = voltage_drop(
                mv_per_a_m=args.mv_per_a_m,
                current_a=args.amps,
                length_m=args.length,
                supply_voltage_v=args.voltage,
            )
        else:
            res = adiabatic_csa(
                fault_current_a=args.fault_current,
                disconnection_time_s=args.time,
                k_factor=args.k,
            )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(res.to_dict(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
