"""System-namespace notification templates (T-135, ARCH §9.21).

Scoped to the one template key this ticket's acceptance criteria requires —
a Platform-Admin-only plagiarism flag alert. The body deliberately carries no
identifying detail (no teacher name, no lecture title) — the flag row itself
(``lecture_plagiarism_flags``) holds the identifiers for admin triage; the
notification is just the "something needs review" nudge (Flow 5 §3.7 privacy
rule: matched-teacher identity is never exposed, including here).

All keys carry en/ur/sd/ps (matches the ``lectures`` namespace convention —
Platform Admins use the same locale-scoped app as everyone else).
"""

from __future__ import annotations

from typing import Final

SUPPORTED_LOCALES: Final = frozenset({"en", "ur", "sd", "ps"})
DEFAULT_LOCALE: Final = "en"

SYSTEM_TEMPLATES: dict[str, dict[str, dict[str, dict[str, str]]]] = {
    "system.plagiarism_flagged": {
        "default": {
            "en": {
                "title": "Originality flag raised",
                "body": (
                    "A lecture version scored below the originality threshold "
                    "({similarity_pct}% similarity to existing content) and needs review."
                ),
            },
            "ur": {
                "title": "اصلیت کا انتباہ",
                "body": (
                    "ایک لیکچر ورژن اصلیت کی حد سے کم رہا "
                    "({similarity_pct}% موجودہ مواد سے مماثلت) اور جائزے کا محتاج ہے۔"
                ),
            },
            "sd": {
                "title": "اصليت جو الرٽ",
                "body": (
                    "هڪ ليڪچر ورجن اصليت جي حد کان گهٽ رهيو "
                    "({similarity_pct}% موجود مواد سان مماثلت) ۽ جائزي جو محتاج آهي۔"
                ),
            },
            "ps": {
                "title": "د اصالت خبرتیا",
                "body": (
                    "یو د لیکچر نسخه د اصالت له حد نه ټیټ ښکاره شو "
                    "({similarity_pct}% د شتون مینځپانګې سره ورته والی) او بیاکتنې ته اړتیا لري۔"
                ),
            },
        }
    },
    "system.event_pipeline_lag": {
        "default": {
            "en": {
                "title": "Event pipeline lag",
                "body": (
                    "Durable consumer '{durable_name}' is lagging "
                    "{lag_seconds}s behind the stream (threshold exceeded)."
                ),
            },
            "ur": {
                "title": "ایونٹ پائپ لائن تاخیر",
                "body": (
                    "کنزیومر '{durable_name}' اسٹریم سے {lag_seconds} سیکنڈ پیچھے ہے "
                    "(حد سے تجاوز)."
                ),
            },
            "sd": {
                "title": "ايونٽ پائپ لائن دير",
                "body": (
                    "ڪنزومر '{durable_name}' اسٽريم کان {lag_seconds} سيڪنڊ پٺتي آهي "
                    "(حد کان وڌي ويو)."
                ),
            },
            "ps": {
                "title": "د پیښو پایپلاین ځنډ",
                "body": (
                    "د '{durable_name}' مصرف کوونکی د جریان څخه {lag_seconds} ثانیې وروسته دی "
                    "(حد تېره شوې)."
                ),
            },
        }
    },
    # T-253 terminal failure after 5 Celery retries (account.* polish in T-257).
    "system.promotion_execution_failed": {
        "default": {
            "en": {
                "title": "Promotion execution failed",
                "body": (
                    "Promotion request {request_id} for school {school_id} failed after "
                    "retries: {reason}"
                ),
            },
            "ur": {
                "title": "پروموشن عمل ناکام",
                "body": (
                    "اسکول {school_id} کی پروموشن درخواست {request_id} دوبارہ کوششوں کے "
                    "بعد ناکام: {reason}"
                ),
            },
            "sd": {
                "title": "پروموشن عمل ناڪام",
                "body": (
                    "اسڪول {school_id} جي پروموشن درخواست {request_id} ٻيهر ڪوششن کان "
                    "پوءِ ناڪام: {reason}"
                ),
            },
            "ps": {
                "title": "د ترفیع اجرا ناکام شو",
                "body": (
                    "د ښوونځي {school_id} د ترفیع غوښتنه {request_id} له بیا هڅو وروسته "
                    "ناکامه شوه: {reason}"
                ),
            },
        }
    },
    # M-16 next-day review (Flow 7 §7) — Platform-Admin pipeline health alerts.
    "system.review_sla_breach": {
        "default": {
            "en": {
                "title": "Daily review SLA missed",
                "body": "{count} school(s) had no review card ready by 05:00 for {date}.",
            },
            "ur": {
                "title": "روزانہ جائزے کی ڈیڈ لائن چھوٹ گئی",
                "body": "{date} کے لیے {count} اسکول(وں) کا جائزہ کارڈ 05:00 تک تیار نہیں ہوا۔",
            },
            "sd": {
                "title": "روزاني جائزي جي ڊيڊ لائن رهجي وئي",
                "body": "{date} لاءِ {count} اسڪول(ن) جو جائزو ڪارڊ 05:00 تائين تيار نه ٿيو۔",
            },
            "ps": {
                "title": "د ورځنۍ بیاکتنې وخت تېر شو",
                "body": "د {date} لپاره د {count} ښوونځي(و) بیاکتنې کارت تر 05:00 پورې چمتو نه شو۔",
            },
        }
    },
    # T-262 launch Flow 13 §7 — in-app only; no email/SMS.
    "system.subscription_tier_created": {
        "default": {
            "en": {
                "title": "Subscription tier created",
                "body": "Tier '{tier_name}' was created and is available as a published option.",
            },
            "ur": {
                "title": "سبسکرپشن ٹیئر بن گیا",
                "body": "ٹیئر '{tier_name}' بن گیا اور شائع شدہ آپشن کے طور پر دستیاب ہے۔",
            },
            "sd": {
                "title": "سبسڪرپشن ٽيئر ٺهي ويو",
                "body": "ٽيئر '{tier_name}' ٺهي ويو ۽ شايع ٿيل آپشن طور دستياب آهي۔",
            },
            "ps": {
                "title": "د ګډون کچه جوړه شوه",
                "body": "کچه '{tier_name}' جوړه شوه او د خپاره شوي انتخاب په توګه شته.",
            },
        }
    },
    "system.subscription_tier_deprecated": {
        "default": {
            "en": {
                "title": "Subscription tier deprecated",
                "body": "Tier '{tier_name}' was deprecated and is no longer offered to new subscribers.",
            },
            "ur": {
                "title": "سبسکرپشن ٹیئر متروک",
                "body": "ٹیئر '{tier_name}' متروک کر دیا گیا اور نئے سبسکرائبرز کو پیش نہیں کیا جاتا۔",
            },
            "sd": {
                "title": "سبسڪرپشن ٽيئر متروڪ",
                "body": "ٽيئر '{tier_name}' متروڪ ڪيو ويو ۽ نون سبسڪرائبرن کي پيش نه ٿو ڪيو وڃي۔",
            },
            "ps": {
                "title": "د ګډون کچه منسوخه شوه",
                "body": "کچه '{tier_name}' منسوخه شوه او نویو ګډون کوونکو ته نه وړاندې کېږي.",
            },
        }
    },
    "system.review_classification_failures": {
        "default": {
            "en": {
                "title": "Review clusters failed classification",
                "body": "{count} question cluster(s) failed classification for {date} (see the DLQ).",
            },
            "ur": {
                "title": "جائزے کے کلسٹرز کی درجہ بندی ناکام",
                "body": "{date} کے لیے {count} سوالاتی کلسٹر(ز) کی درجہ بندی ناکام ہوئی (DLQ دیکھیں)۔",
            },
            "sd": {
                "title": "جائزي جي ڪلسٽرن جي درجه بندي ناڪام",
                "body": "{date} لاءِ {count} سوالي ڪلسٽر(ن) جي درجه بندي ناڪام ٿي (DLQ ڏسو)۔",
            },
            "ps": {
                "title": "د بیاکتنې د کلسټرونو طبقه بندي ناکامه شوه",
                "body": "د {date} لپاره د {count} پوښتنو کلسټر(ونو) طبقه بندي ناکامه شوه (DLQ وګورئ)۔",
            },
        }
    },
}

TEMPLATE_CHANNELS: dict[str, frozenset[str]] = {
    key: frozenset({"in_app"}) for key in SYSTEM_TEMPLATES
}


def render_system_template(
    template_key: str,
    *,
    locale: str = DEFAULT_LOCALE,
    variant: str = "default",
    params: dict[str, str] | None = None,
) -> dict[str, str]:
    """Return rendered title/body for a system template key and locale."""
    if template_key not in SYSTEM_TEMPLATES:
        raise KeyError(f"Unknown system template: {template_key}")

    variants = SYSTEM_TEMPLATES[template_key]
    if variant not in variants:
        raise KeyError(f"Unknown variant '{variant}' for template '{template_key}'")

    loc = locale if locale in SUPPORTED_LOCALES else DEFAULT_LOCALE
    fields = variants[variant].get(loc) or variants[variant][DEFAULT_LOCALE]
    safe_params = params or {}
    return {key: value.format(**safe_params) for key, value in fields.items()}
