"use client";

import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useTranslations } from "next-intl";
import { promotionsApi, ApiError, type PromotionRosterStudentRead } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Modal } from "@/components/ui/modal";
import { Skeleton } from "@/components/ui/skeleton";
import { ErrorState } from "@/components/error-state";
import { EmptyState } from "@/components/empty-state";

interface PromoteModalProps {
  open: boolean;
  onClose: () => void;
  gradeId: string;
  gradeName: string;
  token: string;
}

export function PromoteModal({ open, onClose, gradeId, gradeName, token }: PromoteModalProps) {
  const t = useTranslations("coordinator.grade_detail.promote");
  const [heldBack, setHeldBack] = useState<Set<string>>(new Set());
  const [formError, setFormError] = useState<string | null>(null);
  const [submittedId, setSubmittedId] = useState<string | null>(null);

  const rosterQuery = useQuery({
    queryKey: ["promotion-roster", gradeId],
    queryFn: () => promotionsApi.listRoster(token, gradeId),
    enabled: open && !!token,
  });

  const createMutation = useMutation({
    mutationFn: (exclusion_list: string[]) =>
      promotionsApi.create(token, gradeId, {
        initiating_grade_id: gradeId,
        exclusion_list,
      }),
    onSuccess: (data) => {
      setSubmittedId(data.id);
      setFormError(null);
    },
    onError: (err: unknown) => {
      if (err instanceof ApiError && err.status === 409) {
        setFormError(t("conflict_error"));
        return;
      }
      setFormError(t("generic_error"));
    },
  });

  const toggleHeldBack = (studentId: string) => {
    setHeldBack((prev) => {
      const next = new Set(prev);
      if (next.has(studentId)) next.delete(studentId);
      else next.add(studentId);
      return next;
    });
  };

  const handleClose = () => {
    setHeldBack(new Set());
    setFormError(null);
    setSubmittedId(null);
    onClose();
  };

  const roster: PromotionRosterStudentRead[] = rosterQuery.data ?? [];

  return (
    <Modal open={open} onClose={handleClose} title={t("title", { grade: gradeName })}>
      {submittedId ? (
        <div className="space-y-4" role="status">
          <p className="text-sm text-gray-700">{t("success")}</p>
          <Button type="button" onClick={handleClose}>
            {t("done")}
          </Button>
        </div>
      ) : rosterQuery.isLoading ? (
        <Skeleton className="h-40 w-full" />
      ) : rosterQuery.isError ? (
        <ErrorState
          description={t("roster_error")}
          onRetry={() => rosterQuery.refetch()}
          retryLabel={t("retry")}
        />
      ) : roster.length === 0 ? (
        <EmptyState title={t("empty_title")} description={t("empty_description")} />
      ) : (
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            createMutation.mutate([...heldBack]);
          }}
        >
          <p className="text-sm text-gray-600">{t("instructions")}</p>
          <ul className="max-h-64 space-y-2 overflow-y-auto rounded-lg border border-gray-200 bg-card p-3">
            {roster.map((student) => {
              const checked = heldBack.has(student.student_user_id);
              const inputId = `held-back-${student.student_user_id}`;
              return (
                <li key={student.student_user_id} className="flex items-center gap-3">
                  <input
                    id={inputId}
                    type="checkbox"
                    className="size-4"
                    checked={checked}
                    onChange={() => toggleHeldBack(student.student_user_id)}
                  />
                  <label htmlFor={inputId} className="text-sm text-gray-900">
                    {student.display_name}
                    <span className="ms-2 text-gray-500">{student.email}</span>
                  </label>
                </li>
              );
            })}
          </ul>
          {formError ? (
            <p className="text-sm text-red-600" role="alert">
              {formError}
            </p>
          ) : null}
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={handleClose}>
              {t("cancel")}
            </Button>
            <Button type="submit" disabled={createMutation.isPending}>
              {createMutation.isPending ? t("submitting") : t("submit")}
            </Button>
          </div>
        </form>
      )}
    </Modal>
  );
}
