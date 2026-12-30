"""Tests for FoodGuard Fresh."""
import unittest
from app import engine
class FoodTests(unittest.TestCase):
    def test_q10_spoilage_and_menu(self):
        cold=engine.predict_shelf_life("Fresh Milk",4,24)
        warm=engine.predict_shelf_life("Fresh Milk",16,24)
        self.assertGreater(cold["remaining_hours"],warm["remaining_hours"])
        m=engine.menu_engineering()
        self.assertEqual(len(m["dishes"]),6)
if __name__=="__main__": unittest.main()
