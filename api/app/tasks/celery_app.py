"""Celery worker entrypoint — configures broker and registers tasks."""

import app.tasks.smoke  # noqa: F401
from app.infrastructure.celery.celery_app import celery_app

# Ingestion tasks pull optional PDF/langchain deps — register when available.
try:
    import app.features.library.school_tasks  # noqa: F401
except ImportError:
    pass

try:
    import app.features.library.tasks  # noqa: F401
except ImportError:
    pass

try:
    import app.features.invites.tasks  # noqa: F401
except ImportError:
    pass

try:
    import app.features.parent_signup.tasks  # noqa: F401
except ImportError:
    pass

try:
    import app.features.student_onboarding.tasks  # noqa: F401
except ImportError:
    pass

try:
    import app.features.data_rights.tasks  # noqa: F401
except ImportError:
    pass

try:
    import app.features.graduation.tasks  # noqa: F401
except ImportError:
    pass

try:
    import app.features.exam_frameworks.tasks  # noqa: F401
except ImportError:
    pass

try:
    import app.features.lectures.tasks  # noqa: F401
except ImportError:
    pass

try:
    import app.features.lectures.independent_tasks  # noqa: F401
except ImportError:
    pass

try:
    import app.features.quizzes.tasks  # noqa: F401
except ImportError:
    pass

try:
    import app.features.teacher_coaching.benchmark_tasks  # noqa: F401
except ImportError:
    pass

try:
    import app.features.student_questions.tasks  # noqa: F401
except ImportError:
    pass

try:
    import app.features.concept_enrichment.tasks  # noqa: F401
except ImportError:
    pass

try:
    import app.features.student_highlights.tasks  # noqa: F401
except ImportError:
    pass

try:
    import app.features.next_day_review.tasks  # noqa: F401
except ImportError:
    pass

try:
    import app.features.promotions.tasks  # noqa: F401
except ImportError:
    pass

try:
    import app.features.self_study.tasks  # noqa: F401
except ImportError:
    pass

try:
    import app.features.intelligence.tasks  # noqa: F401
except ImportError:
    pass

__all__ = ["celery_app"]
