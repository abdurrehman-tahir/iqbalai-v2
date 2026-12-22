"""Celery beat schedule — ALL scheduled jobs defined here.

Populated per feature as milestones land. Empty at M-00.
Per ARCH §10.6.
"""

from __future__ import annotations

from celery.schedules import crontab

# Beat schedule is registered in celery_app.conf.beat_schedule in celery_app.py
# Add entries here and import them in configure_celery() as features are added.
BEAT_SCHEDULE: dict[str, object] = {
    "account-expire-stale-invites": {
        "task": "account.expire_stale_invites",
        "schedule": crontab(minute=0),  # hourly sweep
    },
    "unlinked-parent-auto-suspend-sweep": {
        "task": "unlinked_parent.auto_suspend_sweep",
        "schedule": crontab(hour=3, minute=0),  # daily sweep
    },
    "self-study-exam-countdown-sweep": {
        "task": "self_study.exam_countdown_sweep",
        "schedule": crontab(hour=8, minute=0),  # daily sweep
    },
    "self-study-diagnostic-retake-sweep": {
        "task": "self_study.diagnostic_retake_sweep",
        "schedule": crontab(hour=8, minute=30),  # daily after exam countdown
    },
    "graduation-migrate-eligible-students": {
        "task": "graduation.migrate_eligible_students",
        "schedule": crontab(hour=4, minute=0),  # daily sweep
    },
    "graduation-migration-reminder-sweep": {
        "task": "graduation.migration_reminder_sweep",
        "schedule": crontab(hour=9, minute=0),  # daily sweep
    },
    # M-07 exam frameworks (ARCH §10.6).
    "framework-approval-sla-sweep": {
        "task": "framework.approval_sla_sweep",
        "schedule": crontab(hour=7, minute=0),  # daily: reminder@7d, escalation@14d
    },
    # Runs daily; the task re-researches PUBLISHED frameworks whose last run is older
    # than FRAMEWORK_REFRESH_DAYS (default 90) — cadence enforced in the task (T-095).
    "refresh-exam-frameworks": {
        "task": "framework.refresh_quarterly",
        "schedule": crontab(hour=22, minute=0),  # 03:00 PKT
    },
    # M-09 voice conversation (#25, flow-5 §6 Limits): raw audio retained 24h.
    # Hourly (not daily) so the 24h cutoff is tight rather than up to 48h stale.
    "purge-expired-voice-audio": {
        "task": "lectures.purge_voice_audio",
        "schedule": crontab(minute=15),  # hourly, offset from the invite sweep
    },
    # M-12 student lecture sessions (T-151): end after 30 min inactivity.
    # Every 5 minutes keeps the idle cutoff within ~35 min worst case.
    "end-inactive-lecture-sessions": {
        "task": "lectures.end_inactive_sessions",
        "schedule": crontab(minute="*/5"),
    },
    # M-10 teacher benchmarking (T-139, Flow 5 §3.11 #37). Sunday 01:00 PKT.
    "benchmark-update-weekly": {
        "task": "benchmark.update_weekly",
        "schedule": crontab(day_of_week=0, hour=20, minute=0),
    },
    # M-15 concept enrichment cache (T-189, ARCH §10.6 locked entry): daily at
    # 00:30 PKT; the sweep regenerates entries older than
    # CONCEPT_ENRICHMENT_CACHE_DAYS (default 90) — cadence enforced in the task.
    "refresh-concept-applications": {
        "task": "concept.refresh_quarterly",
        "schedule": crontab(hour=19, minute=30),
    },
    # M-15 nightly flashcard batch notification (T-193, flow-6 §7, ARCH §10.6
    # locked entry): 23:15 PKT, one in-app note per student, never per card.
    "batch-flashcard-notifications": {
        "task": "flashcards.batch_notification",
        "schedule": crontab(hour=18, minute=15),
    },
    # M-13 student_question_image 1-year retention purge (T-166 / T-170).
    # Daily is plenty for a year-long window; offset from the other daily sweeps.
    "purge-expired-student-question-images": {
        "task": "student_questions.purge_expired_question_images",
        "schedule": crontab(hour=3, minute=30),
    },
    # M-16 next-day review overnight aggregation (T-196, Flow 7 §3.1):
    # 23:00 Asia/Karachi = 18:00 UTC. Fans out one isolated task per active school.
    "review-aggregate-nightly": {
        "task": "review.aggregate_nightly",
        "schedule": crontab(hour=18, minute=0),  # 23:00 PKT
    },
    # T-200 (Flow 7 §3.1): all cards due by 05:00 PKT, teachers notified at 06:00
    # PKT — never earlier. Supersedes the stale ARCH §10.6 sample
    # (``lessons.send_next_day_reviews`` @ 02:00 PKT); the flow spec wins.
    "review-check-sla": {
        "task": "review.check_sla",
        "schedule": crontab(hour=0, minute=0),  # 05:00 PKT
    },
    "review-notify-ready": {
        "task": "review.notify_ready",
        "schedule": crontab(hour=1, minute=0),  # 06:00 PKT
    },
    # M-22 promotion expiry (T-255 / ARCH §10.6): 04:30 PKT.
    "expire-unattended-promotions": {
        "task": "promotion.expire_unattended",
        "schedule": crontab(hour=23, minute=30),  # 04:30 PKT
        "options": {"queue": "default"},
    },
    # M-17 self-study granularity refine (T-216) — nightly.
    "self-study-refine-granularity": {
        "task": "self_study.refine_granularity_sweep",
        "schedule": crontab(hour=19, minute=0),  # 00:00 PKT
    },
    # M-17 session reminders (T-218) — every 5 min rolling window.
    "self-study-send-session-reminders": {
        "task": "self_study.send_session_reminders",
        "schedule": crontab(minute="*/5"),
        "kwargs": {"school_id": "system"},
    },
    # M-17 adherence check (T-219) — ~22:00 Asia/Karachi = 17:00 UTC.
    "self-study-check-adherence": {
        "task": "self_study.check_adherence_sweep",
        "schedule": crontab(hour=17, minute=0),  # 22:00 PKT
    },
}
