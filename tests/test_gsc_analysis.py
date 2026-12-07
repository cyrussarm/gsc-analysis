import unittest
from load_csv import normalize_fa
import pandas as pd
from clean import clean
from low_ctr import low_ctr
from aggregate import aggregate
from compare_periods import compare_periods
from classify_intent_details import classify_intent_details

class GSCAnalysisTests(unittest.TestCase):
    def test_normalize_fa(self):
        self.assertEqual(normalize_fa("دكتر"), "دکتر")
        self.assertEqual(normalize_fa("ي"), "ی")
        self.assertEqual(normalize_fa("دکتـر"), "دکتر")
        self.assertEqual(normalize_fa("  دکتر   هادوی  "), "دکتر هادوی")
        self.assertEqual(normalize_fa("۱۲۳"), "123")
        self.assertEqual(normalize_fa("١٢٣"), "123")
        self.assertIsNone(normalize_fa(None))
        self.assertEqual(normalize_fa(123), 123)

    def test_clean(self):
        raw = pd.DataFrame({
        "query": ["ي کلمه", "ی کلمه", "bad", "zero", "negative", "over"],
        "clicks": [1, 2, 1, 0, -1, 5],
        "impressions": [10, 20, 0, 0, 10, 3],
        "ctr": [.9, .9, .1, 0, -.1, 1.67],
        "position": [2, 4, 3, 3, 3, 3], })

        cleaned = clean(raw)

        # ۳ ردیف معتبر: دو "ی کلمه" (ادغام‌شده) + "over"
        self.assertEqual(len(cleaned), 3)

        # query نرمال شده
        self.assertIn("ی کلمه", cleaned["query"].values)

        # quality
        q = cleaned.attrs["quality"]
        self.assertEqual(q["input_rows"], 6)
        self.assertEqual(q["output_rows"], 3)
        self.assertEqual(q["excluded_rows"], 3)
    
        # ctr دوباره محاسبه شده
        self.assertAlmostEqual(cleaned.loc[cleaned["query"] == "over", "ctr"].iloc[0], 5/3)

    def test_aggregate(self):    
        raw = pd.DataFrame({
            "query": ["x", "x", "y"],
            "clicks": [1, 2, 5],
            "impressions": [10, 20, 3],
            "position": [2, 4, 3],
        })
        result = aggregate(raw, "query")

        x = result[result["query"] == "x"].iloc[0]
        self.assertEqual(x["clicks"], 3)
        self.assertEqual(x["impressions"], 30)
        self.assertAlmostEqual(x["ctr"], 0.1)
        self.assertAlmostEqual(x["position"], 100/30)   # (2*10 + 4*20) / 30

        y = result[result["query"] == "y"].iloc[0]
        self.assertEqual(y["clicks"], 5)
        self.assertAlmostEqual(y["position"], 3.0)

        empty = pd.DataFrame(columns=["query", "clicks", "impressions", "position"])
        result_empty = aggregate(empty, "query")
        self.assertTrue(result_empty.empty)
        self.assertIn("ctr", result_empty.columns)

    def test_compare_periods(self):    
        cur = pd.DataFrame({
            "query": ["a", "b", "d"],
            "clicks": [10, 5, 3],
            "impressions": [100, 200, 50],
            "position": [2, 8, 5],
        })
        prev = pd.DataFrame({
            "query": ["a", "b", "c"],
            "clicks": [8, 10, 4],
            "impressions": [80, 150, 40],
            "position": [3, 6, 7],
        })
        result = compare_periods(cur, prev).set_index("query")

        self.assertTrue(result.loc["a", "observed_both_periods"])
        self.assertEqual(result.loc["a", "clicks_change"], 2)
        self.assertAlmostEqual(result.loc["a", "position_change"], -1.0)

        self.assertTrue(result.loc["b", "observed_both_periods"])
        self.assertEqual(result.loc["b", "clicks_change"], -5)

        self.assertFalse(result.loc["c", "observed_both_periods"])
        self.assertEqual(result.loc["c", "clicks_change"], -4)
        self.assertTrue(pd.isna(result.loc["c", "position_change"]))

        self.assertFalse(result.loc["d", "observed_both_periods"])
        self.assertEqual(result.loc["d", "clicks_change"], 3)
        self.assertTrue(pd.isna(result.loc["d", "position_change"]))

    def test_classify_intent(self):    
        self.assertEqual(classify_intent_details("رزرو نوبت دکتر متخصص")["intent"], "تراکنشی")
        self.assertEqual(classify_intent_details("علائم اضطراب چیست")["intent"], "اطلاعاتی")
        self.assertEqual(classify_intent_details("آدرس کلینیک روانپزشکی")["intent"], "ناوبری")
        self.assertEqual(classify_intent_details("روانپزشک")["intent"], "نامشخص")
        self.assertEqual(classify_intent_details("")["intent"], "نامشخص")

    def test_low_ctr(self):    
        raw = pd.DataFrame({
            "query": ["a", "b", "c", "d"],
            "clicks": [1, 1, 50, 1],
            "impressions": [1000, 1000, 1000, 100],
            "position": [5, 5, 5, 5],
        })
        result = low_ctr(raw, min_impr=200, max_ctr=0.02)

        # فقط "a" و "b" (ctr=0.001) باید باشند، "d" چون impressions=100 < 200 حذف می‌شود
        self.assertEqual(len(result), 2)
        self.assertIn("a", result["query"].values)
        self.assertIn("b", result["query"].values)
        self.assertNotIn("c", result["query"].values)  # ctr=0.05 > 0.02
        self.assertNotIn("d", result["query"].values)  # impressions=100 < 200

    def test_low_ctr_validation(self):
        df = pd.DataFrame({
            "query": ["a", "b"],
            "clicks": [1, 2],
            "impressions": [100, 200],
            "position": [2, 3],
        })
        # ورودی‌های معتبر
        low_ctr(df, max_ctr=0.02)
        low_ctr(df, min_impr=0)
        # نوع داده نامعتبر
        with self.assertRaises(TypeError):
            low_ctr(df, max_ctr="0.02")
        with self.assertRaises(TypeError):
            low_ctr(df, min_impr="200")
        with self.assertRaises(TypeError):
            low_ctr(df, max_ctr=True)
        with self.assertRaises(TypeError):
            low_ctr(df, min_impr=False)
        # مقادیر خارج از محدوده
        with self.assertRaises(ValueError):
            low_ctr(df, max_ctr=-0.01)
        with self.assertRaises(ValueError):
            low_ctr(df, max_ctr=1.2)
        with self.assertRaises(ValueError):
            low_ctr(df, min_impr=-1)
        # مقادیر NaN و بی‌نهایت
        with self.assertRaises(ValueError):
            low_ctr(df, max_ctr=float("nan"))

        with self.assertRaises(ValueError):
            low_ctr(df, min_impr=float("inf"))

        with self.assertRaises(ValueError):
            low_ctr(df, max_ctr=float("-inf"))

        # مقدار None
        with self.assertRaises(TypeError):
            low_ctr(df, max_ctr=None)

        with self.assertRaises(ValueError):
            low_ctr(df, min_impr=float("nan"))

        with self.assertRaises(ValueError):
            low_ctr(df, min_impr=float("-inf"))

    def test_clean_edge_cases(self):
        raw = pd.DataFrame({
            "query": [
                "valid",
                "",
                "   ",
                "inf_clicks",
                "neg_inf_position",
                "zero_position",
            ],
            "clicks": [1, 1, 1, float("inf"), 1, 1],
            "impressions": [10, 10, 10, 10, 10, 10],
            "position": [2, 2, 2, 2, float("-inf"), 0],
            "ctr": [0.1] * 6,
        })

        cleaned = clean(raw)

        self.assertEqual(len(cleaned), 1)
        self.assertEqual(cleaned.iloc[0]["query"], "valid")

        quality = cleaned.attrs["quality"]

        self.assertEqual(quality["missing_dimension"], 2)
        self.assertEqual(quality["missing_metrics"], 2)
        self.assertEqual(quality["zero_position"], 1)
        self.assertEqual(quality["output_rows"], 1)
        self.assertEqual(quality["excluded_rows"], 5)


if __name__ == "__main__":
    unittest.main(verbosity=2)