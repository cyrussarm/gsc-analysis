import json
import tempfile
import unittest

from pathlib import Path

from load_serp_json import load_serp_json

class TestLoadSerpJson(unittest.TestCase):

    def setUp(self):
        self.sample_data = {
            "query_string": "دیابت",
            "total_results": 2,
            "extracted_at": "2026-12-18T12:32:57.723Z",
            "pages_scraped": [1],
            "results": [
                {
                    "title": "نتیجه اول",
                    "url": "https://example.com/page-1",
                    "snippet": "توضیحات نتیجه اول",
                    "siteName": "example.com",
                    "breadcrumb": "صفحه اول",
                    "date_published": "",
                    "query": "دیابت",
                    "page": 1,
                    "position": 1
                },
                {
                    "title": "نتیجه دوم",
                    "url": "https://example.com/page-2",
                    "snippet": "توضیحات نتیجه دوم",
                    "siteName": "example.com",
                    "breadcrumb": "صفحه دوم",
                    "date_published": "",
                    "query": "دیابت",
                    "page": 1,
                    "position": 2
                }
            ]
        }

    def create_json_file(self, data):
        temp_file = tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            suffix=".json",
            delete=False
        )

        json.dump(data, temp_file, ensure_ascii=False)
        temp_file.close()

        return Path(temp_file.name)

    def test_load_valid_json(self):
        file_path = self.create_json_file(self.sample_data)

        try:
            df = load_serp_json(file_path)

            self.assertEqual(len(df), 2)
            self.assertEqual(df.loc[0, "query"], "دیابت")
            self.assertEqual(df.loc[0, "rank"], 1)
            self.assertEqual(
                df.loc[0, "url"],
                "https://example.com/page-1"
            )
            self.assertEqual(df.loc[0, "title"], "نتیجه اول")
            self.assertEqual(df.loc[0, "snippet"], "توضیحات نتیجه اول")
            self.assertEqual(
                df.loc[0, "extracted_at"],
                "2026-12-18T12:32:57.723Z"
            )

        finally:
            file_path.unlink()

    def test_file_not_found(self):
        file_path = Path("SERP_data/nonexistent_file.json")

        with self.assertRaises(FileNotFoundError):
            load_serp_json(file_path)

    def test_invalid_json(self):
        temp_file = tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            suffix=".json",
            delete=False
        )

        temp_file.write("{ invalid json }")
        temp_file.close()

        file_path = Path(temp_file.name)

        try:
            with self.assertRaises(json.JSONDecodeError):
                load_serp_json(file_path)

        finally:
            file_path.unlink()

    def test_invalid_root_structure(self):
        file_path = self.create_json_file(["not", "an", "object"])

        try:
            with self.assertRaisesRegex(
                ValueError,
                "ساختار اصلی فایل JSON باید یک object باشد."
            ):
                load_serp_json(file_path)

        finally:
            file_path.unlink()

    def test_missing_query_string(self):
        data = self.sample_data.copy()
        del data["query_string"]

        file_path = self.create_json_file(data)

        try:
            with self.assertRaisesRegex(
                ValueError,
                "عبارت جستجو \(query_string\) در فایل وجود ندارد."
            ):
                load_serp_json(file_path)

        finally:
            file_path.unlink()

    def test_results_not_list(self):
        data = self.sample_data.copy()
        data["results"] = "invalid results"

        file_path = self.create_json_file(data)

        try:
            with self.assertRaisesRegex(
                ValueError,
                "فیلد results باید یک لیست باشد."
            ):
                load_serp_json(file_path)

        finally:
            file_path.unlink()

    def test_result_item_not_dict(self):
        data = self.sample_data.copy()
        data["results"][0] = "invalid result"

        file_path = self.create_json_file(data)

        try:
            with self.assertRaisesRegex(
                ValueError,
                "هر نتیجه SERP باید یک object باشد."
            ):
                load_serp_json(file_path)

        finally:
            file_path.unlink()

    def test_invalid_position(self):
        data = self.sample_data.copy()
        data["results"][0]["position"] = -1

        file_path = self.create_json_file(data)

        try:
            with self.assertRaisesRegex(
                ValueError,
                "رتبه هر نتیجه باید یک عدد صحیح مثبت باشد."
            ):
                load_serp_json(file_path)

        finally:
            file_path.unlink()

    def test_invalid_url(self):
        data = self.sample_data.copy()
        data["results"][0]["url"] = "not-a-url"

        file_path = self.create_json_file(data)

        try:
            with self.assertRaisesRegex(
                ValueError,
                "آدرس هر نتیجه باید یک URL معتبر HTTP یا HTTPS باشد."
            ):
                load_serp_json(file_path)

        finally:
            file_path.unlink()

    def test_url_not_string(self):
        data = self.sample_data.copy()
        data["results"][0]["url"] = 123

        file_path = self.create_json_file(data)

        try:
            with self.assertRaisesRegex(
                ValueError,
                "آدرس هر نتیجه باید یک URL معتبر HTTP یا HTTPS باشد."
            ):
                load_serp_json(file_path)

        finally:
            file_path.unlink()