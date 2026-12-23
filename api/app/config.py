"""Application settings via Pydantic Settings."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All configuration read from environment variables.

    Per ENV_VARS.md — every secret or external URL is read from env.
    Never hardcode values here.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database
    DB_URL: str = "postgresql+asyncpg://iqbalai:iqbalai@localhost:5432/iqbalai"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # NATS
    NATS_URL: str = "nats://localhost:4222"
    # When false, lifespan skips eager NATS connect (core-only compose boot — T-236).
    EVENTS_ENABLED: bool = False

    # M-14 — live feedback + per-session adaptation (Flow 6 §3.7–§3.9).
    AI_ADAPT_QUESTION_THRESHOLD: int = 2
    LIVE_FEEDBACK_TICK_SECONDS: int = 60
    LIVE_FEEDBACK_PANEL_DELAY_SECONDS: int = 120
    STUCK_NUDGE_SECONDS: int = 600
    EVENT_PIPELINE_LAG_SECONDS: int = 30
    EVENT_PIPELINE_LAG_CHECK_SECONDS: int = 15

    # MinIO / S3-compatible
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minio_admin"
    MINIO_SECRET_KEY: str = "change_me"
    MINIO_BUCKET_PDFS: str = "pdfs"
    MINIO_BUCKET_AUDIO: str = "audio"
    MINIO_BUCKET_ML_MODELS: str = "ml-models"
    MINIO_BUCKET_EXPORTS: str = "exports"

    # Qdrant
    QDRANT_URL: str = "http://localhost:6333"

    # OIDC / Authentik
    OIDC_ISSUER_URL: str = "http://localhost:9000/application/o/iqbalai/"
    OIDC_CLIENT_ID: str = "iqbalai-api"
    OIDC_CLIENT_SECRET: str = "change_me"
    OIDC_JWKS_URL: str = "http://localhost:9000/application/o/iqbalai/jwks/"
    # Authorize/token endpoints are shared across all Authentik providers (not
    # slugged per-application like the issuer/JWKS above) — T-244, ARCH §6.4.
    OIDC_AUTHORIZE_URL: str = "http://localhost:9000/application/o/authorize/"
    OIDC_TOKEN_URL: str = "http://localhost:9000/application/o/token/"
    # RFC 7009 revoke endpoint, called at logout (T-246, ARCH §6.8) — also
    # shared/unslugged, same as authorize/token above.
    OIDC_REVOKE_URL: str = "http://localhost:9000/application/o/revoke/"
    AUTHENTIK_API_URL: str = "http://localhost:9000/api/v3"
    AUTHENTIK_API_TOKEN: str = ""

    # Cookie session (T-244, ARCH §6.4/§6.17). `Secure` requires HTTPS — strict
    # by default; local dev over http://localhost sets this false in .env.
    COOKIE_SECURE: bool = True

    # App URLs + email (T-030 invite flow)
    APP_URL: str = "http://localhost:3000"
    EMAIL_PROVIDER: str = "log"  # log | smtp | brevo (brevo not implemented yet)
    EMAIL_FROM: str = "noreply@iqbalai.local"
    SMTP_HOST: str = ""
    SMTP_PORT: int = 465
    SMTP_USE_SSL: bool = True
    SMTP_USE_TLS: bool = False
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_TIMEOUT: int = 30

    # LLM
    LLM_PROVIDER: str = "groq"
    LLM_BASE_URL: str = "https://api.groq.com/openai/v1"
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "qwen/qwen3.6-27b"
    LLM_FALLBACK_PROVIDER: str = "openai"
    LLM_FALLBACK_BASE_URL: str = "https://api.openai.com/v1"
    LLM_FALLBACK_API_KEY: str = ""
    LLM_FALLBACK_MODEL: str = "gpt-4o-mini"

    # Task-specific model overrides
    LECTURE_GEN_MODEL: str = ""
    CHATBOT_MODEL: str = ""
    STUDENT_QA_MODEL: str = ""
    VA_MODEL: str = ""
    SCORING_MODEL: str = ""

    # Vision-LLM routing (T-168, ARCH §8.22 / STACK_LOCK §4). Used whenever a
    # chat call carries ``attached_images`` — a ~2-3x cost multiplier vs. the
    # text model is accepted per Flow 6 §3.5. May be configured with a
    # ``groq:`` provider prefix (stripped at resolve time) to mirror how some
    # ops tooling names Groq-hosted models.
    LLM_VISION_MODEL: str = "llama-3.2-90b-vision-preview"

    # Vision Q&A cost guard (T-170). Soft daily ceiling per student — crossing
    # it raises a ValidationError before the LLM call (no charge incurred).
    # USD-per-call is an optional observability estimate, not billing-grade.
    VISION_QA_DAILY_SOFT_CEILING: int = 20
    VISION_QA_USD_PER_CALL: float = 0.01

    # Embeddings — infinity (prod) or local sentence-transformers (dev, low RAM)
    EMBEDDING_PROVIDER: str = "infinity"  # infinity | local
    EMBEDDING_MODEL: str = ""  # empty = provider default (BGE-M3 or MiniLM)
    EMBEDDING_VECTOR_DIM: int = 0  # 0 = provider default (1024 or 384)
    INFINITY_URL: str = "http://localhost:7997"

    # Web search — self-hosted SearXNG (RAG tier-3 fallback + framework research,
    # STACK_LOCK §Web-search; ARCH §7.12/§8.21).
    WEBSEARCH_URL: str = "http://localhost:8888"

    # Voice conversation during lecture creation (T-121, STACK_LOCK §4.4).
    # STT: faster-whisper, lazy-loaded in-process (mirrors EMBEDDING_PROVIDER=local —
    # embedder.py's _get_local_model pattern). Model auto-downloads from the HF Hub on
    # first use unless STT_LOCAL_FILES_ONLY + a pre-populated STT_DOWNLOAD_ROOT are set.
    STT_MODEL_SIZE: str = "medium"
    STT_DEVICE: str = "cpu"  # cpu | cuda | auto
    STT_COMPUTE_TYPE: str = "int8"  # int8 for CPU; float16 for GPU
    STT_DOWNLOAD_ROOT: str = ""  # empty = HF Hub default cache dir
    STT_LOCAL_FILES_ONLY: bool = False
    # TTS — Piper (English/Urdu fast path). Voice model files (.onnx + .onnx.json) are
    # provisioned separately (`python -m piper.download_voices <voice>`) — empty path
    # means "not provisioned yet", which the voice router treats as VoiceUnavailable
    # (locked graceful-degradation edge case, flow-5 §5.4).
    PIPER_VOICE_EN_PATH: str = ""
    PIPER_VOICE_UR_PATH: str = ""
    # TTS — Pashto voice for Edge-TTS (Microsoft public endpoint, unsupported).
    EDGE_TTS_VOICE_PS: str = "ps-AF-LatifaNeural"
    # TTS — Sindhi via AI4Bharat. No verified self-hostable package/image at launch
    # (flagged in T-121 PR notes); empty URL means VoiceUnavailable, same fallback path.
    AI4BHARAT_TTS_URL: str = ""
    # Voice session limits (flow-5 §6 Limits, #25).
    VOICE_AUDIO_RETENTION_HOURS: int = 24
    VOICE_SESSION_MAX_MINUTES: int = 60

    # Exam-framework AI research (T-093, ARCH §3.19/§8.21).
    # Hard USD cost ceiling per research run; agent halts + flags a partial result
    # if the estimated LLM spend crosses it.
    FRAMEWORK_RESEARCH_COST_CEILING_USD: float = 10.0
    # Blended token price used to estimate a run's USD cost from LLM usage. A safety
    # knob for the ceiling above — not billing-grade; tune per provider.
    FRAMEWORK_RESEARCH_USD_PER_1K_TOKENS: float = 0.001
    # How many top search results to fetch + synthesise per run (§8.21: 10-20).
    FRAMEWORK_RESEARCH_MAX_SOURCES: int = 15

    # Browser origins allowed for cross-origin API calls (comma-separated).
    CORS_ALLOWED_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    GRADUATION_GRACE_DAYS: int = 180
    FINAL_GRADE_LEVEL_ORDINAL: int = 12
    GRADUATION_MIGRATION_MAX_ATTEMPTS: int = 5

    # Exam-framework approval SLA (T-094, Flow 4 §3.5.1, ARCH §3.19/§10.6). The
    # Platform-Admin approval target is 72h; a reminder fires after REMINDER_DAYS and
    # an escalation after ESCALATION_DAYS for any plan still in PENDING_APPROVAL.
    FRAMEWORK_APPROVAL_SLA_HOURS: int = 72
    FRAMEWORK_APPROVAL_REMINDER_DAYS: int = 7
    FRAMEWORK_APPROVAL_ESCALATION_DAYS: int = 14
    # Refresh cadence (days) for the quarterly Pattern-A re-research (T-095, ARCH
    # §8.21/§10.6). The beat runs daily and picks PUBLISHED frameworks whose last
    # research run is older than this — cadence is enforced in the task, not the beat.
    FRAMEWORK_REFRESH_DAYS: int = 90

    # Concept enrichment cache age (T-189, flow-6 §3.10, ARCH §10.6). The beat
    # `concept.refresh_quarterly` runs daily and regenerates per-concept
    # enrichment older than this many days — cadence enforced in the task.
    CONCEPT_ENRICHMENT_CACHE_DAYS: int = Field(default=90, ge=1, le=365)
    # Blended token price used to log/persist an enrichment run's estimated USD
    # cost (T-190; observability, not billing-grade — cf. FRAMEWORK_RESEARCH_*).
    CONCEPT_ENRICHMENT_USD_PER_1K_TOKENS: float = Field(default=0.001, ge=0)

    # M-17 self-study (T-217 / T-219) — Google Calendar OAuth is env-gated; hidden when false.
    GOOGLE_CALENDAR_SYNC_ENABLED: bool = False
    ADHERENCE_CHECK_HOUR_KARACHI: int = Field(default=22, ge=0, le=23)

    # Subscription module — Phase 2 placeholders (ARCH §3.17 / §11.20). Empty at launch.
    STRIPE_API_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""

    @property
    def cors_allowed_origins(self) -> list[str]:
        return [o.strip() for o in self.CORS_ALLOWED_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return the cached Settings singleton."""
    return Settings()
