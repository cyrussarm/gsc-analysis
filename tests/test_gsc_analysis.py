import unittest
from load_csv import normalize_fa
import pandas as pd
import numpy as np
from clean import clean
from low_ctr import low_ctr
from near_page_one import near_page_one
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
        self.assertEqual(len(cleaned), 2)

        # query نرمال شده
        self.assertIn("ی کلمه", cleaned["query"].values)

        # quality
        q = cleaned.attrs["quality"]
        self.assertEqual(q["input_rows"], 6)
        self.assertEqual(q["output_rows"], 2)
        self.assertEqual(q["excluded_rows"], 4)

        # # ctr دوباره محاسبه شده
        # self.assertAlmostEqual(cleaned.loc[cleaned["query"] == "over", "ctr"].iloc[0], 5/3)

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
        # عبارت‌های مرزی
        self.assertEqual(
            classify_intent_details("روش درمان اضطراب چیست")["intent"],
            "اطلاعاتی"
        )

        self.assertEqual(
            classify_intent_details("بهترین روش درمان اضطراب")["intent"],
            "اطلاعاتی"
        )

        self.assertEqual(
            classify_intent_details("مشاوره درباره علائم اضطراب")["intent"],
            "ترکیبی/مبهم"
        )

    def test_classify_intent_details(self):
        # چند سیگنال در یک Intent
        result = classify_intent_details("قیمت و رزرو کلینیک")

        self.assertEqual(result["intent"], "تراکنشی")
        self.assertEqual(result["intent_subtype"], "اقدام/رزرو؛ قیمت/هزینه")
        self.assertEqual(result["intent_rule_strength"], "چند نشانه")
        self.assertTrue(result["intent_manual_review"])

        # سیگنال‌های متعارض از دو Intent
        result = classify_intent_details("آدرس و قیمت کلینیک")

        self.assertEqual(result["intent"], "ترکیبی/مبهم")
        self.assertEqual(result["intent_subtype"], "چند سیگنال")
        self.assertEqual(result["intent_rule_strength"], "متعارض")
        self.assertTrue(result["intent_manual_review"])

        # فقط یک سیگنال
        result = classify_intent_details("علائم اضطراب")

        self.assertEqual(result["intent"], "اطلاعاتی")
        self.assertEqual(result["intent_rule_strength"], "قاعده روشن")
        self.assertFalse(result["intent_manual_review"])

        # بدون سیگنال
        result = classify_intent_details("روانپزشک")

        self.assertEqual(result["intent"], "نامشخص")
        self.assertEqual(result["intent_rule_strength"], "بدون نشانه")
        self.assertTrue(result["intent_manual_review"])

    def test_classify_intent_invalid_input(self):
        invalid_inputs = [None, 123, 45.6, [], ["رزرو"], {}]

        for query in invalid_inputs:
            with self.subTest(query=query):
                result = classify_intent_details(query)

                self.assertEqual(result["intent"], "نامشخص")
                self.assertEqual(result["intent_subtype"], "نامشخص")
                self.assertEqual(result["intent_signals"], "")
                self.assertEqual(result["intent_rule_strength"], "بدون نشانه")
                self.assertTrue(result["intent_manual_review"])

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

    def setUp(self):
        self.df = pd.DataFrame({
            "query": [
                "query_1",
                "query_2",
                "query_3",
                "query_4",
                "query_5",
                "query_6",
            ],
            "clicks": [10, 8, 5, 3, 2, 1],
            "impressions": [200, 150, 120, 180, 90, 300],
            "position": [8.5, 9.8, 10.5, 15.2, 18.0, 22.0],
        })



    def test_pos_bucket(self):
        result = near_page_one(self.df)

        buckets = result.set_index("query")["pos_bucket"]

        self.assertEqual(buckets["query_1"], "انتهای صفحه اول")
        self.assertEqual(buckets["query_2"], "انتهای صفحه اول")
        self.assertEqual(buckets["query_3"], "صفحه دوم")
        self.assertEqual(buckets["query_4"], "صفحه دوم")

        self.assertNotIn("query_6", buckets.index)

    def test_empty_result(self):
        result = near_page_one(self.df, min_impr=1000)

        self.assertTrue(result.empty)
        self.assertIsInstance(result, pd.DataFrame)
        self.assertIn("pos_bucket", result.columns)

    def test_sort_by_impressions(self):
        result = near_page_one(self.df)
        self.assertTrue(result["impressions"].is_monotonic_decreasing)

    def test_min_impression(self):
        min_impression = 100
        result = near_page_one(self.df, min_impr=min_impression)
        self.assertFalse(result.empty)
        self.assertTrue((result["impressions"]>=min_impression).all())

    def test_custom_range(self):
        result = near_page_one(self.df, lo=9, hi=15)
        self.assertEqual(len(result),2)
        self.assertTrue((result["position"]>=9.0).all())
        self.assertTrue((result["position"]<=15.0).all())
        self.assertEqual(result.loc[result["query"] == "query_2", "pos_bucket"].iloc[0], "انتهای صفحه اول")
        self.assertEqual(result.loc[result["query"] == "query_3", "pos_bucket"].iloc[0], "صفحه دوم")


    def test_invalid_numeric_inputs(self):
        invalid_cases = [
            {"min_impr": -1},
            {"min_impr": float("nan")},
            {"min_impr": float("inf")},
            {"lo": 0},
            {"lo": -1},
            {"lo": float("nan")},
            {"hi": float("nan")},
            {"hi": float("inf")},
            {"min_impr": True},
            {"lo": True},
            {"hi": True},
            {"min_impr": "100"},
            {"min_impr": None},
            {"lo": "8"},
            {"lo": None},
            {"hi": "20"},
            {"hi": None},]

        for kwargs in invalid_cases:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises((ValueError, TypeError)):
                    near_page_one(self.df, **kwargs)

    def test_pos_bucket_boundaries(self):
        df = pd.DataFrame({
            "query": ["q1", "q2", "q3", "q4"],
            "clicks": [5, 5, 5, 5],
            "impressions": [100, 100, 100, 100],
            "position": [8, 10, 10.1, 20],
        })

        result = near_page_one(df)
        buckets = result.set_index("query")["pos_bucket"]

        self.assertEqual(buckets["q1"], "انتهای صفحه اول")
        self.assertEqual(buckets["q2"], "انتهای صفحه اول")
        self.assertEqual(buckets["q3"], "صفحه دوم")
        self.assertEqual(buckets["q4"], "صفحه دوم")

    def test_multiple_grouping_columns(self):
        df = pd.DataFrame({
            "query": ["خرید لپ تاپ", "خرید لپ تاپ", "قیمت لپ تاپ"],
            "page": ["/laptop-a", "/laptop-b", "/laptop-a"],
            "clicks": [10, 5, 8],
            "impressions": [200, 150, 180],
            "position": [9, 12, 10],
        })

        result = near_page_one(df, by=["query", "page"])

        self.assertEqual(len(result), 3)
        self.assertIn("query", result.columns)
        self.assertIn("page", result.columns)
        self.assertIn("pos_bucket", result.columns)

        self.assertEqual(
        result.loc[result["page"] == "/laptop-a", "impressions"].tolist(),
        [200, 180] )

        self.assertEqual(
            result.loc[result["page"] == "/laptop-b", "impressions"].tolist(),
            [150] )

    def test_invalid_position_rows(self):
        df = pd.DataFrame({
            "query": ["q1", "q2", "q3"],
            "clicks": [10, 5, 3],
            "impressions": [200, 150, 120],
            "position": [9, float("nan"), 15],
        })

        result = near_page_one(df)

        self.assertEqual(len(result), 2)
        self.assertNotIn("q2", result["query"].values)

    def test_clean_validation(self):
        df = pd.DataFrame({
            "query": ["A", "B", "C", "D"],
            "clicks": [10, "inf", 5, 2],
            "impressions": [100, 200, 100, 50],
            "position": [5, 8, "-inf", 4],
            "ctr": [0.1, 0.2, 0.05, "inf"],
        })

        cleaned = clean(df)
        result = cleaned.attrs.get("quality", {})
        self.assertEqual(result["infinite_metrics"],3)

        # ردیف‌های B و C به دلیل معیارهای ناقص حذف شوند.
        result = cleaned["query"].to_list()
        result = [s.lower() for s in result]
        self.assertEqual(result, ["a", "d"])

        # بررسی حذف تمام مقادیر Infinity از خروجی
        self.assertFalse(
        np.isinf(
            cleaned[["clicks", "impressions", "position", "ctr"]]
        ).any().any() )

        df = pd.DataFrame({
            "query": ["A", "B", "C", "D"],
            "clicks": [101, "inf", 5, 2],
            "impressions": [100, 200, 100, 50],
            "position": [5, 8, "-inf", 4],
            "ctr": [0.1, 0.2, 0.05, "inf"],
        })

        cleaned = clean(df)
        result = cleaned.attrs.get("quality", {})
        self.assertEqual(result["clicks_over_impressions"],1)
        self.assertEqual(result["excluded_rows"], 3)
        self.assertEqual(result["output_rows"], 1)
        self.assertNotIn("A", cleaned["query"].values)

if __name__ == "__main__":
    unittest.main(verbosity=2)