import os
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google.auth.exceptions import RefreshError
from googleapiclient.discovery import build
import pandas as pd

# تعیین سطح دسترسی
#  چه مجوزهایی درخواست می‌کنیم؟
SCOPES = ["https://www.googleapis.com/auth/webmasters.readonly"]
# مسیر اطلاعات OAuth
CREDENTIALS_FILE = "credentials.json"
# مسیر ذخیره مجوز دریافتی
#  گوگل چه مجوزهایی را برای این برنامه تأیید کرده است؟
TOKEN_FILE = "token.json"

# برای اجرای مستقیم این فایل؛ مثال: sc-domain:example.com
SITE_URL = os.environ.get("GSC_SITE_URL")

""" شروع
  |
  v
آیا token.json وجود دارد؟
  |
  +-- بله --> خواندن اطلاعات مجوز
  |              |
  |              v
  |         آیا مجوز معتبر است؟
  |              |
  |              +-- بله --> بازگرداندن مجوز
  |              |
  |              +-- خیر --> آیا قابل تمدید است؟
  |                             |
  |                             +-- بله --> تمدید مجوز
  |                             |
  |                             +-- خیر --> ورود مجدد
  |
  +-- خیر --> ورود اولیه
                 |
                 v
             ذخیره token.json
                 |
                 v
             بازگرداندن مجوز """

def authenticate(credentials_file="credentials.json", token_file="token.json"):
    creds = None

    if os.path.exists(token_file):
        creds = Credentials.from_authorized_user_file(
            token_file, SCOPES
        )

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError:
            creds = None

    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file(
            credentials_file, SCOPES
        )
        creds = flow.run_local_server(port=0)

    with open(token_file, "w", encoding="utf-8") as token:
        token.write(creds.to_json())

    return creds


def get_service(credentials_file="credentials.json", token_file="token.json"):
    creds = authenticate(credentials_file, token_file)
    return build("searchconsole", "v1", credentials=creds)



def get_search_analytics(
    service, start_date, end_date, dimensions, site_url
):
    row_limit = 25000
    start_row = 0
    request_count = 0

    records = []

    while True:
        request_count += 1
        request = {
            "startDate": start_date,
            "endDate": end_date,
            "dimensions": dimensions,
            "rowLimit": row_limit,
            "startRow": start_row
        }

        response = service.searchanalytics().query(
            siteUrl=site_url,
            body=request
        ).execute()

        rows = response.get("rows", [])
        if not rows:
            break

        for row in rows:
            record = {}

            for i, dimension in enumerate(dimensions):
                record[dimension] = row["keys"][i]

            record["clicks"] = row["clicks"]
            record["impressions"] = row["impressions"]
            record["ctr"] = row["ctr"]
            record["position"] = row["position"]

            records.append(record)

        start_row += len(rows)
        if len(rows) < row_limit:
            break

    columns = dimensions + ["clicks", "impressions", "ctr", "position"]
    df = pd.DataFrame(records, columns=columns)

    print(f"تعداد درخواست‌های API: {request_count}")
    print(f"تعداد کل ردیف‌های دریافتی: {len(df)}")
    print(f"مجموع کلیک‌ها: {df['clicks'].sum()}")
    print(f"مجموع نمایش‌ها: {df['impressions'].sum()}")

    return df


if __name__ == "__main__":
    if not SITE_URL:
        raise SystemExit("متغیر محیطی GSC_SITE_URL را تنظیم کنید.")

    service = get_service()

    df = get_search_analytics(
        service,
        start_date="2026-12-01",
        end_date="2026-12-10",
        dimensions=["query", "page"],
        site_url=SITE_URL
    )

    query_pages = df.groupby("query")["page"].unique()
    multiple_pages = query_pages[query_pages.apply(len) > 1]
    print(multiple_pages)
    print("=================================")

    print(df.head(10))
    print(df.shape)
    print(df.columns.tolist())

    print("=================================")

    selected_queries = df[df["query"].isin(multiple_pages.index)]

    result = selected_queries[
        ["query", "page", "clicks", "impressions", "ctr", "position"]
        ].sort_values(by=["query", "clicks"], ascending=[True, False])

    print(result.to_string(index=False))