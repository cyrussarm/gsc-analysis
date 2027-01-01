from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from report import (
    COLUMN_LABELS, STATUS_LABELS, SOURCE_LABELS, API_LIMITATIONS, period_warning,
)
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side


def _write_dataframe(workbook, sheet_name, dataframe):
    if dataframe is None:
        return

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError(f"{sheet_name} باید از نوع DataFrame باشد.")

    if dataframe.empty:
        return

    original_columns = list(dataframe.columns)

    # تبدیل مقادیر منطقی به بله و خیر
    dataframe = dataframe.copy()

    for column in dataframe.columns:
        if pd.api.types.is_bool_dtype(dataframe[column]):
            dataframe[column] = dataframe[column].map({
                True: "بله",
                False: "خیر"
            })

    # تبدیل نام ستون‌ها به فارسی
    dataframe = dataframe.rename(columns=COLUMN_LABELS)

    worksheet = workbook.create_sheet(title=sheet_name)

    # درج عنوان ستون‌ها
    worksheet.append(list(dataframe.columns))

    # درج داده‌ها
    for row in dataframe.itertuples(index=False, name=None):
        worksheet.append([
            ILLEGAL_CHARACTERS_RE.sub("", value) if isinstance(value, str) else value
            for value in row
        ])

    # متن ورودی هرگز به‌عنوان فرمول یا خطای Excel تفسیر نشود
    for cells in worksheet.iter_rows():
        for cell in cells:
            if isinstance(cell.value, str):
                cell.data_type = "s"


    # رنگ‌ها
    header_fill = PatternFill(
        fill_type="solid",
        fgColor="1F4E78"
    )

    alternate_fill = PatternFill(
        fill_type="solid",
        fgColor="EAF2F8"
    )

    header_font = Font(
        name="Tahoma",
        size=10,
        bold=True,
        color="FFFFFF"
    )

    data_font = Font(
        name="Tahoma",
        size=10,
        color="263238"
    )

    header_alignment = Alignment(
        horizontal="center",
        vertical="center",
        wrap_text=True
    )

    data_alignment = Alignment(
        horizontal="center",
        vertical="center"
    )

    thin_border = Border(
        bottom=Side(style="thin", color="D9E2F3")
    )

    # قالب‌بندی سربرگ
    for cell in worksheet[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = header_alignment

    # قالب‌بندی ردیف‌های داده
    for row_num in range(2, worksheet.max_row + 1):
        for cell in worksheet[row_num]:
            cell.font = data_font
            cell.alignment = data_alignment
            cell.border = thin_border

            if row_num % 2 == 0:
                cell.fill = alternate_fill

    # ارتفاع سربرگ
    worksheet.row_dimensions[1].height = 30

    # ارتفاع ردیف‌های داده
    for row_num in range(2, worksheet.max_row + 1):
        worksheet.row_dimensions[row_num].height = 22


    # قالب‌بندی اعداد بر اساس نام اصلی ستون
    percentage_columns = {
        "ctr", "expected_ctr", "ctr_cur", "ctr_prev", "ctr_change",
    }

    two_decimal_columns = {
        "position", "position_cur", "position_prev", "position_change",
    }

    # درصد تغییر از قبل در ۱۰۰ ضرب شده است
    one_decimal_columns = {
        "potential_click_gap", "clicks_change_pct", "impressions_change_pct",
    }

    integer_columns = {
        "clicks", "impressions", "cohort_size",
        "clicks_cur", "clicks_prev", "clicks_change",
        "impressions_cur", "impressions_prev", "impressions_change",
        "input_rows", "output_rows", "excluded_rows",
    }

    for col_num, column_name in enumerate(original_columns, start=1):

        if column_name in percentage_columns:
            number_format = "0.00%"

        elif column_name in two_decimal_columns:
            number_format = "0.00"

        elif column_name in one_decimal_columns:
            number_format = "0.0"

        elif column_name in integer_columns:
            number_format = "#,##0"

        else:
            continue

        for row_num in range(2, worksheet.max_row + 1):
            cell = worksheet.cell(row=row_num, column=col_num)

            if isinstance(cell.value, (int, float)):
                cell.number_format = number_format

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions
    worksheet.sheet_view.rightToLeft = False

    # تنظیم خودکار عرض ستون‌ها
    for column_cells in worksheet.columns:
        max_length = max(
            len(str(cell.value)) if cell.value is not None else 0
            for cell in column_cells
        )

        column_letter = column_cells[0].column_letter
        worksheet.column_dimensions[column_letter].width = min(
            max_length + 2, 45
        )



def _build_quality_summary(quality):
    if quality is None or quality.empty:
        return None

    dataset_names = {
        "current": "دوره فعلی",
        "previous": "دوره قبلی",
        "current_query_page": "داده‌های Query-Page دوره فعلی",
    }

    duplicate_columns = {
        "duplicate_dimension_rows": "ابعاد تکراری",
        "duplicate_raw_dimension_rows": "تکرار در داده خام",
        "normalization_collision_rows": "تعارض در یکسان‌سازی",
    }

    problem_columns = {
        "missing_dimension": "بُعد ضروری ناقص",
        "missing_metrics": "معیار ناقص",
        "negative_metrics": "مقدار منفی",
        "clicks_over_impressions": "کلیک بیشتر از نمایش",
        "zero_impressions": "بدون نمایش",
        "zero_position": "رتبه صفر",
        "negative_ctr": "CTR منفی",
        "ctr_above_100_percent": "CTR بیش از ۱۰۰٪",
        "infinite_metrics": "مقدار نامتناهی",
    }

    rows = []

    for _, record in quality.iterrows():

        duplicates = []
        for column, label in duplicate_columns.items():
            value = record.get(column, 0)
            if pd.notna(value) and value > 0:
                duplicates.append(f"{label}: {value:g}")

        problems = []
        for column, label in problem_columns.items():
            value = record.get(column, 0)
            if pd.notna(value) and value > 0:
                problems.append(f"{label}: {value:g}")

        rows.append({
            "مجموعه داده": dataset_names.get(
                record["period"], record["period"]
            ),
            "ردیف‌های ورودی": record.get("input_rows", 0),
            "ردیف‌های باقی‌مانده": record.get("output_rows", 0),
            "ردیف‌های حذف‌شده": record.get("excluded_rows", 0),
            "موارد تکراری و تعارض": "؛ ".join(duplicates) or "ندارد",
            "مشکلات داده": "؛ ".join(problems) or "ندارد",
            "CTR باز‌محاسبه‌شده": record.get(
                "ctr_recomputed_rows", 0
            ),
        })

    return pd.DataFrame(rows)


def _build_context(metadata):
    """منبع، بازه‌ها، تنظیمات و محدودیت‌ها؛ همان اطلاعاتی که HTML دارد."""
    if not metadata:
        return None

    rows = []

    def add(label, value):
        if value is not None:
            rows.append((label, str(value)))

    source = metadata.get("data_source", "نامشخص")
    add("منبع داده", source)
    add("نوع جستجو (Search Type)", metadata.get("search_type") or (
        "برای داده آزمایشی اعمال نمی‌شود" if source == "Demo" else "نامشخص"
    ))

    periods = metadata.get("periods") or {}
    for key, name in (("current", "بازه جاری"), ("baseline", "بازه قبلی")):
        info = periods.get(key)
        if not info:
            continue
        if not info.get("has_data", True):
            add(name, "برای این دوره داده‌ای ارائه نشده است.")
            continue
        declared = info.get("declared") or {}
        start, end = declared.get("start_date"), declared.get("end_date")
        kind = info.get("date_source")
        add(name, f"{start} تا {end}" if start and end else "اعلام نشده است")
        add(f"{name}: وضعیت ورود تاریخ", STATUS_LABELS.get(info.get("input_status"), "نامشخص"))
        add(f"{name}: منبع تاریخ", SOURCE_LABELS.get(kind, "نامشخص"))
        add(f"{name}: خطای تاریخ", info.get("error"))
        if info.get("observed") is None:
            add(f"{name}: هشدار", period_warning(kind))

    if not periods:
        add("بازه جاری", metadata.get("current_period"))
        add("بازه قبلی", metadata.get("previous_period"))

    add("ردیف‌های بازه جاری پس از پاک‌سازی", metadata.get("current_rows"))
    add("ردیف‌های بازه قبلی پس از پاک‌سازی", metadata.get("previous_rows"))
    add("حداقل نمایش برای فرصت CTR", metadata.get("min_impr"))

    max_ctr = metadata.get("max_ctr")
    if metadata.get("ctr_method") == "position":
        add("معیار CTR پایین", (
            f"کمتر از {metadata['ctr_ratio'] * 100:g}٪ میانه CTR عبارت‌های هم‌رتبه "
            f"(حداقل {metadata['min_cohort']} عبارت دیگر) و فاصله حداقل {metadata['min_gap']:g} کلیک"
        ))
        if max_ctr is not None:
            add("سقف ثابت در نبود هم‌رتبه کافی", f"{max_ctr * 100:g}٪")
        add("عبارت‌های کم‌اطمینان", metadata.get("ctr_fallback", 0))
    elif max_ctr is not None:
        add("آستانه CTR", f"{max_ctr * 100:g}٪")

    near = metadata.get("near_page_one_settings")
    if near:
        add("نزدیک صفحه اول", f"رتبه {near['lo']} تا {near['hi']}، حداقل {near['min_impr']} نمایش")

    c = metadata.get("compare_settings")
    if c:
        add("آستانه تغییر کلیک", f"حداقل {c['min_clicks_delta']} کلیک و {c['min_clicks_pct']}٪")
        add("آستانه تغییر نمایش", f"حداقل {c['min_impr_delta']} نمایش و {c['min_impr_pct']}٪")
        add("آستانه تغییر CTR", f"{c['min_ctr_delta'] * 100:g} واحد درصد")
        add("آستانه تغییر رتبه", f"{c['min_pos_delta']} جایگاه")
        add("کفایت داده کلیک", f"مجموع دو دوره حداقل {c['min_clicks_total']}")
        add("کفایت داده نمایش", f"مجموع دو دوره حداقل {c['min_impr_total']}")
        add("کفایت داده CTR", f"حداقل {c['min_impr_for_ctr']} نمایش در هر دوره")
        add("کفایت داده رتبه", f"حداقل {c['min_impr_for_pos']} نمایش در هر دوره")
        add("تفسیر تغییر رتبه", "مقدار منفی یعنی بهبود و مقدار مثبت یعنی بدتر شدن رتبه")

    if source == "Google Search Console API":
        for item in API_LIMITATIONS:
            add("محدودیت API", item)

    return pd.DataFrame(rows, columns=["مورد", "توضیح"])


def generate_excel_report(
    output_dir,
    metadata=None,
    summary=None,
    quality=None,
    results=None,
    intent=None,
    query_page=None,
    pages=None,
    devices=None,
):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    file_path = output_dir / "gsc_analysis_report.xlsx"

    workbook = Workbook()
    default_sheet = workbook.active
    workbook.remove(default_sheet)

    _write_dataframe(
        workbook,
        "خلاصه عملکرد",
        summary
    )

    quality_summary = _build_quality_summary(quality)

    _write_dataframe(
        workbook,
        "کیفیت داده",
        quality_summary
    )

    _write_dataframe(
        workbook,
        "جزئیات فنی کیفیت داده",
        quality
    )

    if results:
        _write_dataframe(
            workbook,
            "فرصت‌های CTR",
            results.get("low_ctr_opportunities")
        )

    if results:
        _write_dataframe(
            workbook,
            "Near Page One",
            results.get("near_page_one")
        )

    if results:
        growth = results.get("growth")
        declines = results.get("declines")

        growth = growth.copy() if isinstance(growth, pd.DataFrame) else None
        declines = declines.copy() if isinstance(declines, pd.DataFrame) else None

        if growth is not None and not growth.empty:
            growth.insert(0, "نوع تغییر", "رشد")

        if declines is not None and not declines.empty:
            declines.insert(0, "نوع تغییر", "افت")

        growth_declines = [
            df for df in (growth, declines)
            if df is not None and not df.empty
        ]

        if growth_declines:
            _write_dataframe(
                workbook,
                "رشد و افت",
                pd.concat(growth_declines, ignore_index=True)
            )

    _write_dataframe(
        workbook,
        "Query-Page",
        query_page
    )

    _write_dataframe(
        workbook,
        "نیت جستجو",
        intent
    )

    _write_dataframe(
        workbook,
        "عملکرد صفحات",
        pages
    )

    _write_dataframe(
        workbook,
        "عملکرد دستگاه‌ها",
        devices
    )

    context_name = "مبانی و محدودیت‌ها"
    _write_dataframe(workbook, context_name, _build_context(metadata))

    if context_name in workbook.sheetnames:
        sheet = workbook[context_name]
        sheet.column_dimensions["B"].width = 90
        for row in sheet.iter_rows(min_row=2):
            sheet.row_dimensions[row[0].row].height = None
            for cell in row:
                cell.alignment = Alignment(
                    horizontal="right", vertical="top", wrap_text=True, readingOrder=2
                )

    if not workbook.sheetnames:
        workbook.create_sheet("بدون داده")

    workbook.save(file_path)

    return file_path