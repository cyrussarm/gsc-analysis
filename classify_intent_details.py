import re
from load_csv import normalize_fa

_INTENT_PATTERNS = {
            "تراکنشی": {
                "اقدام/رزرو": r"رزرو|نوبت|خرید|ثبت.?نام|درخواست|مشاوره|تماس|سفارش",
                "قیمت/هزینه": r"قیمت|هزینه|تعرفه|چقدر|هزینه.?ی",
                "ارزیابی تجاری": r"بهترین.{0,20}(?:دکتر|پزشک|کلینیک|متخصص|مرکز)|مقایسه|نظرات|تجربه.?ی",
                "تماس/دسترسی": r"شماره.?تلفن|شماره تماس|وقت.?گرفتن",
            },
            "ناوبری": {
                "دسترسی به وب‌سایت": r"سایت رسمی|ورود به سایت|وب.?سایت",
                "مکان": r"آدرس|لوکیشن|مسیر|نزدیک من|کجاست",
                "نام برند/شخص": (
                    r"دکتر\s+(?!متخصص|پزشک|برای|چیست|کدام|خوب|عمومی|آنلاین)"
                    r"[\u0600-\u06FF]+|"
                    r"کلینیک\s+(?!روانپزشکی|روانشناسی|درمانی|تخصصی|ترک|مشاوره|قلب|دندان|پوست)"
                    r"[\u0600-\u06FF]+"
                    ),
            },
            "اطلاعاتی": {
                "پرسشی/تعریفی": r"چیست|یعنی چه|چگونه|چطور|آیا|(?<!\w)چرا(?!\w)|(?<!\w)روش(?:ها|های|هایی|ی)?(?!\w)|راهنما",
                "علائم/علت": r"علائم|نشانه|علت|دلیل|عوارض",
                "درمان/آموزش": r"درمان|(?<!\w)دارو(?:ها|های|هایی|ی|یی)?(?!\w)|جراحی|پیشگیری|رفع|برطرف|تمرین",
            },
                 }

def classify_intent_details(input_query):

    if not isinstance(input_query, str):
        input_query = ""

    q = normalize_fa(input_query)
    q = "" if q is None else q

    matches = []
    for intent, subtypes  in _INTENT_PATTERNS.items():
        for subtype, pattern in subtypes.items():
            if re.search(pattern, q):
                matches.append((intent,subtype))
    if not matches:
        return {"intent": "نامشخص", "intent_subtype": "نامشخص", "intent_signals": "",
            "intent_rule_strength": "بدون نشانه", "intent_manual_review": True}

    has_purchase_signal = any(
    intent == "تراکنشی" and subtype == "اقدام/رزرو"
    and re.search(r"خرید", q)
    for intent, subtype in matches
        )

    if has_purchase_signal:
        matches = [
            (intent, subtype)
            for intent, subtype in matches
            if not (
                intent == "اطلاعاتی"
                and subtype == "درمان/آموزش"
                and re.search(r"دارو", q)
            )
        ]

    classes = sorted({item[0] for item in matches})
    signals = "; ".join(f"{a}: {b}" for a, b in matches)

    if len(classes)>1:

        return {"intent": "ترکیبی/مبهم", "intent_subtype": "چند سیگنال", "intent_signals": signals,
                "intent_rule_strength": "متعارض", "intent_manual_review": True}

    intent = classes[0]
    subtypes = [sub for cls, sub in matches if cls == intent]
    ambiguous = len(subtypes) > 1
    return {"intent": intent, "intent_subtype": "؛ ".join(subtypes), "intent_signals": signals,
            "intent_rule_strength": "چند نشانه" if ambiguous else "قاعده روشن",
            "intent_manual_review": ambiguous}

def classify_intent(query):
    return classify_intent_details(query)["intent"]