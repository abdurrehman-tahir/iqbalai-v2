/**
 * Typed API client for the IqbalAI FastAPI backend.
 * All fetch calls go through here — never use raw fetch() in components.
 */

import type {
  AcceptInviteRequest,
  AdminUserInviteCreate,
  DisclaimerVersionCreate,
  DisclaimerVersionRead,
  DistrictCreate,
  DistrictUpdate,
  ExamSyllabusCreate,
  ExamSyllabusRead,
  ExamSyllabusUpdate,
  ExamFrameworkCreate,
  ExamFrameworkRead,
  ExamFrameworkUpdate,
  FrameworkResearchJobRead,
  FrameworkStudyPlanRead,
  FrameworkRejectRequest,
  AvailableFrameworkRead,
  StudentSelectionRead,
  StudentStudyPlanRead,
  LibraryUploadParams,
  LibraryUploadResponse,
  MeResponse,
  Notification,
  PersonaRead,
  PersonaUpdate,
  PostLoginResponse,
  LoginRequest,
  LoginResponse,
  ForgotPasswordRequest,
  ResetPasswordRequest,
  EmailTokenRequest,
  GenericMessageResponse,
  SubjectCreate,
  SubjectRead,
  SubjectUpdate,
  AcademicSessionCreate,
  AcademicSessionRead,
  ActiveSessionRead,
  GradeCreate,
  GradeRead,
  GradePromotionRequestCreate,
  GradePromotionRequestRead,
  GradePromotionRejectRequest,
  PromotionRosterStudentRead,
  GraduationRequestCreate,
  GraduationRequestRead,
  StudentGraduationStatusRead,
  SectionCreate,
  SectionRead,
  StudentEnrollmentCreate,
  StudentEnrollmentRead,
  OfferingCreate,
  OfferingRead,
  OfferingAssign,
  EligibleTeacherRead,
  TeacherOnboardingRead,
  TeacherCapacityUpdate,
  TeacherCapacityUpdateRead,
  TeacherProfileComplete,
  TeacherOfferingRead,
  WizardCurriculumRead,
  WizardTopicsRead,
  WizardReferenceRead,
  WizardEstimateRead,
  LectureDraftRead,
  LectureDraftUpsert,
  LectureGenerateRequest,
  LectureGenerateRead,
  LectureParagraphRead,
  LectureLinkCreate,
  LectureLinkRead,
  LectureAccessSettingsRead,
  LectureAccessSettingsUpdate,
  LectureRosterRead,
  LectureTeacherTipsRead,
  LectureVersionSaveRequest,
  LectureVersionRead,
  LectureVersionListResponse,
  LecturePublishRead,
  VoiceTranscribeRead,
  StudentQuizCardRead,
  StudentQuizDetailRead,
  QuizAttemptResultRead,
  TeacherStudentQuizResultRead,
  QuizOfferingAggregateRead,
  LectureImageUploadRead,
  DiagramSuggestionsRead,
  DiagramSuggestionAccept,
  EditSessionHeartbeatRequest,
  EditSessionRead,
  CoachingSuggestionRead,
  CoachingResponseRequest,
  TeacherBenchmarkRead,
  BenchmarkOptOutRequest,
  TeacherMetricsRead,
  IndependentWizardReferenceRead,
  IndependentLectureGenerateRequest,
  IndependentLectureRead,
  SchoolStudentOnboardingRead,
  StudentProfileBasicComplete,
  StudentModeSelect,
  StudentModeRead,
  StudentModeUpdate,
  SelfStudyEntryRead,
  SelfStudyStateUpdate,
  SelfStudySessionRead,
  SelfStudySessionStart,
  SelfStudyQuestionCreate,
  SelfStudyQuestionRead,
  DueFlashcardsListRead,
  SelfStudyGoalRead,
  SelfStudyGoalTodayRead,
  SelfStudyGoalSet,
  SelfStudyGoalAchieve,
  SelfStudyMaterialListRead,
  SelfStudyMaterialRead,
  SelfStudyMaterialTypedCreate,
  SelfStudyMaterialUploadResult,
  SelfStudyBookType,
  PrepBookGateRead,
  StudyPlanConversationAnswer,
  StudyPlanConversationRead,
  StudyPlanActiveRead,
  StudyPlanRead,
  StudyPlanRefineRequest,
  ReminderPreferencesRead,
  ReminderPreferencesUpdate,
  GoogleCalendarConfigRead,
  AdherenceSummaryRead,
  DiagnosticRead,
  DiagnosticResultRead,
  DiagnosticStartRequest,
  DiagnosticSaveAnswers,
  SchoolCreate,
  SchoolUpdate,
  SubscriptionTierCreate,
  SubscriptionTierRead,
  SubscriptionStateRead,
  SubscriptionTierUpdate,
  TosAcceptResponse,
  TosDeclineResponse,
  TosVersion,
  TosVersionCreate,
  TosVersionRead,
  IndependentSignupCreate,
  IndependentSignupInfo,
  IndependentSignupResponse,
  IndependentTeacherOnboardingRead,
  IndependentTeacherProfileComplete,
  IndependentStudentOnboardingRead,
  IndependentStudentProfileComplete,
  ExamFrameworkOption,
  TeacherActivityShare,
  TeacherActivityShareRead,
  StudentLectureCardRead,
  StudentLectureViewerRead,
  LectureSessionRead,
  LectureAudioCacheRead,
  StudentQuestionRead,
  StudentQuestionCreateRequest,
  StudentQuestionFollowUpRequest,
  StudentQuestionAnswerRead,
  StudentQuestionImageUploadRead,
  StudentHighlightRead,
  MyHighlightsPage,
  PairedFlashcardRead,
  FlashcardBackUpdate,
  DeletedResponse,
  LectureConceptRead,
  ConceptEnrichmentRead,
  SimulationProgressRead,
  SimulationStateUpdate,
  LectureRatingSubmit,
  MyLectureRatingRead,
  LectureRatingSummaryRead,
  ReviewSummaryRead,
  ReviewDetailRead,
  ReflectionCreate,
  ReviewReplyCreate,
  ClusterSkipCreate,
} from "./types";

// Re-export M-15 generated types (A-002).
export type {
  StudentHighlightRead,
  HighlightMarkRead,
  MyHighlightRead,
  MyHighlightsPage,
  PairedFlashcardRead,
  FlashcardBackUpdate,
  LectureConceptRead,
  ConceptEnrichmentRead,
  MiniSimSpecRead,
  SimulationProgressRead,
  SimulationStateUpdate,
  LectureRatingSubmit,
  MyLectureRatingRead,
  LectureRatingSummaryRead,
} from "./types";

// Re-export M-12 generated types (A-002) for consumers importing from `@/lib/api`.
export type {
  TeacherActivityShare,
  TeacherActivityShareRead,
  TeacherActivityShareUpdate,
  StudentLectureCardRead,
  StudentLectureParagraphRead,
  StudentLectureViewerRead,
  StudentLectureSourceTier,
  LectureSessionRead,
  LectureAudioAlignmentSpan,
  LectureAudioCacheRead,
  LectureAudioRequest,
  StudentQuestionRead,
  StudentQuestionCreateRequest,
  StudentQuestionFollowUpRequest,
  StudentQuestionAnswerRead,
  StudentQuestionImageUploadRead,
  ConversationTurnRead,
  QuestionClassification,
} from "./types";
export type { AttachedImageRef } from "./types";
export type {
  ReviewSummaryRead,
  ReviewDetailRead,
  ReviewClusterView,
  ReviewQuestionView,
  ReviewReplyRead,
  ReflectionCreate,
  ReviewReplyCreate,
  ClusterSkipCreate,
} from "./types";

export const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

/**
 * The backend returns lecture-image URLs already prefixed with "/api/v1/..."
 * (T-132) — since they're rendered as plain `<img src>` tags, not fetched via
 * `request()`, they need the API's origin (not API_BASE, which already ends
 * in "/api/v1" and would duplicate the prefix).
 */
function toAbsoluteApiUrl(pathWithApiV1Prefix: string): string {
  const origin = API_BASE.replace(/\/api\/v1\/?$/, "");
  return `${origin}${pathWithApiV1Prefix}`;
}

export type {
  Notification,
  PersonaRead as Persona,
  ExamSyllabusRead as Syllabus,
  ExamFrameworkRead as Framework,
  FrameworkResearchJobRead as FrameworkResearchJob,
  SubscriptionTierRead as SubscriptionTier,
  SubscriptionStateRead,
  SubjectRead as Subject,
  SubjectCreate,
  SubjectUpdate,
  SubjectStatus,
  SchoolCreate,
  SchoolUpdate,
  GradeRead as Grade,
  GradeCreate,
  GradeStatus,
  SectionRead as Section,
  OfferingRead,
  EligibleTeacherRead,
  LibraryBookRead as LibraryBook,
  TosVersion,
  TeacherBenchmarkRead,
  TeacherMetricsRead,
  GradePromotionRequestCreate,
  GradePromotionRequestRead,
  GradePromotionRequestStatus,
  GradePromotionRejectRequest,
  PromotionRosterStudentRead,
  GraduationRequestCreate,
  GraduationRequestRead,
  GraduationRequestStatus,
  StudentGraduationStatusRead,
  SelfStudyMaterialUploadResult,
  SelfStudyMaterialRead,
  SelfStudyMaterialListRead,
  SelfStudyBookType,
  PrepBookGateRead,
  StudyPlanConversationRead,
  StudyPlanRead,
  StudyPlanActiveRead,
  ReminderPreferencesRead,
  GoogleCalendarConfigRead,
  AdherenceSummaryRead,
} from "./types";

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details?: unknown
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/**
 * T-242 (audit C4): the backend now rejects any state-changing request with
 * this code when the caller hasn't accepted the current ToS — previously the
 * modal was decoration (dismissible with no consequence), now it's the only
 * way past a 403 on the next mutating call. Callers should treat this as "go
 * re-present the ToS acceptance flow", not a generic error toast.
 */
export const TOS_ACCEPTANCE_REQUIRED_CODE = "TOS_ACCEPTANCE_REQUIRED";

export function isTosAcceptanceRequiredError(err: unknown): err is ApiError {
  return err instanceof ApiError && err.code === TOS_ACCEPTANCE_REQUIRED_CODE;
}

type ValidationDetail = {
  loc?: unknown[];
  msg?: string;
  type?: string;
};

function formatValidationDetail(detail: ValidationDetail): string {
  const path = Array.isArray(detail.loc)
    ? detail.loc.filter((part) => part !== "body").join(".")
    : "";
  const msg = detail.msg ?? "Validation error";
  return path ? `${path}: ${msg}` : msg;
}

function parseApiErrorBody(
  body: unknown,
  status: number
): { code: string; message: string; details?: unknown } {
  if (body && typeof body === "object") {
    const record = body as Record<string, unknown>;

    if (record.error && typeof record.error === "object") {
      const err = record.error as Record<string, unknown>;
      return {
        code: String(err.code ?? "UNKNOWN_ERROR"),
        message: String(err.message ?? `Request failed with status ${status}`),
        details: err.details,
      };
    }

    if (Array.isArray(record.detail)) {
      const details = record.detail as ValidationDetail[];
      return {
        code: "VALIDATION_ERROR",
        message: details.map(formatValidationDetail).join("; "),
        details,
      };
    }

    if (typeof record.code === "string") {
      return {
        code: record.code,
        message: String(record.message ?? `Request failed with status ${status}`),
        details: record.details,
      };
    }
  }

  return {
    code: "UNKNOWN_ERROR",
    message: `Request failed with status ${status}`,
  };
}

/**
 * `token` is accepted but unused (T-245): the session is an HttpOnly cookie
 * the browser attaches automatically via `credentials: "include"`, never a
 * JS-held credential. The parameter stays so the ~50 existing call sites
 * (which read it from `useClientAuth()`) don't all need touching in this
 * change — a follow-up can drop it once that hook itself is retired.
 */
async function request<T>(path: string, options: RequestInit = {}, token?: string): Promise<T> {
  void token;
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });

  if (!res.ok) {
    let errorJson: {
      error?: { code?: string; message?: string };
      code?: string;
      message?: string;
      details?: unknown;
    } = {};
    try {
      errorJson = await res.json();
    } catch {
      // ignore parse errors
    }
    const err = errorJson.error ?? errorJson;
    throw new ApiError(
      res.status,
      err.code ?? "UNKNOWN_ERROR",
      err.message ?? `Request failed with status ${res.status}`,
      errorJson.details
    );
  }

  if (res.status === 204) return undefined as T;

  const envelope = await res.json();
  return (envelope.data ?? envelope) as T;
}

async function requestFormData<T>(path: string, formData: FormData, token?: string): Promise<T> {
  void token; // T-245: cookie-based session now — see `request()`'s docstring
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    body: formData,
    credentials: "include",
  });

  if (!res.ok) {
    let body: unknown = {};
    try {
      body = await res.json();
    } catch {
      // ignore parse errors
    }
    const parsed = parseApiErrorBody(body, res.status);
    throw new ApiError(res.status, parsed.code, parsed.message, parsed.details);
  }

  const envelope = await res.json();
  return (envelope.data ?? envelope) as T;
}

export const authApi = {
  login: (data: LoginRequest, next?: string) => {
    const qs = next ? `?next=${encodeURIComponent(next)}` : "";
    return request<LoginResponse>(`/auth/login${qs}`, {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  postLogin: () => request<PostLoginResponse>("/auth/post-login", { method: "POST" }),

  me: () => request<MeResponse>("/auth/me"),

  logout: () => request<void>("/auth/logout", { method: "POST" }),

  forgotPassword: (data: ForgotPasswordRequest) =>
    request<GenericMessageResponse>("/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  resetPassword: (data: ResetPasswordRequest) =>
    request<GenericMessageResponse>("/auth/reset-password", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  verifyEmail: (data: EmailTokenRequest) =>
    request<GenericMessageResponse>("/auth/verify-email", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  acceptInvite: (data: AcceptInviteRequest) =>
    request<{ status: string; email?: string; message: string }>("/auth/accept-invite", {
      method: "POST",
      body: JSON.stringify(data),
    }),
};

// ── Independent signup ────────────────────────────────────────────────────────

export type {
  IndependentSignupInfo,
  IndependentSignupCreate,
  IndependentSignupResponse,
} from "./types";

export const independentSignupApi = {
  getInfo: () => request<IndependentSignupInfo>("/independent/signup"),
  signup: (data: IndependentSignupCreate) =>
    request<IndependentSignupResponse>("/independent/signup", {
      method: "POST",
      body: JSON.stringify(data),
    }),
};

// ── Parent signup ─────────────────────────────────────────────────────────────

export interface ParentSignupInfo {
  languages: string[];
}

export interface ParentSignupCreate {
  email: string;
  password: string;
  display_name: string;
  language_preference: "en" | "ur" | "sd" | "ps";
}

export interface ParentSignupResponse {
  user_id: string;
  email: string;
  role: string;
  tenant_type: string;
  parent_state: string;
  message: string;
}

export const parentSignupApi = {
  getInfo: () => request<ParentSignupInfo>("/parents/signup"),
  signup: (data: ParentSignupCreate) =>
    request<ParentSignupResponse>("/parents/signup", {
      method: "POST",
      body: JSON.stringify(data),
    }),
};

// ── Parent-child links ────────────────────────────────────────────────────────

export interface ParentChildLinkRead {
  id: string;
  parent_user_id: string;
  student_user_id: string;
  status: "pending" | "approved" | "revoked";
  parent_name?: string | null;
  student_name?: string | null;
  student_email?: string | null;
  approved_at?: string | null;
  revoked_at?: string | null;
  read_only_access: boolean;
  created_at: string;
}

export interface ParentConnectionsRead {
  parent_state: string;
  links: ParentChildLinkRead[];
}

export interface StudentLinkRequestList {
  pending: ParentChildLinkRead[];
}

export interface StudentConnectionsRead {
  access_state: string;
  linked_parents: ParentChildLinkRead[];
  link_history: ParentChildLinkRead[];
}

export interface ParentStudentAccessStateRead {
  student_user_id: string;
  access_state: string;
  read_only_access: boolean;
}

export const parentChildLinksApi = {
  getConnections: (token: string) =>
    request<ParentConnectionsRead>("/parents/me/connections", {}, token),
  createLinkRequest: (token: string, student_email: string) =>
    request<ParentChildLinkRead>(
      "/parents/me/link-requests",
      { method: "POST", body: JSON.stringify({ student_email }) },
      token
    ),
  revokeLink: (token: string, linkId: string) =>
    request<ParentChildLinkRead>(`/parents/me/links/${linkId}/revoke`, { method: "POST" }, token),
  getStudentAccessState: (token: string, studentUserId: string) =>
    request<ParentStudentAccessStateRead>(
      `/parents/me/students/${studentUserId}/access-state`,
      {},
      token
    ),
  listStudentPending: (token: string) =>
    request<StudentLinkRequestList>("/students/me/link-requests", {}, token),
  getStudentConnections: (token: string) =>
    request<StudentConnectionsRead>("/students/me/connections", {}, token),
  approveLinkRequest: (token: string, linkId: string) =>
    request<ParentChildLinkRead>(
      `/students/me/link-requests/${linkId}/approve`,
      { method: "POST" },
      token
    ),
  revokeParentLink: (token: string, linkId: string) =>
    request<ParentChildLinkRead>(`/students/me/links/${linkId}/revoke`, { method: "POST" }, token),
};

// ── Independent teacher onboarding ────────────────────────────────────────────

export type { IndependentTeacherOnboardingRead, IndependentTeacherProfileComplete } from "./types";

export const independentTeacherOnboardingApi = {
  getOnboarding: (token: string) =>
    request<IndependentTeacherOnboardingRead>("/independent/teachers/me/onboarding", {}, token),
  completeProfile: (token: string, data: IndependentTeacherProfileComplete) =>
    request<IndependentTeacherOnboardingRead>(
      "/independent/teachers/me/profile",
      { method: "PUT", body: JSON.stringify(data) },
      token
    ),
};

export type {
  ExamFrameworkOption,
  IndependentStudentOnboardingRead,
  IndependentStudentProfileComplete,
} from "./types";

export const independentStudentOnboardingApi = {
  listExamFrameworks: () =>
    request<ExamFrameworkOption[]>("/independent/students/me/exam-frameworks"),
  getOnboarding: (token: string) =>
    request<IndependentStudentOnboardingRead>("/independent/students/me/onboarding", {}, token),
  completeProfile: (token: string, data: IndependentStudentProfileComplete) =>
    request<IndependentStudentOnboardingRead>(
      "/independent/students/me/profile",
      { method: "PUT", body: JSON.stringify(data) },
      token
    ),
  setExamDate: (token: string, exam_date: string) =>
    request<IndependentStudentOnboardingRead>(
      "/independent/students/me/exam-date",
      { method: "PUT", body: JSON.stringify({ exam_date }) },
      token
    ),
};

// ── Users ─────────────────────────────────────────────────────────────────────

export interface UserProfile {
  id: string;
  email: string;
  display_name: string;
  role: string;
  status: string;
  scoped_ids: string | null;
  district_id: string | null;
  school_id: string | null;
  created_at: string;
}

export const usersApi = {
  getMe: (token: string) => request<UserProfile>("/users/me", {}, token),
};

function mapTosVersion(raw: TosVersionRead): TosVersion {
  return {
    id: raw.id,
    version: raw.version_number,
    content: raw.content_md,
    effective_at: raw.effective_at,
  };
}

function mapDisclaimer(raw: DisclaimerVersionRead): TosVersion {
  return {
    id: raw.id,
    version: raw.version_number,
    content: raw.content,
    effective_at: raw.effective_at,
  };
}

// ── ToS ───────────────────────────────────────────────────────────────────────

export const tosApi = {
  getCurrent: async (token: string) =>
    mapTosVersion(await request<TosVersionRead>("/tos/current", {}, token)),
  acceptTos: (token: string, tosVersionId: string) =>
    request<TosAcceptResponse>(
      "/users/me/accept-tos",
      { method: "POST", body: JSON.stringify({ tos_version_id: tosVersionId }) },
      token
    ),
  declineTos: (token: string) =>
    request<TosDeclineResponse>(
      "/users/me/decline-tos",
      { method: "POST", body: JSON.stringify({}) },
      token
    ),
  list: async (token: string) =>
    (await request<TosVersionRead[]>("/admin/tos", {}, token)).map(mapTosVersion),
  publish: async (token: string, content: string) => {
    const payload: TosVersionCreate = { content_md: content, language: "en" };
    const raw = await request<TosVersionRead>(
      "/admin/tos",
      { method: "POST", body: JSON.stringify(payload) },
      token
    );
    return { id: raw.id, version: raw.version_number };
  },
  listDisclaimer: async (token: string) =>
    (await request<DisclaimerVersionRead[]>("/admin/disclaimer", {}, token)).map(mapDisclaimer),
  publishDisclaimer: async (token: string, content: string) => {
    const payload: DisclaimerVersionCreate = { content, language: "en" };
    const raw = await request<DisclaimerVersionRead>(
      "/admin/disclaimer",
      { method: "POST", body: JSON.stringify(payload) },
      token
    );
    return { id: raw.id, version: raw.version_number };
  },
};

// ── Exam Syllabi ──────────────────────────────────────────────────────────────

export const syllabiApi = {
  list: (token: string) => request<ExamSyllabusRead[]>("/admin/exam-syllabi", {}, token),
  create: (token: string, data: ExamSyllabusCreate) =>
    request<ExamSyllabusRead>(
      "/admin/exam-syllabi",
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
  update: (token: string, id: string, data: ExamSyllabusUpdate) =>
    request<ExamSyllabusRead>(
      `/admin/exam-syllabi/${id}`,
      { method: "PUT", body: JSON.stringify(data) },
      token
    ),
  delete: (token: string, id: string) =>
    request<void>(`/admin/exam-syllabi/${id}`, { method: "DELETE" }, token),
};

// ── Exam Frameworks (T-092, Platform Admin) ───────────────────────────────────

export const frameworksApi = {
  list: (token: string) => request<ExamFrameworkRead[]>("/exam-frameworks/", {}, token),
  create: (token: string, data: ExamFrameworkCreate) =>
    request<ExamFrameworkRead>(
      "/exam-frameworks/",
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
  update: (token: string, id: string, data: ExamFrameworkUpdate) =>
    request<ExamFrameworkRead>(
      `/exam-frameworks/${id}`,
      { method: "PUT", body: JSON.stringify(data) },
      token
    ),
  delete: (token: string, id: string) =>
    request<ExamFrameworkRead>(`/exam-frameworks/${id}`, { method: "DELETE" }, token),
  // T-093: kick off the Pattern-A AI research run for a DRAFT framework (202).
  triggerResearch: (token: string, id: string) =>
    request<FrameworkResearchJobRead>(`/exam-frameworks/${id}/research`, { method: "POST" }, token),
  // Latest research job for a framework (progress / result); 404 if none yet.
  latestResearch: (token: string, id: string) =>
    request<FrameworkResearchJobRead>(`/exam-frameworks/${id}/research`, {}, token),
  // T-094: read the plan pending approval (content + cited sources) for review.
  reviewPlan: (token: string, id: string) =>
    request<FrameworkStudyPlanRead>(`/exam-frameworks/${id}/plan`, {}, token),
  // T-094: approve the pending plan -> PUBLISHED (selectable by students).
  approve: (token: string, id: string) =>
    request<FrameworkStudyPlanRead>(`/exam-frameworks/${id}/approve`, { method: "POST" }, token),
  // T-094: reject the pending plan -> DRAFT with reviewer notes.
  reject: (token: string, id: string, data: FrameworkRejectRequest) =>
    request<FrameworkStudyPlanRead>(
      `/exam-frameworks/${id}/reject`,
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
  // T-095: re-run research on a PUBLISHED framework -> new version (202).
  refresh: (token: string, id: string) =>
    request<FrameworkResearchJobRead>(`/exam-frameworks/${id}/refresh`, { method: "POST" }, token),
  // T-095: deprecate a PUBLISHED framework (no new selections; existing grandfathered).
  deprecate: (token: string, id: string) =>
    request<ExamFrameworkRead>(`/exam-frameworks/${id}/deprecate`, { method: "POST" }, token),
  // T-095: full study-plan version history for a framework (newest first).
  listVersions: (token: string, id: string) =>
    request<FrameworkStudyPlanRead[]>(`/exam-frameworks/${id}/versions`, {}, token),
};

// ── Student exam frameworks (T-096) ────────────────────────────────────────────
// Both tenant types (school + independent students). Region + grade are supplied by
// the caller; selections pin to the current published version.
export const studentFrameworksApi = {
  available: (token: string, region: string, grade: number) =>
    request<AvailableFrameworkRead[]>(
      `/student/exam-frameworks/available?region=${encodeURIComponent(region)}&grade=${grade}`,
      {},
      token
    ),
  select: (token: string, frameworkId: string) =>
    request<StudentSelectionRead>(
      `/student/exam-frameworks/${frameworkId}/select`,
      { method: "POST" },
      token
    ),
  selections: (token: string) =>
    request<StudentSelectionRead[]>("/student/exam-frameworks/selections", {}, token),
  studyPlan: (token: string, selectionId: string) =>
    request<StudentStudyPlanRead>(
      `/student/exam-frameworks/selections/${selectionId}/study-plan`,
      {},
      token
    ),
  // T-095/T-096: opt in to the latest published version (never auto-switched).
  switchVersion: (token: string, selectionId: string) =>
    request<StudentSelectionRead>(
      `/student/exam-frameworks/selections/${selectionId}/switch`,
      { method: "POST" },
      token
    ),
  drop: (token: string, selectionId: string) =>
    request<StudentSelectionRead>(
      `/student/exam-frameworks/selections/${selectionId}`,
      { method: "DELETE" },
      token
    ),
};

// ── Districts ─────────────────────────────────────────────────────────────────

export interface District {
  id: string;
  name: string;
  region: string | null;
  language_preference: string | null;
  created_at: string;
}

export const districtsApi = {
  list: (token: string) => request<District[]>("/admin/districts/", {}, token),
  create: (token: string, data: DistrictCreate) =>
    request<District>(
      "/admin/districts/",
      {
        method: "POST",
        body: JSON.stringify(data),
        // Idempotency-Key (ARCH §5.9): a retried POST (double-click, network retry)
        // returns the cached district instead of creating a duplicate.
        headers: { "Idempotency-Key": crypto.randomUUID() },
      },
      token
    ),
  update: (token: string, id: string, data: DistrictUpdate) =>
    request<District>(
      `/admin/districts/${id}`,
      { method: "PUT", body: JSON.stringify(data) },
      token
    ),
  delete: (token: string, id: string) =>
    request<void>(`/admin/districts/${id}`, { method: "DELETE" }, token),
};

// ── Admin user invites (T-030) ────────────────────────────────────────────────

export interface UserInvite {
  id: string;
  email: string;
  display_name: string;
  invited_role: string;
  district_id: string | null;
  school_id: string | null;
  status: string;
  expires_at: string;
  resent_count: number;
  created_at: string;
}

export interface AdminUser {
  id: string;
  email: string;
  display_name: string;
  role: string;
  status: string;
  district_id: string | null;
  school_id: string | null;
  scoped_ids: string | null;
  created_at: string;
}

export const adminUsersApi = {
  list: (token: string) => request<AdminUser[]>("/admin/users/", {}, token),
  suspend: (token: string, userId: string) =>
    request<AdminUser>(`/admin/users/${userId}/suspend`, { method: "POST" }, token),
  reactivate: (token: string, userId: string) =>
    request<AdminUser>(`/admin/users/${userId}/reactivate`, { method: "POST" }, token),
  deactivate: (token: string, userId: string) =>
    request<AdminUser>(`/admin/users/${userId}/deactivate`, { method: "POST" }, token),
  invite: (token: string, data: AdminUserInviteCreate) =>
    request<UserInvite>(
      "/admin/users",
      {
        method: "POST",
        body: JSON.stringify(data),
        headers: { "Idempotency-Key": crypto.randomUUID() },
      },
      token
    ),
  resend: (token: string, inviteId: string) =>
    request<UserInvite>(`/admin/users/${inviteId}/resend`, { method: "POST" }, token),
};

// ── Schools (T-031) ─────────────────────────────────────────────────────────────

export interface School {
  id: string;
  district_id: string;
  name: string;
  created_at: string;
}

export const schoolsApi = {
  list: (token: string, districtId?: string) =>
    request<School[]>(
      districtId
        ? `/admin/schools/?district_id=${encodeURIComponent(districtId)}`
        : "/admin/schools/",
      {},
      token
    ),
  create: (token: string, data: SchoolCreate) =>
    request<School>(
      "/admin/schools/",
      {
        method: "POST",
        body: JSON.stringify(data),
        headers: { "Idempotency-Key": crypto.randomUUID() },
      },
      token
    ),
  update: (token: string, id: string, data: SchoolUpdate) =>
    request<School>(`/admin/schools/${id}`, { method: "PUT", body: JSON.stringify(data) }, token),
  delete: (token: string, id: string) =>
    request<void>(`/admin/schools/${id}`, { method: "DELETE" }, token),
};

// ── School Admin (T-032) ────────────────────────────────────────────────────────

export const schoolAdminApi = {
  getMySchool: (token: string) => request<School>("/school/admin/school", {}, token),
  listAuditLog: async (token: string) => {
    const res = await request<{ items: AuditEntry[] }>("/school/admin/audit-log/", {}, token);
    return res.items ?? [];
  },
};

// ── Personas ──────────────────────────────────────────────────────────────────

export const personasApi = {
  list: (token: string) => request<PersonaRead[]>("/admin/personas", {}, token),
  update: (token: string, id: string, data: PersonaUpdate) =>
    request<PersonaRead>(
      `/admin/personas/${id}`,
      { method: "PUT", body: JSON.stringify(data) },
      token
    ),
};

// ── Subscription Tiers ────────────────────────────────────────────────────────

export const subscriptionsApi = {
  list: (token: string) => request<SubscriptionTierRead[]>("/admin/subscription-tiers", {}, token),
  create: (token: string, data: SubscriptionTierCreate) =>
    request<SubscriptionTierRead>(
      "/admin/subscription-tiers",
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
  update: (token: string, id: string, data: SubscriptionTierUpdate) =>
    request<SubscriptionTierRead>(
      `/admin/subscription-tiers/${id}`,
      { method: "PUT", body: JSON.stringify(data) },
      token
    ),
  deprecate: (token: string, id: string) =>
    request<SubscriptionTierRead>(
      `/admin/subscription-tiers/${id}/deprecate`,
      { method: "POST" },
      token
    ),
  delete: (token: string, id: string) =>
    request<void>(`/admin/subscription-tiers/${id}`, { method: "DELETE" }, token),
  listScoped: (token: string) => request<SubscriptionTierRead[]>("/subscription-tiers", {}, token),
  getOwnState: (token: string) => request<SubscriptionStateRead>("/subscriptions/me", {}, token),
  attemptUpgrade: (token: string) =>
    request<import("./types").SubscriptionUpgradeRead>(
      "/subscriptions/upgrade",
      { method: "POST" },
      token
    ),
};

// ── Library ───────────────────────────────────────────────────────────────────

export const libraryApi = {
  list: async (token: string) => {
    const page = await request<import("./types").LibraryBookListResponse>(
      "/admin/library",
      {},
      token
    );
    return page.items;
  },
  upload: (token: string, params: LibraryUploadParams) => {
    const qs = new URLSearchParams();
    qs.set("title", params.title);
    if (params.content_type) qs.set("content_type", params.content_type);
    if (params.subject_tag) qs.set("subject_tag", params.subject_tag);
    if (params.grade_range_min != null) {
      qs.set("grade_range_min", String(params.grade_range_min));
    }
    if (params.grade_range_max != null) {
      qs.set("grade_range_max", String(params.grade_range_max));
    }
    if (params.language) qs.set("language", params.language);

    const formData = new FormData();
    formData.append("file", params.file);

    return requestFormData<LibraryUploadResponse>(
      `/admin/library?${qs.toString()}`,
      formData,
      token
    );
  },
  softDelete: (token: string, id: string) =>
    request<void>(`/admin/library/${id}`, { method: "DELETE" }, token),
};

// ── School library (teacher+) — T-055 ───────────────────────────────────────────

export interface SchoolLibraryUploadParams {
  file: File | Blob;
  fileName?: string;
  title: string;
  content_type?: string;
  language?: string;
  subject_id?: string | null;
  grade_level_ordinal?: number | null;
  visibility?: string;
}

export interface SchoolLibraryListParams {
  subject_id?: string;
  grade_level_ordinal?: number;
  language?: string;
  content_type?: string;
  title?: string;
  limit?: number;
  offset?: number;
}

export const schoolLibraryApi = {
  list: (token: string, params: SchoolLibraryListParams = {}) => {
    const qs = new URLSearchParams();
    if (params.subject_id) qs.set("subject_id", params.subject_id);
    if (params.grade_level_ordinal != null) {
      qs.set("grade_level_ordinal", String(params.grade_level_ordinal));
    }
    if (params.language) qs.set("language", params.language);
    if (params.content_type) qs.set("content_type", params.content_type);
    if (params.title) qs.set("title", params.title);
    if (params.limit != null) qs.set("limit", String(params.limit));
    if (params.offset != null) qs.set("offset", String(params.offset));
    const query = qs.toString();
    return request<import("./types").SchoolLibraryListResponse>(
      `/school/library${query ? `?${query}` : ""}`,
      {},
      token
    );
  },
  upload: (token: string, params: SchoolLibraryUploadParams) => {
    const qs = new URLSearchParams();
    qs.set("title", params.title);
    if (params.content_type) qs.set("content_type", params.content_type);
    if (params.language) qs.set("language", params.language);
    if (params.subject_id) qs.set("subject_id", params.subject_id);
    if (params.grade_level_ordinal != null) {
      qs.set("grade_level_ordinal", String(params.grade_level_ordinal));
    }
    if (params.visibility) qs.set("visibility", params.visibility);

    const formData = new FormData();
    const uploadName =
      params.fileName ?? (params.file instanceof File ? params.file.name : "upload.pdf");
    formData.append("file", params.file, uploadName);

    return requestFormData<import("./types").SchoolLibraryUploadResponse>(
      `/school/library?${qs.toString()}`,
      formData,
      token
    );
  },
  get: (token: string, itemId: string) =>
    request<import("./types").SchoolLibraryItemRead>(`/school/library/${itemId}`, {}, token),
  publish: (token: string, itemId: string) =>
    request<import("./types").SchoolLibraryItemRead>(
      `/school/library/${itemId}/publish`,
      { method: "POST" },
      token
    ),
  removeSelection: (token: string, itemId: string) =>
    request<import("./types").SchoolLibraryItemRead>(
      `/school/library/${itemId}/selection`,
      { method: "DELETE" },
      token
    ),
  deleteItem: (token: string, itemId: string) =>
    request<import("./types").SchoolLibraryItemRead>(
      `/school/library/${itemId}`,
      { method: "DELETE" },
      token
    ),
  retryIngestion: (token: string, itemId: string) =>
    request<import("./types").SchoolLibraryItemRead>(
      `/school/library/${itemId}/retry-ingestion`,
      { method: "POST" },
      token
    ),
};

// ── Audit Log ─────────────────────────────────────────────────────────────────

export interface AuditEntry {
  id: string;
  action: string;
  actor_id: string | null;
  target_type: string | null;
  target_id: string | null;
  metadata_json?: string | null;
  created_at: string;
}

export const auditApi = {
  list: async (token: string, params?: { actor?: string; action?: string }) => {
    const qs = params ? "?" + new URLSearchParams(params as Record<string, string>).toString() : "";
    const res = await request<{ items: AuditEntry[] }>(`/admin/audit-log${qs}`, {}, token);
    return res.items ?? [];
  },
};

// ── Notifications ─────────────────────────────────────────────────────────────

export const notificationsApi = {
  list: async (token: string): Promise<Notification[]> => {
    const res = await request<{
      items: Notification[];
      total: number;
      unread_count: number;
    }>("/notifications", {}, token);
    return res.items;
  },
  markRead: (token: string, id: string) =>
    request<void>(`/notifications/${id}/read`, { method: "POST" }, token),
};

// ── Bulk Import (Coordinator) ─────────────────────────────────────────────────

export interface BulkImportRowResult {
  row_number: number;
  status: "valid" | "invalid" | "enrolled" | "failed";
  errors: string[];
  data: Record<string, string> | null;
}

export interface BulkImportJob {
  id: string;
  school_id: string;
  imported_by_user_id: string;
  upload_id: string;
  total_rows: number;
  success_rows: number;
  failed_rows: number;
  status: string;
  rows: BulkImportRowResult[];
  created_at: string;
  completed_at: string | null;
}

async function uploadRequest<T>(path: string, formData: FormData, token: string): Promise<T> {
  void token; // T-245: cookie-based session now — see `request()`'s docstring
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    body: formData,
    credentials: "include",
  });

  if (!res.ok) {
    let errorJson: {
      error?: { code?: string; message?: string };
      code?: string;
      message?: string;
    } = {};
    try {
      errorJson = await res.json();
    } catch {
      // ignore
    }
    const err = errorJson.error ?? errorJson;
    throw new ApiError(
      res.status,
      err.code ?? "UNKNOWN_ERROR",
      err.message ?? `Request failed with status ${res.status}`
    );
  }

  const envelope = await res.json();
  return (envelope.data ?? envelope) as T;
}

export const bulkImportApi = {
  dryRun: (token: string, file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return uploadRequest<BulkImportJob>("/coordinator/bulk-imports/", formData, token);
  },
  get: (token: string, importId: string) =>
    request<BulkImportJob>(`/coordinator/bulk-imports/${importId}`, {}, token),
  commit: (token: string, importId: string) =>
    request<BulkImportJob>(
      `/coordinator/bulk-imports/${importId}/commit`,
      { method: "POST" },
      token
    ),
};

// ── Subjects (Coordinator) — T-041 ──────────────────────────────────────────────

export const subjectsApi = {
  list: (token: string, includeArchived = false) =>
    request<SubjectRead[]>(
      includeArchived ? "/subjects/?include_archived=true" : "/subjects/",
      {},
      token
    ),
  create: (token: string, data: SubjectCreate) =>
    request<SubjectRead>(
      "/subjects/",
      {
        method: "POST",
        body: JSON.stringify(data),
        // Idempotency-Key (ARCH §5.9): a retried POST (double-click, network retry)
        // returns the cached subject instead of creating a duplicate.
        headers: { "Idempotency-Key": crypto.randomUUID() },
      },
      token
    ),
  update: (token: string, id: string, data: SubjectUpdate) =>
    request<SubjectRead>(`/subjects/${id}`, { method: "PUT", body: JSON.stringify(data) }, token),
  archive: (token: string, id: string) =>
    request<SubjectRead>(`/subjects/${id}/archive`, { method: "POST" }, token),
};

// ── Teacher onboarding — T-053 ────────────────────────────────────────────────

export const teacherOnboardingApi = {
  getOnboarding: (token: string) =>
    request<TeacherOnboardingRead>("/teachers/me/onboarding", {}, token),
  completeProfile: (token: string, data: TeacherProfileComplete) =>
    request<TeacherOnboardingRead>(
      "/teachers/me/profile",
      { method: "PUT", body: JSON.stringify(data) },
      token
    ),
  listSubjectOptions: (token: string) =>
    request<SubjectRead[]>("/teachers/me/subject-options", {}, token),
  updateCapacity: (token: string, data: TeacherCapacityUpdate) =>
    request<TeacherCapacityUpdateRead>(
      "/teachers/me/capacity",
      { method: "PATCH", body: JSON.stringify(data) },
      token
    ),
};

export const lectureWizardApi = {
  listOfferings: (token: string) =>
    request<TeacherOfferingRead[]>("/teachers/me/offerings", {}, token),
  listCurricula: (token: string, gradeSubjectOfferingId: string) => {
    const qs = new URLSearchParams({
      grade_subject_offering_id: gradeSubjectOfferingId,
    });
    return request<WizardCurriculumRead[]>(
      `/teachers/me/lecture-wizard/curricula?${qs}`,
      {},
      token
    );
  },
  listTopics: (token: string, curriculumId: string, gradeSubjectOfferingId: string) => {
    const qs = new URLSearchParams({
      curriculum_id: curriculumId,
      grade_subject_offering_id: gradeSubjectOfferingId,
    });
    return request<WizardTopicsRead>(`/teachers/me/lecture-wizard/topics?${qs}`, {}, token);
  },
  listReferences: (token: string, gradeSubjectOfferingId: string, includeCrossGrade = false) => {
    const qs = new URLSearchParams({
      grade_subject_offering_id: gradeSubjectOfferingId,
      include_cross_grade: String(includeCrossGrade),
    });
    return request<WizardReferenceRead[]>(
      `/teachers/me/lecture-wizard/references?${qs}`,
      {},
      token
    );
  },
  getEstimate: (token: string, teachingMode: string, referenceCount: number) => {
    const qs = new URLSearchParams({
      teaching_mode: teachingMode,
      reference_count: String(referenceCount),
    });
    return request<WizardEstimateRead>(`/teachers/me/lecture-wizard/estimate?${qs}`, {}, token);
  },
  generate: (token: string, data: LectureGenerateRequest) =>
    request<LectureGenerateRead>(
      "/teachers/me/lecture-wizard/generate",
      {
        method: "POST",
        body: JSON.stringify(data),
      },
      token
    ),
  getDraft: (token: string) => request<LectureDraftRead>("/teachers/me/lecture-draft", {}, token),
  upsertDraft: (token: string, data: LectureDraftUpsert) =>
    request<LectureDraftRead>(
      "/teachers/me/lecture-draft",
      {
        method: "PUT",
        body: JSON.stringify(data),
      },
      token
    ),
  getParagraphs: (token: string, lectureId: string) =>
    request<LectureParagraphRead[]>(`/teachers/me/lectures/${lectureId}/paragraphs`, {}, token),
  listLinks: (token: string, lectureId: string) =>
    request<LectureLinkRead[]>(`/teachers/me/lectures/${lectureId}/links`, {}, token),
  createLink: (token: string, lectureId: string, data: LectureLinkCreate) =>
    request<LectureLinkRead>(
      `/teachers/me/lectures/${lectureId}/links`,
      {
        method: "POST",
        body: JSON.stringify(data),
        // Idempotency-Key (ARCH §5.9): a retried POST (double-click, network retry)
        // returns the cached link instead of creating a duplicate.
        headers: { "Idempotency-Key": crypto.randomUUID() },
      },
      token
    ),
  getAccessSettings: (token: string, lectureId: string) =>
    request<LectureAccessSettingsRead>(`/teachers/me/lectures/${lectureId}/access`, {}, token),
  setAccessSettings: (token: string, lectureId: string, data: LectureAccessSettingsUpdate) =>
    request<LectureAccessSettingsRead>(
      `/teachers/me/lectures/${lectureId}/access`,
      { method: "PUT", body: JSON.stringify(data) },
      token
    ),
  getRoster: (token: string, lectureId: string) =>
    request<LectureRosterRead>(`/teachers/me/lectures/${lectureId}/roster`, {}, token),
  getTeacherTips: (token: string, lectureId: string) =>
    request<LectureTeacherTipsRead>(`/teachers/me/lectures/${lectureId}/teacher-tips`, {}, token),
  getCurrentVersion: (token: string, lectureId: string) =>
    request<LectureVersionRead>(`/teachers/me/lectures/${lectureId}/versions/current`, {}, token),
  listVersions: (token: string, lectureId: string, page = 1, pageSize = 6) =>
    request<LectureVersionListResponse>(
      `/teachers/me/lectures/${lectureId}/versions?page=${page}&page_size=${pageSize}`,
      {},
      token
    ),
  saveVersion: (token: string, lectureId: string, data: LectureVersionSaveRequest) =>
    request<LectureVersionRead>(
      `/teachers/me/lectures/${lectureId}/versions`,
      {
        method: "POST",
        body: JSON.stringify(data),
        // Idempotency-Key (ARCH §5.9): a retried POST (network retry, double
        // click) returns the cached version instead of creating a duplicate.
        headers: { "Idempotency-Key": crypto.randomUUID() },
      },
      token
    ),
  publishLecture: (token: string, lectureId: string) =>
    request<LecturePublishRead>(
      `/teachers/me/lectures/${lectureId}/publish`,
      { method: "POST" },
      token
    ),
  transcribeVoice: (token: string, lectureId: string, audio: Blob, language?: string) => {
    const qs = language ? `?${new URLSearchParams({ language }).toString()}` : "";
    const formData = new FormData();
    formData.append("audio", audio, "clip.webm");
    return requestFormData<VoiceTranscribeRead>(
      `/teachers/me/lectures/${lectureId}/voice-transcribe${qs}`,
      formData,
      token
    );
  },
  uploadImage: async (token: string, lectureId: string, image: File | Blob) => {
    const formData = new FormData();
    formData.append("image", image, image instanceof File ? image.name : "image.png");
    const result = await requestFormData<LectureImageUploadRead>(
      `/teachers/me/lectures/${lectureId}/images`,
      formData,
      token
    );
    return { ...result, image_url: toAbsoluteApiUrl(result.image_url) };
  },
  getDiagramSuggestions: (token: string, lectureId: string) =>
    request<DiagramSuggestionsRead>(
      `/teachers/me/lectures/${lectureId}/diagram-suggestions`,
      {},
      token
    ),
  acceptDiagramSuggestion: async (
    token: string,
    lectureId: string,
    data: DiagramSuggestionAccept
  ) => {
    const result = await request<LectureImageUploadRead>(
      `/teachers/me/lectures/${lectureId}/diagram-suggestions/accept`,
      { method: "POST", body: JSON.stringify(data) },
      token
    );
    return { ...result, image_url: toAbsoluteApiUrl(result.image_url) };
  },
  startEditSession: (token: string, lectureId: string) =>
    request<EditSessionRead>(
      "/teachers/me/edit-sessions",
      {
        method: "POST",
        body: JSON.stringify({ lecture_id: lectureId }),
        // Idempotency-Key (ARCH §5.9): this POST creates a resource.
        headers: { "Idempotency-Key": crypto.randomUUID() },
      },
      token
    ),
  heartbeatEditSession: (token: string, editSessionId: string, data: EditSessionHeartbeatRequest) =>
    request<EditSessionRead>(
      `/teachers/me/edit-sessions/${editSessionId}/heartbeat`,
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
  endEditSession: (token: string, editSessionId: string, data: EditSessionHeartbeatRequest) =>
    request<EditSessionRead>(
      `/teachers/me/edit-sessions/${editSessionId}/end`,
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
};

// ── Independent teacher lecture wizard (T-125) ──────────────────────────────
// Stripped variant: no offerings/curricula/topics (no Grade-Subject concept).

export const independentLectureWizardApi = {
  listReferences: (token: string) =>
    request<IndependentWizardReferenceRead[]>(
      "/independent/teachers/me/lecture-wizard/references",
      {},
      token
    ),
  getDraft: (token: string) =>
    request<LectureDraftRead>("/independent/teachers/me/lecture-draft", {}, token),
  upsertDraft: (token: string, data: LectureDraftUpsert) =>
    request<LectureDraftRead>(
      "/independent/teachers/me/lecture-draft",
      { method: "PUT", body: JSON.stringify(data) },
      token
    ),
  getEstimate: (token: string, teachingMode: string, referenceCount: number) => {
    const qs = new URLSearchParams({
      teaching_mode: teachingMode,
      reference_count: String(referenceCount),
    });
    return request<WizardEstimateRead>(
      `/independent/teachers/me/lecture-wizard/estimate?${qs}`,
      {},
      token
    );
  },
  generate: (token: string, data: IndependentLectureGenerateRequest) =>
    request<LectureGenerateRead>(
      "/independent/teachers/me/lecture-wizard/generate",
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
  getLecture: (token: string, lectureId: string) =>
    request<IndependentLectureRead>(`/independent/teachers/me/lectures/${lectureId}`, {}, token),
  getParagraphs: (token: string, lectureId: string) =>
    request<LectureParagraphRead[]>(
      `/independent/teachers/me/lectures/${lectureId}/paragraphs`,
      {},
      token
    ),
  getCurrentVersion: (token: string, lectureId: string) =>
    request<LectureVersionRead>(
      `/independent/teachers/me/lectures/${lectureId}/versions/current`,
      {},
      token
    ),
  listVersions: (token: string, lectureId: string, page = 1, pageSize = 6) =>
    request<LectureVersionListResponse>(
      `/independent/teachers/me/lectures/${lectureId}/versions?page=${page}&page_size=${pageSize}`,
      {},
      token
    ),
  saveVersion: (token: string, lectureId: string, data: LectureVersionSaveRequest) =>
    request<LectureVersionRead>(
      `/independent/teachers/me/lectures/${lectureId}/versions`,
      {
        method: "POST",
        body: JSON.stringify(data),
        headers: { "Idempotency-Key": crypto.randomUUID() },
      },
      token
    ),
  transcribeVoice: (token: string, lectureId: string, audio: Blob, language?: string) => {
    const qs = language ? `?${new URLSearchParams({ language }).toString()}` : "";
    const formData = new FormData();
    formData.append("audio", audio, "clip.webm");
    return requestFormData<VoiceTranscribeRead>(
      `/independent/teachers/me/lectures/${lectureId}/voice-transcribe${qs}`,
      formData,
      token
    );
  },
  uploadImage: async (token: string, lectureId: string, image: File | Blob) => {
    const formData = new FormData();
    formData.append("image", image, image instanceof File ? image.name : "image.png");
    const result = await requestFormData<LectureImageUploadRead>(
      `/independent/teachers/me/lectures/${lectureId}/images`,
      formData,
      token
    );
    return { ...result, image_url: toAbsoluteApiUrl(result.image_url) };
  },
  startEditSession: (token: string, lectureId: string) =>
    request<EditSessionRead>(
      "/independent/teachers/me/edit-sessions",
      {
        method: "POST",
        body: JSON.stringify({ lecture_id: lectureId }),
        headers: { "Idempotency-Key": crypto.randomUUID() },
      },
      token
    ),
  heartbeatEditSession: (token: string, editSessionId: string, data: EditSessionHeartbeatRequest) =>
    request<EditSessionRead>(
      `/independent/teachers/me/edit-sessions/${editSessionId}/heartbeat`,
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
  endEditSession: (token: string, editSessionId: string, data: EditSessionHeartbeatRequest) =>
    request<EditSessionRead>(
      `/independent/teachers/me/edit-sessions/${editSessionId}/end`,
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
};

// T-138 (#36) — Teaching Innovation Record. Teacher-scoped, not lecture-scoped
// (unlike lectureWizardApi above), so its own small api object.
export const teacherCoachingApi = {
  listSuggestions: (token: string) =>
    request<CoachingSuggestionRead[]>("/teachers/me/coaching", {}, token),
  respondToSuggestion: (token: string, memoryId: string, data: CoachingResponseRequest) =>
    request<CoachingSuggestionRead>(
      `/teachers/me/coaching/${memoryId}/respond`,
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
};

export const independentTeacherCoachingApi = {
  listSuggestions: (token: string) =>
    request<CoachingSuggestionRead[]>("/independent/teachers/me/coaching", {}, token),
  respondToSuggestion: (token: string, memoryId: string, data: CoachingResponseRequest) =>
    request<CoachingSuggestionRead>(
      `/independent/teachers/me/coaching/${memoryId}/respond`,
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
};

export const teacherBenchmarksApi = {
  list: (token: string) => request<TeacherBenchmarkRead[]>("/teachers/me/benchmarks", {}, token),
  setOptOut: (token: string, data: BenchmarkOptOutRequest) =>
    request<{ rows_changed: number }>(
      "/teachers/me/benchmarks/opt-out",
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
};

export interface AdminTeacherMetricsFilters {
  subject_id?: string;
  grade_range?: string;
  school_id?: string;
}

function _adminMetricsQuery(filters: AdminTeacherMetricsFilters): string {
  const qs = new URLSearchParams();
  if (filters.subject_id) qs.set("subject_id", filters.subject_id);
  if (filters.grade_range) qs.set("grade_range", filters.grade_range);
  if (filters.school_id) qs.set("school_id", filters.school_id);
  const s = qs.toString();
  return s ? `?${s}` : "";
}

export const adminMetricsApi = {
  listTeacherMetrics: (token: string, filters: AdminTeacherMetricsFilters = {}) =>
    request<TeacherMetricsRead[]>(
      `/admin/teacher-metrics${_adminMetricsQuery(filters)}`,
      {},
      token
    ),
  exportTeacherMetricsCsv: (token: string, filters: AdminTeacherMetricsFilters = {}) =>
    downloadRequest(`/admin/teacher-metrics/export${_adminMetricsQuery(filters)}`, token),
};

export const studentOnboardingApi = {
  getOnboarding: (token: string) =>
    request<SchoolStudentOnboardingRead>("/students/me/onboarding", {}, token),
  completeProfileBasic: (token: string, data: StudentProfileBasicComplete) =>
    request<SchoolStudentOnboardingRead>(
      "/students/me/onboarding/profile-basic",
      { method: "PUT", body: JSON.stringify(data) },
      token
    ),
  selectModes: (token: string, data: StudentModeSelect) =>
    request<SchoolStudentOnboardingRead>(
      "/students/me/onboarding/modes",
      { method: "PUT", body: JSON.stringify(data) },
      token
    ),
  dismissBanner: (token: string) =>
    request<SchoolStudentOnboardingRead>(
      "/students/me/onboarding/dismiss-banner",
      { method: "POST", body: JSON.stringify({ dismissed: true }) },
      token
    ),
  setExamDate: (token: string, exam_date: string) =>
    request<SchoolStudentOnboardingRead>(
      "/students/me/onboarding/exam-date",
      { method: "PUT", body: JSON.stringify({ exam_date }) },
      token
    ),
};

export const studentModeApi = {
  getMode: (token: string) => request<StudentModeRead>("/students/me/mode", {}, token),
  setMode: (token: string, data: StudentModeUpdate) =>
    request<StudentModeRead>(
      "/students/me/mode",
      { method: "PUT", body: JSON.stringify(data) },
      token
    ),
};

/** Self-study entry + session + due flashcards + daily goal (T-209 / T-210 / T-211). */
export const selfStudyApi = {
  getEntry: (token: string) => request<SelfStudyEntryRead>("/self-study/me/entry", {}, token),
  patchState: (token: string, data: SelfStudyStateUpdate) =>
    request<SelfStudyEntryRead>(
      "/self-study/me/state",
      { method: "PATCH", body: JSON.stringify(data) },
      token
    ),
  startSession: (token: string, data: SelfStudySessionStart = {}) =>
    request<SelfStudySessionRead>(
      "/self-study/me/sessions",
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
  endSession: (token: string, sessionId: string) =>
    request<SelfStudySessionRead>(
      `/self-study/me/sessions/${sessionId}/end`,
      { method: "POST", body: JSON.stringify({}) },
      token
    ),
  createSessionQuestion: (token: string, sessionId: string, data: SelfStudyQuestionCreate) =>
    request<SelfStudyQuestionRead>(
      `/self-study/me/sessions/${sessionId}/questions`,
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
  listDueFlashcards: (token: string) =>
    request<DueFlashcardsListRead>("/self-study/me/due-flashcards", {}, token),
  getTodayGoal: (token: string) =>
    request<SelfStudyGoalTodayRead>("/self-study/me/goal", {}, token),
  setGoal: (token: string, data: SelfStudyGoalSet) =>
    request<SelfStudyGoalRead>(
      "/self-study/me/goal",
      { method: "PUT", body: JSON.stringify(data) },
      token
    ),
  respondGoalAchievement: (token: string, data: SelfStudyGoalAchieve) =>
    request<SelfStudyGoalRead>(
      "/self-study/me/goal/achievement",
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
  listMaterials: (token: string) =>
    request<SelfStudyMaterialListRead>("/self-study/me/materials", {}, token),
  uploadMaterial: (
    token: string,
    args: {
      file: Blob;
      filename: string;
      source_type: "pdf" | "camera" | "gallery";
      disposition: "instant_answer" | "add_to_library";
      title?: string;
    }
  ) => {
    const formData = new FormData();
    formData.append("file", args.file, args.filename);
    formData.append("source_type", args.source_type);
    formData.append("disposition", args.disposition);
    formData.append("title", args.title ?? args.filename);
    return requestFormData<SelfStudyMaterialUploadResult>(
      "/self-study/me/materials/upload",
      formData,
      token
    );
  },
  typedMaterial: (token: string, data: SelfStudyMaterialTypedCreate) =>
    request<SelfStudyMaterialUploadResult>(
      "/self-study/me/materials/typed",
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
  categoriseMaterial: (token: string, materialId: string, book_type: SelfStudyBookType) =>
    request<SelfStudyMaterialRead>(
      `/self-study/me/materials/${materialId}/book-type`,
      { method: "PATCH", body: JSON.stringify({ book_type }) },
      token
    ),
  prepBookGate: (token: string) =>
    request<PrepBookGateRead>("/self-study/me/plans/gate", {}, token),
  planConversationState: (token: string) =>
    request<StudyPlanConversationRead>("/self-study/me/plans/conversation", {}, token),
  planConversationAnswer: (token: string, data: StudyPlanConversationAnswer) =>
    request<StudyPlanConversationRead>(
      "/self-study/me/plans/conversation",
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
  generatePlan: (token: string) =>
    request<StudyPlanRead>("/self-study/me/plans/generate", { method: "POST", body: "{}" }, token),
  getActivePlan: (token: string) =>
    request<StudyPlanActiveRead>("/self-study/me/plans/active", {}, token),
  refinePlan: (token: string, planId: string, data: StudyPlanRefineRequest) =>
    request<StudyPlanRead>(
      `/self-study/me/plans/${planId}/refine`,
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
  googleCalendarConfig: (token: string) =>
    request<GoogleCalendarConfigRead>("/self-study/me/calendar/google-config", {}, token),
  downloadPlanIcs: async (token: string, planId: string): Promise<void> => {
    void token;
    const res = await fetch(`${API_BASE}/self-study/me/plans/${planId}/calendar.ics`, {
      credentials: "include",
    });
    if (!res.ok) {
      throw new ApiError(res.status, "ICS_EXPORT_FAILED", `ICS export failed (${res.status})`);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `study-plan-${planId}.ics`;
    a.click();
    URL.revokeObjectURL(url);
  },
  getReminderPreferences: (token: string) =>
    request<ReminderPreferencesRead>("/self-study/me/reminder-preferences", {}, token),
  putReminderPreferences: (token: string, data: ReminderPreferencesUpdate) =>
    request<ReminderPreferencesRead>(
      "/self-study/me/reminder-preferences",
      { method: "PUT", body: JSON.stringify(data) },
      token
    ),
  checkAdherence: (token: string, planId: string) =>
    request<AdherenceSummaryRead>(
      `/self-study/me/plans/${planId}/adherence/check`,
      { method: "POST", body: "{}" },
      token
    ),
};

/** #72 teacher-activity share (T-162) — default share; independent students 404. */
export const studentPrivacyApi = {
  getTeacherShare: (token: string) =>
    request<TeacherActivityShareRead>("/students/me/privacy/teacher-share", {}, token),
  setTeacherShare: (token: string, teacher_activity_share: TeacherActivityShare) =>
    request<TeacherActivityShareRead>(
      "/students/me/privacy/teacher-share",
      {
        method: "PATCH",
        body: JSON.stringify({ teacher_activity_share }),
      },
      token
    ),
};

/** Student hybrid-widget STT (T-155) — faster-whisper via infrastructure.voice. */
export const studentVoiceApi = {
  transcribe: (token: string, audio: Blob, language?: string) => {
    const qs = language ? `?${new URLSearchParams({ language }).toString()}` : "";
    const formData = new FormData();
    formData.append("audio", audio, "clip.webm");
    return requestFormData<VoiceTranscribeRead>(
      `/students/me/voice/transcribe${qs}`,
      formData,
      token
    );
  },
};

export const diagnosticsApi = {
  start: (token: string, data: DiagnosticStartRequest) =>
    request<DiagnosticRead>(
      "/students/me/diagnostics/start",
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
  get: (token: string, diagnosticId: string) =>
    request<DiagnosticRead>(`/students/me/diagnostics/${diagnosticId}`, {}, token),
  saveAnswers: (token: string, diagnosticId: string, data: DiagnosticSaveAnswers) =>
    request<DiagnosticRead>(
      `/students/me/diagnostics/${diagnosticId}/answers`,
      { method: "PUT", body: JSON.stringify(data) },
      token
    ),
  complete: (token: string, diagnosticId: string) =>
    request<DiagnosticResultRead>(
      `/students/me/diagnostics/${diagnosticId}/complete`,
      { method: "POST" },
      token
    ),
  finalizeTimeout: (token: string, diagnosticId: string) =>
    request<DiagnosticResultRead>(
      `/students/me/diagnostics/${diagnosticId}/finalize-timeout`,
      { method: "POST" },
      token
    ),
};

/** Student quiz dashboard + attempt (T-145 / T-146). */
export const studentQuizzesApi = {
  list: (token: string) => request<StudentQuizCardRead[]>("/students/me/quizzes", {}, token),
  get: (token: string, assignmentId: string) =>
    request<StudentQuizDetailRead>(`/students/me/quizzes/${assignmentId}`, {}, token),
  submit: (token: string, assignmentId: string, answers: Record<string, string>) =>
    request<QuizAttemptResultRead>(
      `/students/me/quizzes/${assignmentId}/submit`,
      {
        method: "POST",
        body: JSON.stringify({ answers }),
        headers: { "Idempotency-Key": crypto.randomUUID() },
      },
      token
    ),
};

/** Student lecture viewer + sessions + TTS (T-151–T-154). Types from schema.d.ts (A-002). */
export const studentLecturesApi = {
  list: (token: string) => request<StudentLectureCardRead[]>("/students/me/lectures", {}, token),
  openViewer: (token: string, lectureId: string, mode: "text" | "voice" = "text") =>
    request<StudentLectureViewerRead>(
      `/students/me/lectures/${lectureId}/open`,
      {
        method: "POST",
        body: JSON.stringify({ mode }),
      },
      token
    ),
  touchSession: (token: string, sessionId: string) =>
    request<LectureSessionRead>(
      `/students/me/lectures/sessions/${sessionId}/activity`,
      { method: "POST" },
      token
    ),
  setMode: (token: string, sessionId: string, mode: "text" | "voice") =>
    request<LectureSessionRead>(
      `/students/me/lectures/sessions/${sessionId}/mode`,
      {
        method: "PATCH",
        body: JSON.stringify({ mode }),
      },
      token
    ),
  endSession: (token: string, sessionId: string) =>
    request<LectureSessionRead>(
      `/students/me/lectures/sessions/${sessionId}/end`,
      { method: "POST" },
      token
    ),
  requestAudio: (token: string, lectureId: string, language: "en" | "ur" | "sd" | "ps" = "en") =>
    request<LectureAudioCacheRead>(
      `/students/me/lectures/${lectureId}/audio`,
      {
        method: "POST",
        body: JSON.stringify({ language }),
      },
      token
    ),
  getAudio: (token: string, lectureId: string, language: "en" | "ur" | "sd" | "ps" = "en") =>
    request<LectureAudioCacheRead>(
      `/students/me/lectures/${lectureId}/audio/${language}`,
      {},
      token
    ),
  downloadAudioPath: (lectureId: string, language: "en" | "ur" | "sd" | "ps" = "en") =>
    `/api/v1/students/me/lectures/${lectureId}/audio/${language}/download`,
};

/** Student lecture Q&A (T-156 / T-158 / T-160). Types from schema.d.ts (A-002). */
export const studentQuestionsApi = {
  ask: (
    token: string,
    lectureId: string,
    sessionId: string,
    body: StudentQuestionCreateRequest,
    idempotencyKey?: string
  ) =>
    request<StudentQuestionRead>(
      `/students/me/lectures/${lectureId}/sessions/${sessionId}/questions`,
      {
        method: "POST",
        body: JSON.stringify(body),
        headers: idempotencyKey ? { "Idempotency-Key": idempotencyKey } : undefined,
      },
      token
    ),
  list: (token: string, lectureId: string) =>
    request<StudentQuestionRead[]>(`/students/me/lectures/${lectureId}/questions`, {}, token),
  followUp: (
    token: string,
    lectureId: string,
    questionId: string,
    content: string,
    idempotencyKey?: string,
    /** MinIO storage keys from studentQuestionImagesApi.upload (T-169). Max 3. */
    attachedImages?: string[]
  ) => {
    const body: StudentQuestionFollowUpRequest = {
      content,
      ...(attachedImages && attachedImages.length > 0 ? { attached_images: attachedImages } : {}),
    };
    return request<StudentQuestionRead>(
      `/students/me/lectures/${lectureId}/questions/${questionId}/turns`,
      {
        method: "POST",
        body: JSON.stringify(body),
        headers: idempotencyKey ? { "Idempotency-Key": idempotencyKey } : undefined,
      },
      token
    );
  },
  getAnswer: (token: string, lectureId: string, questionId: string) =>
    request<StudentQuestionAnswerRead>(
      `/students/me/lectures/${lectureId}/questions/${questionId}/answer`,
      {},
      token
    ),
  streamAnswerUrl: (lectureId: string, questionId: string) =>
    `${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1"}/students/me/lectures/${lectureId}/questions/${questionId}/answer/stream`,
};

/** Persisted lecture highlights + yellow marks (T-185) and My Highlights (T-188). */
export const studentHighlightsApi = {
  listForLecture: (token: string, lectureId: string) =>
    request<StudentHighlightRead[]>(`/students/me/lectures/${lectureId}/highlights`, {}, token),
  listMine: (token: string, page = 1, pageSize = 20) =>
    request<MyHighlightsPage>(
      `/students/me/highlights?${new URLSearchParams({
        page: String(page),
        page_size: String(pageSize),
      }).toString()}`,
      {},
      token
    ),
  updateFlashcardBack: (token: string, flashcardId: string, body: FlashcardBackUpdate) =>
    request<PairedFlashcardRead>(
      `/students/me/flashcards/${flashcardId}`,
      { method: "PATCH", body: JSON.stringify(body) },
      token
    ),
  deleteHighlight: (token: string, highlightId: string) =>
    request<DeletedResponse>(`/students/me/highlights/${highlightId}`, { method: "DELETE" }, token),
};

/** Optional lecture rating (student) + anonymous summary (teacher/staff) — T-192. */
export const lectureRatingApi = {
  getMine: (token: string, lectureId: string) =>
    request<MyLectureRatingRead>(`/students/me/lectures/${lectureId}/rating`, {}, token),
  submit: (token: string, lectureId: string, body: LectureRatingSubmit) =>
    request<MyLectureRatingRead>(
      `/students/me/lectures/${lectureId}/rating`,
      { method: "PUT", body: JSON.stringify(body) },
      token
    ),
  summary: (token: string, lectureId: string) =>
    request<LectureRatingSummaryRead>(`/lectures/${lectureId}/rating-summary`, {}, token),
};

/** Concept enrichment + mini-sim state (T-190 / T-191). concept_id may contain "/". */
export const conceptEnrichmentApi = {
  listConcepts: (token: string, lectureId: string) =>
    request<LectureConceptRead[]>(`/students/me/lectures/${lectureId}/concepts`, {}, token),
  getEnrichment: (token: string, lectureId: string, conceptId: string) =>
    request<ConceptEnrichmentRead>(
      `/students/me/lectures/${lectureId}/enrichment?${new URLSearchParams({
        concept_id: conceptId,
      }).toString()}`,
      {},
      token
    ),
  getSimulation: (token: string, lectureId: string, conceptId: string) =>
    request<SimulationProgressRead>(
      `/students/me/lectures/${lectureId}/simulation?${new URLSearchParams({
        concept_id: conceptId,
      }).toString()}`,
      {},
      token
    ),
  saveSimulation: (
    token: string,
    lectureId: string,
    conceptId: string,
    body: SimulationStateUpdate
  ) =>
    request<SimulationProgressRead>(
      `/students/me/lectures/${lectureId}/simulation?${new URLSearchParams({
        concept_id: conceptId,
      }).toString()}`,
      { method: "PUT", body: JSON.stringify(body) },
      token
    ),
};

/**
 * Student question-image uploads (T-166/T-167). Backs the HybridInputWidget's
 * `allowImages` path on the lecture Q&A surfaces — POSTs multipart to the
 * `student_question_image` upload profile, returns a MinIO storage key that
 * gets threaded into `studentQuestionsApi.ask`/`followUp` as `attached_images`.
 */
export const studentQuestionImagesApi = {
  upload: (token: string, image: File | Blob, alreadyAttached = 0) => {
    const formData = new FormData();
    formData.append("image", image, image instanceof File ? image.name : "image.jpg");
    const qs =
      alreadyAttached > 0
        ? `?${new URLSearchParams({ already_attached: String(alreadyAttached) }).toString()}`
        : "";
    return requestFormData<StudentQuestionImageUploadRead>(
      `/students/me/question-images${qs}`,
      formData,
      token
    );
  },
};

/** Teacher quiz results + aggregates (T-147). */
export const teacherQuizResultsApi = {
  listResults: (token: string, lectureId: string) =>
    request<TeacherStudentQuizResultRead[]>(
      `/teachers/me/lectures/${lectureId}/quiz-results`,
      {},
      token
    ),
  getAggregate: (token: string, lectureId: string) =>
    request<QuizOfferingAggregateRead>(
      `/teachers/me/lectures/${lectureId}/quiz-aggregate`,
      {},
      token
    ),
};

export interface DataRightsRequestRead {
  id: string;
  request_type: "export" | "deletion";
  status: string;
  requested_at: string;
  ready_at?: string | null;
  expires_at?: string | null;
  deletion_scheduled_at?: string | null;
  completed_at?: string | null;
  cancelled_at?: string | null;
  download_available: boolean;
}

export interface DataRightsStatusRead {
  export_request?: DataRightsRequestRead | null;
  deletion_request?: DataRightsRequestRead | null;
  export_policy_message: string;
  deletion_policy_message: string;
}

async function downloadRequest(path: string, token: string): Promise<Blob> {
  void token; // T-245: cookie-based session now — see `request()`'s docstring
  const res = await fetch(`${API_BASE}${path}`, { credentials: "include" });
  if (!res.ok) {
    let message = `Request failed with status ${res.status}`;
    try {
      const body = (await res.json()) as { error?: { message?: string } };
      if (body.error?.message) message = body.error.message;
    } catch {
      // ignore parse errors
    }
    throw new Error(message);
  }
  return res.blob();
}

export const dataRightsApi = {
  getStudentStatus: (token: string) =>
    request<DataRightsStatusRead>("/students/me/data-rights", {}, token),
  requestStudentExport: (token: string) =>
    request<DataRightsRequestRead>("/students/me/data-rights/export", { method: "POST" }, token),
  downloadStudentExport: (token: string, requestId: string) =>
    downloadRequest(`/students/me/data-rights/export/${requestId}/download`, token),
  requestStudentDeletion: (token: string, confirm: boolean) =>
    request<DataRightsRequestRead>(
      "/students/me/data-rights/deletion",
      { method: "POST", body: JSON.stringify({ confirm }) },
      token
    ),
  cancelStudentDeletion: (token: string, requestId: string) =>
    request<DataRightsRequestRead>(
      `/students/me/data-rights/deletion/${requestId}/cancel`,
      { method: "POST" },
      token
    ),
  getParentStatus: (token: string) =>
    request<DataRightsStatusRead>("/parents/me/data-rights", {}, token),
  requestParentExport: (token: string) =>
    request<DataRightsRequestRead>("/parents/me/data-rights/export", { method: "POST" }, token),
  downloadParentExport: (token: string, requestId: string) =>
    downloadRequest(`/parents/me/data-rights/export/${requestId}/download`, token),
  requestParentDeletion: (token: string, confirm: boolean) =>
    request<DataRightsRequestRead>(
      "/parents/me/data-rights/deletion",
      { method: "POST", body: JSON.stringify({ confirm }) },
      token
    ),
  cancelParentDeletion: (token: string, requestId: string) =>
    request<DataRightsRequestRead>(
      `/parents/me/data-rights/deletion/${requestId}/cancel`,
      { method: "POST" },
      token
    ),
};

// ── Academic Sessions (Coordinator) — T-042 ─────────────────────────────────────

export const academicSessionsApi = {
  list: (token: string) => request<AcademicSessionRead[]>("/academic-sessions/", {}, token),
  getActive: (token: string) => request<ActiveSessionRead>("/academic-sessions/active", {}, token),
  create: (token: string, data: AcademicSessionCreate) =>
    request<AcademicSessionRead>(
      "/academic-sessions/",
      {
        method: "POST",
        body: JSON.stringify(data),
        headers: { "Idempotency-Key": crypto.randomUUID() },
      },
      token
    ),
  activate: (token: string, id: string) =>
    request<AcademicSessionRead>(`/academic-sessions/${id}/activate`, { method: "POST" }, token),
};

// ── Grades (Coordinator) — T-043 ────────────────────────────────────────────────

export const gradesApi = {
  list: (token: string, includeArchived = false) =>
    request<GradeRead[]>(
      includeArchived ? "/grades/?include_archived=true" : "/grades/",
      {},
      token
    ),
  create: (token: string, data: GradeCreate) =>
    request<GradeRead>(
      "/grades/",
      {
        method: "POST",
        body: JSON.stringify(data),
        headers: { "Idempotency-Key": crypto.randomUUID() },
      },
      token
    ),
  get: (token: string, id: string) => request<GradeRead>(`/grades/${id}`, {}, token),
  archive: (token: string, id: string) =>
    request<GradeRead>(`/grades/${id}/archive`, { method: "POST" }, token),
};

// ── Sections (Coordinator) — T-044 ──────────────────────────────────────────────

export const sectionsApi = {
  list: (token: string, gradeId: string) =>
    request<SectionRead[]>(`/grades/${gradeId}/sections/`, {}, token),
  create: (token: string, gradeId: string, data: SectionCreate) =>
    request<SectionRead>(
      `/grades/${gradeId}/sections/`,
      {
        method: "POST",
        body: JSON.stringify(data),
        headers: { "Idempotency-Key": crypto.randomUUID() },
      },
      token
    ),
  archive: (token: string, gradeId: string, sectionId: string) =>
    request<SectionRead>(
      `/grades/${gradeId}/sections/${sectionId}/archive`,
      { method: "POST" },
      token
    ),
};

// ── Offerings (Coordinator) — T-045/T-046 ───────────────────────────────────────

export const offeringsApi = {
  list: (token: string, gradeId: string) =>
    request<OfferingRead[]>(`/grades/${gradeId}/offerings/`, {}, token),
  create: (token: string, gradeId: string, data: OfferingCreate) =>
    request<OfferingRead>(
      `/grades/${gradeId}/offerings/`,
      {
        method: "POST",
        body: JSON.stringify(data),
        headers: { "Idempotency-Key": crypto.randomUUID() },
      },
      token
    ),
  archive: (token: string, gradeId: string, offeringId: string) =>
    request<OfferingRead>(
      `/grades/${gradeId}/offerings/${offeringId}/archive`,
      { method: "POST" },
      token
    ),
  eligibleTeachers: (token: string, gradeId: string) =>
    request<EligibleTeacherRead[]>(`/grades/${gradeId}/offerings/eligible-teachers`, {}, token),
  assign: (
    token: string,
    gradeId: string,
    offeringId: string,
    data: OfferingAssign,
    ifMatch: string
  ) =>
    request<OfferingRead>(
      `/grades/${gradeId}/offerings/${offeringId}/assign`,
      { method: "POST", body: JSON.stringify(data), headers: { "If-Match": ifMatch } },
      token
    ),
  unassign: (token: string, gradeId: string, offeringId: string, ifMatch: string) =>
    request<OfferingRead>(
      `/grades/${gradeId}/offerings/${offeringId}/unassign`,
      { method: "POST", headers: { "If-Match": ifMatch } },
      token
    ),
};

// ── Student enrollments (Coordinator) — T-077 ─────────────────────────────────

export const studentEnrollmentsApi = {
  enroll: (token: string, gradeId: string, data: StudentEnrollmentCreate) =>
    request<StudentEnrollmentRead>(
      `/grades/${gradeId}/enrollments/`,
      {
        method: "POST",
        body: JSON.stringify(data),
        headers: { "Idempotency-Key": crypto.randomUUID() },
      },
      token
    ),
};

// ── Grade promotion (Coordinator initiate) — T-251 ─────────────────────────────

export const promotionsApi = {
  listRoster: (token: string, gradeId: string) =>
    request<PromotionRosterStudentRead[]>(`/grades/${gradeId}/promotion-roster`, {}, token),
  create: (token: string, gradeId: string, data: GradePromotionRequestCreate) =>
    request<GradePromotionRequestRead>(
      `/grades/${gradeId}/promotion-requests`,
      {
        method: "POST",
        body: JSON.stringify(data),
        headers: { "Idempotency-Key": crypto.randomUUID() },
      },
      token
    ),
  get: (token: string, requestId: string) =>
    request<GradePromotionRequestRead>(`/promotion-requests/${requestId}`, {}, token),
  list: (token: string, status = "pending_approval") =>
    request<GradePromotionRequestRead[]>(
      `/promotion-requests?status=${encodeURIComponent(status)}`,
      {},
      token
    ),
  approve: (token: string, requestId: string) =>
    request<GradePromotionRequestRead>(
      `/promotion-requests/${requestId}/approve`,
      { method: "POST" },
      token
    ),
  reject: (token: string, requestId: string, data: GradePromotionRejectRequest) =>
    request<GradePromotionRequestRead>(
      `/promotion-requests/${requestId}/reject`,
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
};

// ── Graduation (Coordinator / School Admin / student early-migrate) — T-256 ──

export const graduationApi = {
  listRequests: (token: string) =>
    request<GraduationRequestRead[]>(`/graduation/requests`, {}, token),
  createRequest: (token: string, data: GraduationRequestCreate) =>
    request<GraduationRequestRead>(
      `/graduation/requests`,
      {
        method: "POST",
        body: JSON.stringify(data),
        headers: { "Idempotency-Key": crypto.randomUUID() },
      },
      token
    ),
  adminListRequests: (token: string) =>
    request<GraduationRequestRead[]>(`/school/admin/graduation/requests`, {}, token),
  adminApprove: (token: string, requestId: string) =>
    request<GraduationRequestRead>(
      `/school/admin/graduation/requests/${requestId}/approve`,
      { method: "POST" },
      token
    ),
  getMyStatus: (token: string) =>
    request<StudentGraduationStatusRead>(`/students/me/graduation`, {}, token),
  migrateNow: (token: string) =>
    request<StudentGraduationStatusRead>(
      `/students/me/graduation/migrate-now`,
      { method: "POST" },
      token
    ),
};

// ── M-16 next-day review cards (Flow 7) ───────────────────────────────────────
export const nextDayReviewApi = {
  list: (token: string, lectureId?: string) =>
    request<ReviewSummaryRead[]>(
      `/reviews${lectureId ? `?lecture_id=${encodeURIComponent(lectureId)}` : ""}`,
      {},
      token
    ),
  get: (token: string, reviewId: string) =>
    request<ReviewDetailRead>(`/reviews/${encodeURIComponent(reviewId)}`, {}, token),
  reflect: (token: string, reviewId: string, data: ReflectionCreate) =>
    request<ReviewDetailRead>(
      `/reviews/${encodeURIComponent(reviewId)}/reflection`,
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
  reply: (token: string, reviewId: string, data: ReviewReplyCreate) =>
    request<ReviewDetailRead>(
      `/reviews/${encodeURIComponent(reviewId)}/replies`,
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
  skipCluster: (token: string, reviewId: string, data: ClusterSkipCreate) =>
    request<ReviewDetailRead>(
      `/reviews/${encodeURIComponent(reviewId)}/skips`,
      { method: "POST", body: JSON.stringify(data) },
      token
    ),
  regenerateMini: (token: string, reviewId: string) =>
    request<ReviewDetailRead>(
      `/reviews/${encodeURIComponent(reviewId)}/regenerate-mini`,
      { method: "POST" },
      token
    ),
  publishMini: (token: string, reviewId: string) =>
    request<ReviewDetailRead>(
      `/reviews/${encodeURIComponent(reviewId)}/publish-mini`,
      { method: "POST" },
      token
    ),
  editMain: (token: string, reviewId: string) =>
    request<ReviewDetailRead>(
      `/reviews/${encodeURIComponent(reviewId)}/edit-main`,
      { method: "POST" },
      token
    ),
  dismiss: (token: string, reviewId: string) =>
    request<ReviewDetailRead>(
      `/reviews/${encodeURIComponent(reviewId)}/dismiss`,
      { method: "POST" },
      token
    ),
  reopen: (token: string, reviewId: string) =>
    request<ReviewDetailRead>(
      `/reviews/${encodeURIComponent(reviewId)}/reopen`,
      { method: "POST" },
      token
    ),
};
