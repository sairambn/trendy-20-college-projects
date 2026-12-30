"""Tests for StockIQ Forecast."""
import unittest
from app import engine
class StockTests(unittest.TestCase):
    def test_eoq_and_forecast(self):
        r=engine.analyze_sku({"annual_demand":1000,"order_cost_inr":500,"holding_cost_inr":50,"lead_days":7,"unit_cost_inr":100,"on_hand":5})
        self.assertAlmostEqual(r["eoq"],141.4,places=1)
        self.assertEqual(r["status"],"REORDER_NOW")
        fc=engine.exp_smoothing_forecast([100,110,120,130],0.4)
        self.assertEqual(len(fc["forecast"]),4)
if __name__=="__main__": unittest.main()
