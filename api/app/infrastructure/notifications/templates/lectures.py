"""Lecture-generation + edit/scoring notification templates (T-126, T-140;
flow-5 §7, §3.6/§3.10/§3.11).

Originally scoped to generation complete/failed/timeout (T-126); T-140 adds
three more keys for the M-10 edit/scoring loop: ``scoring_complete``
(#32), ``coaching_suggestion`` (Teaching Innovation Record, #36 — no score/
number in the body, per Flow 5 §3.10's locked coaching-framing rule),
``benchmark_updated`` (#37, school tenant only — positively framed, per
§3.11's locked "Top X%, never bottom Y%" rule). All three reuse the
``lectures`` namespace — Flow 5 has these firmly in the lecture edit
lifecycle and adding a new namespace requires a Platform Admin product
decision (ARCH §9.21), not something a ticket does unilaterally. The spec's
full ``lectures`` namespace table also lists ``generation_started``,
``published``, ``linked``, etc.; those belong to other tickets (or are out
of scope here) and are not built here.

All keys carry en/ur/sd/ps (Acceptance #4 — no ``__TODO__``). Bodies use
``{param}`` placeholders filled by ``render_lecture_template``. Every template
is in-app only for now — push/email are declared in the spec table but no
FCM/email transport exists yet (Phase 2 stub, same scope decision as
``notifications/templates/framework.py``).
"""

from __future__ import annotations

from typing import Final

SUPPORTED_LOCALES: Final = frozenset({"en", "ur", "sd", "ps"})
DEFAULT_LOCALE: Final = "en"

LECTURE_TEMPLATES: dict[str, dict[str, dict[str, dict[str, str]]]] = {
    "lectures.generation_complete": {
        "default": {
            "en": {
                "title": "Lecture ready",
                "body": 'Your lecture on "{topic}" has finished generating and is ready to review.',
            },
            "ur": {
                "title": "لیکچر تیار ہے",
                "body": '"{topic}" پر آپ کا لیکچر تیار ہو گیا ہے اور جائزے کے لیے دستیاب ہے۔',
            },
            "sd": {
                "title": "ليڪچر تيار آهي",
                "body": '"{topic}" تي توهان جو ليڪچر تيار ٿي ويو آهي ۽ جائزي لاءِ موجود آهي۔',
            },
            "ps": {
                "title": "لیکچر چمتو دی",
                "body": 'ستاسو د "{topic}" په اړه لیکچر جوړ شو او د بیاکتنې لپاره چمتو دی۔',
            },
        }
    },
    "lectures.generation_failed": {
        "default": {
            "en": {
                "title": "Lecture generation failed",
                "body": 'Something went wrong while generating your lecture on "{topic}". Please try again.',
            },
            "ur": {
                "title": "لیکچر تیار کرنے میں ناکامی",
                "body": '"{topic}" پر لیکچر تیار کرتے وقت مسئلہ پیش آیا۔ براہ کرم دوبارہ کوشش کریں۔',
            },
            "sd": {
                "title": "ليڪچر تيار ڪرڻ ۾ ناڪامي",
                "body": '"{topic}" تي ليڪچر تيار ڪندي مسئلو پيش آيو۔ مهرباني ڪري ٻيهر ڪوشش ڪريو۔',
            },
            "ps": {
                "title": "د لیکچر جوړول ناکام شول",
                "body": 'ستاسو د "{topic}" لیکچر په جوړولو کې ستونزه رامنځته شوه۔ مهرباني وکړئ بیا هڅه وکړئ۔',
            },
        }
    },
    "lectures.generation_timeout": {
        "default": {
            "en": {
                "title": "Lecture generation timed out",
                "body": 'Generating your lecture on "{topic}" took too long and timed out. Please try again.',
            },
            "ur": {
                "title": "لیکچر تیار کرنے کا وقت ختم",
                "body": '"{topic}" پر لیکچر تیار کرنے میں وقت زیادہ لگا اور یہ ختم ہو گیا۔ براہ کرم دوبارہ کوشش کریں۔',
            },
            "sd": {
                "title": "ليڪچر تيار ڪرڻ جو وقت ختم",
                "body": '"{topic}" تي ليڪچر تيار ڪرڻ ۾ گهڻو وقت لڳو ۽ اهو ختم ٿي ويو۔ مهرباني ڪري ٻيهر ڪوشش ڪريو۔',
            },
            "ps": {
                "title": "د لیکچر جوړولو مهال ختم شو",
                "body": 'ستاسو د "{topic}" لیکچر جوړول ډیر وخت ونیو او ختم شو۔ مهرباني وکړئ بیا هڅه وکړئ۔',
            },
        }
    },
    "lectures.scoring_complete": {
        "default": {
            "en": {
                "title": "Lecture scored",
                "body": 'Your saved version of "{topic}" scored {total}/{max}. View the breakdown in the version timeline.',
            },
            "ur": {
                "title": "لیکچر کا اسکور تیار",
                "body": '"{topic}" کے محفوظ شدہ ورژن کو {total}/{max} اسکور ملا۔ تفصیل ورژن ٹائم لائن میں دیکھیں۔',
            },
            "sd": {
                "title": "ليڪچر جو اسڪور تيار",
                "body": '"{topic}" جي محفوظ ٿيل ورزن کي {total}/{max} اسڪور مليو۔ تفصيل ورزن ٽائيم لائن ۾ ڏسو۔',
            },
            "ps": {
                "title": "لیکچر ارزول شو",
                "body": 'ستاسو د "{topic}" خوندي شوی نسخه {total}/{max} امتیاز ترلاسه کړ۔ تفصیل د نسخې مهال ویش کې وګورئ۔',
            },
        }
    },
    "lectures.coaching_suggestion": {
        "default": {
            "en": {
                "title": "A tip for you",
                "body": "Your Teaching Innovation Record has a new coaching suggestion.",
            },
            "ur": {
                "title": "آپ کے لیے ایک تجویز",
                "body": "آپ کے ٹیچنگ انوویشن ریکارڈ میں ایک نئی کوچنگ تجویز موجود ہے۔",
            },
            "sd": {
                "title": "توهان لاءِ هڪ صلاح",
                "body": "توهان جي ٽيچنگ انوويشن رڪارڊ ۾ هڪ نئين ڪوچنگ صلاح موجود آهي۔",
            },
            "ps": {
                "title": "تاسو لپاره یوه لار چاره",
                "body": "ستاسو په ښوونې د نوښت ریکارډ کې یوه نوې روزنیزه وړاندیز شتون لري۔",
            },
        }
    },
    "lectures.benchmark_updated": {
        "default": {
            "en": {
                "title": "Your standing updated",
                "body": "Top {percent}% of {subject} teachers in {region} — see your latest standing.",
            },
            "ur": {
                "title": "آپ کی پوزیشن اپ ڈیٹ ہوئی",
                "body": "{region} میں {subject} اساتذہ کے ٹاپ {percent}% میں — اپنی تازہ ترین پوزیشن دیکھیں۔",
            },
            "sd": {
                "title": "توهان جي پوزيشن اپڊيٽ ٿي",
                "body": "{region} ۾ {subject} استادن جي ٽاپ {percent}% ۾ — پنهنجي تازي پوزيشن ڏسو۔",
            },
            "ps": {
                "title": "ستاسو دریځ تازه شو",
                "body": "په {region} کې د {subject} ښوونکو له غوره {percent}٪ څخه — خپل وروستی دریځ وګورئ۔",
            },
        }
    },
    "lectures.published": {
        "default": {
            "en": {
                "title": "Lecture published",
                "body": 'Your lecture on "{topic}" is now visible to enrolled students.',
            },
            "ur": {
                "title": "لیکچر شائع ہو گیا",
                "body": '"{topic}" پر آپ کا لیکچر اب اندراج شدہ طلبہ کے لیے دستیاب ہے۔',
            },
            "sd": {
                "title": "ليڪچر شايع ٿي ويو",
                "body": '"{topic}" تي توهان جو ليڪچر هاڻي داخل ٿيل شاگردن لاءِ موجود آهي۔',
            },
            "ps": {
                "title": "لیکچر خپور شو",
                "body": 'ستاسو د "{topic}" لیکچر اوس نوم لیکلي زده کوونکو ته ښکاري۔',
            },
        },
        "student": {
            "en": {
                "title": "New lecture available",
                "body": 'A new lecture on "{topic}" is ready for you.',
            },
            "ur": {
                "title": "نیا لیکچر دستیاب ہے",
                "body": '"{topic}" پر ایک نیا لیکچر آپ کے لیے تیار ہے۔',
            },
            "sd": {
                "title": "نئون ليڪچر موجود آهي",
                "body": '"{topic}" تي هڪ نئون ليڪچر توهان لاءِ تيار آهي۔',
            },
            "ps": {
                "title": "نوی لیکچر شتون لري",
                "body": 'د "{topic}" په اړه یو نوی لیکچر ستاسو لپاره چمتو دی۔',
            },
        },
        "parent": {
            "en": {
                "title": "New lecture for your child",
                "body": 'A lecture on "{topic}" was published for your child\'s class.',
            },
            "ur": {
                "title": "آپ کے بچے کے لیے نیا لیکچر",
                "body": 'آپ کے بچے کی جماعت کے لیے "{topic}" پر لیکچر شائع ہوا۔',
            },
            "sd": {
                "title": "توهان جي ٻار لاءِ نئون ليڪچر",
                "body": 'توهان جي ٻار جي ڪلاس لاءِ "{topic}" تي ليڪچر شايع ٿيو۔',
            },
            "ps": {
                "title": "ستاسو د ماشوم لپاره نوی لیکچر",
                "body": 'ستاسو د ماشوم ټولګي لپاره د "{topic}" لیکچر خپور شو۔',
            },
        },
    },
    # M-16 next-day review (Flow 7 §7). Teacher card ready at 06:00 PKT; mini-lecture
    # assignment goes only to the students whose questions triggered it (T-204).
    "lectures.next_day_review_ready": {
        "default": {
            "en": {
                "title": "Your daily review is ready",
                "body": 'Yesterday\'s student questions on "{topic}" are summarised in your review card.',
            },
            "ur": {
                "title": "آپ کا روزانہ جائزہ تیار ہے",
                "body": '"{topic}" پر کل کے طلبہ کے سوالات کا خلاصہ آپ کے جائزہ کارڈ میں موجود ہے۔',
            },
            "sd": {
                "title": "توهان جو روزانو جائزو تيار آهي",
                "body": '"{topic}" تي ڪالهه جي شاگردن جي سوالن جو خلاصو توهان جي جائزي ڪارڊ ۾ آهي۔',
            },
            "ps": {
                "title": "ستاسو ورځنۍ بیاکتنه چمتو ده",
                "body": 'د "{topic}" په اړه د پرون د زده کوونکو پوښتنې ستاسو د بیاکتنې کارت کې لنډې شوې دي۔',
            },
        },
    },
    "lectures.mini_lecture_assigned": {
        # Recipients are always the triggering students, so default = student copy.
        "default": {
            "en": {
                "title": "A short follow-up lecture for you",
                "body": 'Your teacher shared a mini-lecture on "{topic}" to help with your question.',
            },
            "ur": {
                "title": "آپ کے لیے ایک مختصر فالو اپ لیکچر",
                "body": 'آپ کے سوال میں مدد کے لیے استاد نے "{topic}" پر ایک مختصر لیکچر بھیجا ہے۔',
            },
            "sd": {
                "title": "توهان لاءِ هڪ مختصر فالو اپ ليڪچر",
                "body": 'توهان جي سوال ۾ مدد لاءِ استاد "{topic}" تي هڪ مختصر ليڪچر موڪليو آهي۔',
            },
            "ps": {
                "title": "ستاسو لپاره یو لنډ تعقیبي لیکچر",
                "body": 'ستاسو د پوښتنې د مرستې لپاره ښوونکي د "{topic}" په اړه یو لنډ لیکچر شریک کړ۔',
            },
        },
    },
}

# T-257 — promotion outcome templates (Flow 2 §7).
LECTURE_TEMPLATES["lectures.promoted"] = {
    "default": {
        "en": {
            "title": "You've been promoted",
            "body": "You have been promoted to the next grade for the new academic session.",
        },
        "ur": {
            "title": "آپ پروموٹ ہو گئے",
            "body": "آپ کو نئے تعلیمی سیشن کے لیے اگلی جماعت میں پروموٹ کر دیا گیا ہے۔",
        },
        "sd": {
            "title": "توهان پروموٽ ٿيا",
            "body": "توهان کي نئين تعليمي سيشن لاءِ ايندڙ گريڊ ۾ پروموٽ ڪيو ويو آهي۔",
        },
        "ps": {
            "title": "تاسو ترفیع شوي یاست",
            "body": "تاسو د نوي تحصیلي غونډې لپاره راتلونکي ټولګي ته ترفیع شوي یاست۔",
        },
    }
}
LECTURE_TEMPLATES["lectures.held_back"] = {
    "default": {
        "en": {
            "title": "Held in your current grade",
            "body": "You remain in your current grade for the new academic session.",
        },
        "ur": {
            "title": "موجودہ جماعت میں",
            "body": "نئے تعلیمی سیشن کے لیے آپ موجودہ جماعت میں ہی رہیں گے۔",
        },
        "sd": {
            "title": "موجوده گريڊ ۾",
            "body": "نئين تعليمي سيشن لاءِ توهان موجوده گريڊ ۾ رهندا۔",
        },
        "ps": {
            "title": "په اوسني ټولګي کې",
            "body": "د نوي تحصیلي غونډې لپاره تاسو په اوسني ټولګي کې پاتې یاست۔",
        },
    }
}

TEMPLATE_CHANNELS: dict[str, frozenset[str]] = {
    key: frozenset({"in_app"}) for key in LECTURE_TEMPLATES
}


def render_lecture_template(
    template_key: str,
    *,
    locale: str = DEFAULT_LOCALE,
    variant: str = "default",
    params: dict[str, str] | None = None,
) -> dict[str, str]:
    """Return rendered title/body for a lectures template key and locale."""
    if template_key not in LECTURE_TEMPLATES:
        raise KeyError(f"Unknown lectures template: {template_key}")

    variants = LECTURE_TEMPLATES[template_key]
    if variant not in variants:
        raise KeyError(f"Unknown variant '{variant}' for template '{template_key}'")

    loc = locale if locale in SUPPORTED_LOCALES else DEFAULT_LOCALE
    fields = variants[variant].get(loc) or variants[variant][DEFAULT_LOCALE]
    safe_params = params or {}
    return {key: value.format(**safe_params) for key, value in fields.items()}
