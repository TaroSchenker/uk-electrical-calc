import json
import unittest
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from uk_electrical_calc import (
    DISCLAIMER,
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
from uk_electrical_calc.cli import main as cli_main


class TestElectricalPhysics(unittest.TestCase):
    def test_ohms_law_all_pairs(self):
        r1 = ohms_law(voltage_v=230, current_a=10)
        self.assertEqual(r1.resistance_ohm, Decimal("23.0000"))
        self.assertEqual(r1.power_w, Decimal("2300.0000"))
        self.assertEqual(r1.disclaimer, DISCLAIMER)

        r2 = ohms_law(voltage_v=230, resistance_ohm=23)
        self.assertEqual(r2.current_a, Decimal("10.0000"))
        self.assertEqual(r2.power_w, Decimal("2300.0000"))

        r3 = ohms_law(voltage_v=230, power_w=2300)
        self.assertEqual(r3.current_a, Decimal("10.0000"))
        self.assertEqual(r3.resistance_ohm, Decimal("23.0000"))

        r4 = ohms_law(current_a=10, resistance_ohm=23)
        self.assertEqual(r4.voltage_v, Decimal("230.0000"))
        self.assertEqual(r4.power_w, Decimal("2300.0000"))

        r5 = ohms_law(current_a=10, power_w=2300)
        self.assertEqual(r5.voltage_v, Decimal("230.0000"))
        self.assertEqual(r5.resistance_ohm, Decimal("23.0000"))

        r6 = ohms_law(resistance_ohm=23, power_w=2300)
        self.assertEqual(r6.voltage_v, Decimal("230.0000"))
        self.assertEqual(r6.current_a, Decimal("10.0000"))

        with self.assertRaises(ValueError):
            ohms_law(voltage_v=230)
        with self.assertRaises(ValueError):
            ohms_law(voltage_v=-10, current_a=2)

    def test_power_current(self):
        s1 = power_current(phase="single", voltage_v=230, power_kw="7.36", power_factor=1)
        self.assertEqual(s1.current_a, Decimal("32.0000"))
        self.assertEqual(s1.apparent_power_kva, Decimal("7.3600"))
        self.assertEqual(s1.reactive_power_kvar, Decimal("0.0000"))

        t3 = power_current(phase="three", voltage_v=400, power_kw=15, power_factor="0.85")
        self.assertEqual(t3.current_a, Decimal("25.4713"))
        self.assertEqual(t3.current_a_rounded_up, Decimal("25.48"))
        self.assertEqual(t3.apparent_power_kva, Decimal("17.6471"))
        self.assertEqual(t3.reactive_power_kvar, Decimal("9.2962"))

        dc = power_current(phase="dc", voltage_v=48, current_a=25)
        self.assertEqual(dc.real_power_w, Decimal("1200.00"))

        with self.assertRaises(ValueError):
            power_current(phase="dc", voltage_v=48, current_a=10, power_factor="0.9")

    def test_power_factor_correction(self):
        r = power_factor_correction(real_power_kw=100, initial_pf="0.8", target_pf="1")
        self.assertEqual(r.required_capacitor_kvar, Decimal("75.000"))
        self.assertEqual(r.initial_kva, Decimal("125.000"))
        self.assertEqual(r.target_kva, Decimal("100.000"))

        r2 = power_factor_correction(real_power_kw=100, initial_pf="0.8", target_pf="0.95")
        self.assertEqual(r2.required_capacitor_kvar, Decimal("42.132"))

        with self.assertRaises(ValueError):
            power_factor_correction(real_power_kw=100, initial_pf="0.95", target_pf="0.8")

    def test_ring_final_continuity(self):
        r = ring_final_continuity(r1_ohm="0.52", rn_ohm="0.52", r2_ohm="0.86", position="0.25")
        self.assertEqual(r.line_neutral.at_midpoint_ohm, Decimal("0.2600"))
        self.assertEqual(r.line_neutral.at_origin_ohm, Decimal("0.2600"))
        self.assertEqual(r.line_cpc.at_midpoint_ohm, Decimal("0.3450"))
        self.assertEqual(r.line_cpc.at_origin_ohm, Decimal("0.3241"))
        self.assertEqual(r.line_cpc.at_position_ohm, Decimal("0.3398"))

    def test_three_phase_imbalance(self):
        r = three_phase_imbalance(l1_a=10, l2_a=20, l3_a=30)
        self.assertEqual(r.average_a, Decimal("20.000"))
        self.assertEqual(r.imbalance_pct, Decimal("50.00"))
        eq = three_phase_imbalance(l1_a=16, l2_a=16, l3_a=16)
        self.assertEqual(eq.imbalance_pct, Decimal("0.00"))

    def test_conduit_and_trunking_fill(self):
        cf = conduit_fill(conduit_id_mm=20, cables=[(5, 4)])
        self.assertEqual(cf.fill_pct, Decimal("25.00"))
        self.assertEqual(cf.cable_count, 4)

        tf = trunking_fill(width_mm=50, height_mm=25, cables=[(5, 4)])
        self.assertEqual(tf.trunking_area_mm2, Decimal("1250.00"))
        self.assertEqual(tf.total_cable_area_mm2, Decimal("78.540"))
        self.assertEqual(tf.fill_pct, Decimal("6.28"))

    def test_ev_charging(self):
        r = ev_charging(energy_kwh=40, charger_kw="7.4", tariff_pence_per_kwh="24.5", efficiency="0.9")
        self.assertEqual(r.grid_energy_kwh, Decimal("44.444"))
        self.assertEqual(r.charge_time_hours, Decimal("6.01"))
        self.assertEqual(r.session_cost_gbp, Decimal("10.89"))

    def test_voltage_drop_caller_supplied(self):
        r = voltage_drop(mv_per_a_m=18, current_a=20, length_m=25, supply_voltage_v=230)
        self.assertEqual(r.drop_mv, Decimal("9000.00"))
        self.assertEqual(r.drop_v, Decimal("9.000"))
        self.assertEqual(r.drop_pct, Decimal("3.91"))
        self.assertEqual(r.load_voltage_v, Decimal("221.000"))

    def test_adiabatic_caller_supplied(self):
        r = adiabatic_csa(fault_current_a=1000, disconnection_time_s="0.1", k_factor=115)
        self.assertEqual(r.let_through_i2t, Decimal("100000.00"))
        self.assertEqual(r.min_csa_mm2, Decimal("2.7498"))
        self.assertEqual(r.min_csa_mm2_rounded_up, Decimal("2.750"))

    def test_cli_json_output(self):
        buf = StringIO()
        with patch("sys.stdout", buf):
            rc = cli_main(["vdrop", "--mv-per-a-m", "18", "--amps", "20", "--length", "25", "--voltage", "230"])
        self.assertEqual(rc, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["drop_v"], "9.000")
        self.assertIn("does not verify BS 7671", payload["disclaimer"])


if __name__ == "__main__":
    unittest.main()
