
import unittest
import pandas as pd

from query_page_performance import query_page_performance


class TestQueryPagePerformance(unittest.TestCase):

    def setUp(self):
        self.df = pd.DataFrame({
            "query": [
                "سئو",
                "آموزش سئو",
                "سئو",
                "آموزش سئو",
            ],
            "page": [
                "/page-a/",
                "/page-b/",
                "/page-c/",
                "/page-d/",
            ],
            "clicks": [5, 3, 10, 8],
            "impressions": [100, 50, 200, 150],
            "ctr": [0.05, 0.06, 0.05, 0.0533],
            "position": [4.5, 7.2, 3.1, 5.8],
        })

    def test_all_rows_are_preserved(self):
        result = query_page_performance(self.df)

        self.assertEqual(len(result), len(self.df))

    def test_queries_are_sorted(self):
        result = query_page_performance(self.df)

        queries = result["query"].tolist()

        self.assertEqual(
            queries,
            sorted(queries)
        )

    def test_pages_are_sorted_by_clicks_within_query(self):
        result = query_page_performance(self.df)

        seo_rows = result[
            result["query"] == "سئو"
        ]

        self.assertEqual(
            seo_rows["clicks"].tolist(),
            [10, 5]
        )

    def test_empty_dataframe(self):
        empty_df = pd.DataFrame(columns=[
            "query",
            "page",
            "clicks",
            "impressions",
            "ctr",
            "position",
        ])

        result = query_page_performance(empty_df)

        self.assertTrue(result.empty)

    def test_missing_column_raises_error(self):
        incomplete_df = self.df.drop(columns=["page"])

        with self.assertRaises(ValueError):
            query_page_performance(incomplete_df)

    def test_original_dataframe_is_not_modified(self):
        original = self.df.copy(deep=True)

        query_page_performance(self.df)

        pd.testing.assert_frame_equal(
            self.df,
            original
        )


if __name__ == "__main__":
    unittest.main()
