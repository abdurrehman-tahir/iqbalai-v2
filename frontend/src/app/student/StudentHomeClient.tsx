"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslations } from "next-intl";
import { useState } from "react";
import {
  studentOnboardingApi,
  parentChildLinksApi,
  studentModeApi,
  graduationApi,
  selfStudyApi,
} from "@/lib/api";
import { useClientAuth } from "@/hooks/use-client-auth";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Modal } from "@/components/ui/modal";
import { StudentQuizzesPanel } from "./StudentQuizzesPanel";
import { StudentLecturesPanel } from "./StudentLecturesPanel";

export function StudentHomeClient() {
  const t = useTranslations("student.dashboard");
  const qc = useQueryClient();
  const { mounted, token } = useClientAuth();
  const [examDate, setExamDate] = useState("");
  const [examDateError, setExamDateError] = useState<string | null>(null);
  const [examDateSuccess, setExamDateSuccess] = useState<string | null>(null);
  const [futureWarning, setFutureWarning] = useState<string | null>(null);
  const [migrateOpen, setMigrateOpen] = useState(false);
  const [migrateError, setMigrateError] = useState<string | null>(null);
  const [migrateSuccess, setMigrateSuccess] = useState<string | null>(null);

  const { data: onboarding } = useQuery({
    queryKey: ["student", "onboarding"],
    queryFn: () => studentOnboardingApi.getOnboarding(token!),
    enabled: mounted && !!token,
  });

  const { data: mode } = useQuery({
    queryKey: ["student", "mode"],
    queryFn: () => studentModeApi.getMode(token!),
    enabled: mounted && !!token,
  });

  const { data: selfStudyEntry, isLoading: selfStudyLoading } = useQuery({
    queryKey: ["self-study", "entry"],
    queryFn: () => selfStudyApi.getEntry(token!),
    enabled: mounted && !!token && mode?.active_mode === "self_study",
  });

  const { data: linkRequests } = useQuery({
    queryKey: ["student", "link-requests"],
    queryFn: () => parentChildLinksApi.listStudentPending(token!),
    enabled: mounted && !!token,
  });

  const { data: connections } = useQuery({
    queryKey: ["student", "connections"],
    queryFn: () => parentChildLinksApi.getStudentConnections(token!),
    enabled: mounted && !!token,
  });

  const dismissMutation = useMutation({
    mutationFn: () => studentOnboardingApi.dismissBanner(token ?? ""),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["student"] }),
  });

  const migrateMutation = useMutation({
    mutationFn: () => graduationApi.migrateNow(token!),
    onSuccess: () => {
      setMigrateOpen(false);
      setMigrateError(null);
      setMigrateSuccess(t("migrate_now_success"));
      qc.invalidateQueries({ queryKey: ["student"] });
    },
    onError: () => setMigrateError(t("migrate_now_error")),
  });

  const examDateMutation = useMutation({
    mutationFn: (value: string) => studentOnboardingApi.setExamDate(token ?? "", value),
    onSuccess: (data) => {
      setExamDateError(null);
      setExamDateSuccess(t("exam_date_saved"));
      setFutureWarning(data.future_date_warning ?? null);
      void qc.invalidateQueries({ queryKey: ["student"] });
    },
    onError: (err) => {
      setExamDateSuccess(null);
      setFutureWarning(null);
      setExamDateError(err instanceof Error ? err.message : t("exam_date_error"));
    },
  });

  const approveMutation = useMutation({
    mutationFn: (linkId: string) => parentChildLinksApi.approveLinkRequest(token ?? "", linkId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["student"] }),
  });

  const revokeMutation = useMutation({
    mutationFn: (linkId: string) => parentChildLinksApi.revokeParentLink(token ?? "", linkId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["student"] }),
  });

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h2 className="text-2xl font-semibold text-gray-900">{t("title")}</h2>
        <p className="mt-2 text-sm text-gray-600">{t("subtitle")}</p>
        <p className="mt-3 flex flex-wrap gap-4">
          <a href="/student/exam-frameworks" className="text-sm text-brand-700 underline decoration-brand-300 underline-offset-4 hover:decoration-brand-700">
            {t("exam_frameworks_link")}
          </a>
          <a href="/student/diagnostics" className="text-sm text-brand-700 underline decoration-brand-300 underline-offset-4 hover:decoration-brand-700">
            {t("diagnostics_link")}
          </a>
          <a href="/student/data-rights" className="text-sm text-brand-700 underline decoration-brand-300 underline-offset-4 hover:decoration-brand-700">
            {t("data_rights_link")}
          </a>
        </p>
      </div>

      {mode?.active_mode === "lecture" && (
        <section
          className="rounded-lg border border-gray-200 bg-white p-4 space-y-2"
          data-testid="lecture-section"
          aria-label={t("lecture_section_title")}
        >
          <h3 className="text-lg font-medium text-gray-900">{t("lecture_section_title")}</h3>
          <p className="text-sm text-gray-600">{t("lecture_section_body")}</p>
          <p className="text-xs text-gray-500">{t("mode_hint_lecture")}</p>
        </section>
      )}

      <StudentLecturesPanel />

      <StudentQuizzesPanel />

      {mode?.active_mode === "self_study" && (
        <section
          className="rounded-lg border border-gray-200 bg-white p-4 space-y-2"
          data-testid="self-study-section"
          aria-label={t("self_study_section_title")}
        >
          <h3 className="text-lg font-medium text-gray-900">{t("self_study_section_title")}</h3>
          <p className="text-sm text-gray-600">{t("self_study_section_body")}</p>
          <p className="text-xs text-gray-500">{t("mode_hint_self_study")}</p>
          {selfStudyLoading && (
            <p className="text-xs text-gray-500" data-testid="self-study-entry-loading">
              {t("self_study_loading_entry")}
            </p>
          )}
          {selfStudyEntry?.state &&
            (selfStudyEntry.state.last_goal_id ||
              selfStudyEntry.state.last_material_id ||
              selfStudyEntry.state.last_plan_view) && (
              <p className="text-xs text-gray-500" data-testid="self-study-resumed-state">
                {t("self_study_resumed_state")}
              </p>
            )}
          <a
            href="/student/self-study"
            className="inline-block text-sm text-brand-700 underline decoration-brand-300 underline-offset-4 hover:decoration-brand-700"
            data-testid="self-study-session-link"
          >
            {t("self_study_session_link")}
          </a>
        </section>
      )}

      {onboarding?.school_read_only && onboarding.graduation_message && (
        <div
          className="rounded-lg border border-brand-200 bg-brand-50 p-4 space-y-3"
          data-testid="graduation-read-only-banner"
        >
          <h3 className="text-sm font-semibold text-brand-900">{t("graduation_banner_title")}</h3>
          <p className="text-sm text-brand-700">{onboarding.graduation_message}</p>
          {onboarding.migration_scheduled_at && (
            <p className="text-sm text-brand-700">
              {t("graduation_migration_date", {
                date: onboarding.migration_scheduled_at.slice(0, 10),
              })}
            </p>
          )}
          {migrateSuccess ? (
            <p className="text-sm text-green-800" role="status">
              {migrateSuccess}
            </p>
          ) : (
            <Button
              size="sm"
              variant="primary"
              onClick={() => {
                setMigrateError(null);
                setMigrateOpen(true);
              }}
              data-testid="migrate-now-open"
            >
              {t("migrate_now")}
            </Button>
          )}
          <Modal
            open={migrateOpen}
            onClose={() => setMigrateOpen(false)}
            title={t("migrate_now_confirm_title")}
          >
            <p className="text-sm text-gray-600 mb-4">{t("migrate_now_confirm_body")}</p>
            {migrateError ? (
              <p className="text-sm text-red-600 mb-3" role="alert">
                {migrateError}
              </p>
            ) : null}
            <div className="flex flex-wrap gap-2 justify-end">
              <Button variant="outline" onClick={() => setMigrateOpen(false)}>
                {t("migrate_now_cancel")}
              </Button>
              <Button
                loading={migrateMutation.isPending}
                onClick={() => migrateMutation.mutate()}
                data-testid="migrate-now-confirm"
              >
                {t("migrate_now_confirm")}
              </Button>
            </div>
          </Modal>
        </div>
      )}

      {onboarding?.exam_date_passed && (
        <div
          className="rounded-lg border border-amber-200 bg-amber-50 p-4 space-y-4"
          data-testid="exam-date-passed-banner"
        >
          <p className="text-sm text-amber-900">{t("exam_date_passed_prompt")}</p>
          <div className="space-y-2">
            <Label htmlFor="exam-date-passed">{t("exam_date_label")}</Label>
            <Input
              id="exam-date-passed"
              type="date"
              value={examDate}
              onChange={(event) => setExamDate(event.target.value)}
            />
          </div>
          {examDateError && <p className="text-sm text-red-600">{examDateError}</p>}
          {examDateSuccess && <p className="text-sm text-green-800">{examDateSuccess}</p>}
          {futureWarning && (
            <p className="text-sm text-amber-800">{t("exam_date_future_warning")}</p>
          )}
          <Button
            variant="primary"
            size="sm"
            loading={examDateMutation.isPending}
            disabled={!examDate}
            onClick={() => examDateMutation.mutate(examDate)}
          >
            {t("exam_date_save")}
          </Button>
        </div>
      )}

      {onboarding?.show_complete_profile_banner && !onboarding.exam_date_passed && (
        <div className="rounded-lg border border-amber-200 bg-amber-50 p-4 space-y-4">
          <p className="text-sm text-amber-900">{t("profile_banner")}</p>
          <div className="space-y-2">
            <Label htmlFor="exam-date">{t("exam_date_label")}</Label>
            <Input
              id="exam-date"
              type="date"
              value={examDate}
              onChange={(event) => setExamDate(event.target.value)}
            />
          </div>
          {examDateError && <p className="text-sm text-red-600">{examDateError}</p>}
          {examDateSuccess && <p className="text-sm text-green-800">{examDateSuccess}</p>}
          {futureWarning && (
            <p className="text-sm text-amber-800">{t("exam_date_future_warning")}</p>
          )}
          <div className="flex flex-wrap gap-3">
            <Button
              variant="primary"
              size="sm"
              loading={examDateMutation.isPending}
              disabled={!examDate}
              onClick={() => examDateMutation.mutate(examDate)}
            >
              {t("exam_date_save")}
            </Button>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => dismissMutation.mutate()}
              disabled={dismissMutation.isPending}
            >
              {t("profile_banner_dismiss")}
            </Button>
          </div>
        </div>
      )}

      {onboarding?.exam_date_set && onboarding.profile?.exam_date && (
        <p className="text-sm text-gray-600">
          {t("exam_date_label")}: {onboarding.profile.exam_date}
        </p>
      )}

      <section className="rounded-lg border border-gray-200 bg-white p-4 space-y-3">
        <h3 className="text-lg font-medium text-gray-900">{t("link_requests_title")}</h3>
        {!linkRequests?.pending.length ? (
          <p className="text-sm text-gray-500">{t("link_requests_empty")}</p>
        ) : (
          <ul className="space-y-3">
            {linkRequests.pending.map((link) => (
              <li
                key={link.id}
                className="flex flex-wrap items-center justify-between gap-3 border border-gray-100 rounded-md p-3"
              >
                <p className="text-sm text-gray-800">
                  {t("link_request_from", { name: link.parent_name ?? "A parent" })}
                </p>
                <Button
                  variant="primary"
                  size="sm"
                  loading={approveMutation.isPending}
                  onClick={() => approveMutation.mutate(link.id)}
                >
                  {t("link_request_approve")}
                </Button>
              </li>
            ))}
          </ul>
        )}
        {approveMutation.isError && (
          <p className="text-sm text-red-600">{t("link_request_error")}</p>
        )}
      </section>

      <section className="rounded-lg border border-gray-200 bg-white p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-lg font-medium text-gray-900">{t("linked_parents_title")}</h3>
          {connections && (
            <p className="text-xs text-gray-500">
              {t("access_state_label")}:{" "}
              {connections.access_state === "LINKED"
                ? t("access_state_LINKED")
                : t("access_state_UNLINKED")}
            </p>
          )}
        </div>
        {!connections?.linked_parents.length ? (
          <p className="text-sm text-gray-500">{t("linked_parents_empty")}</p>
        ) : (
          <ul className="space-y-3">
            {connections.linked_parents.map((link) => (
              <li
                key={link.id}
                className="flex flex-wrap items-center justify-between gap-3 border border-gray-100 rounded-md p-3"
              >
                <p className="text-sm text-gray-800">{link.parent_name ?? "A parent"}</p>
                <Button
                  variant="ghost"
                  size="sm"
                  loading={revokeMutation.isPending}
                  onClick={() => revokeMutation.mutate(link.id)}
                >
                  {t("revoke_parent")}
                </Button>
              </li>
            ))}
          </ul>
        )}
        {revokeMutation.isError && (
          <p className="text-sm text-red-600">{t("link_request_error")}</p>
        )}
      </section>
    </div>
  );
}
