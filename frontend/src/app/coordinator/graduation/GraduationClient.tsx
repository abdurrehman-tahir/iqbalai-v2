"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslations } from "next-intl";
import { GraduationCap } from "lucide-react";
import { graduationApi, ApiError, type GraduationRequestRead } from "@/lib/api";
import { useClientAuth } from "@/hooks/use-client-auth";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { ErrorState } from "@/components/error-state";
import { EmptyState } from "@/components/empty-state";

export function GraduationClient() {
  const t = useTranslations("coordinator.graduation");
  const qc = useQueryClient();
  const { mounted, token } = useClientAuth();
  const [studentUserId, setStudentUserId] = useState("");
  const [formError, setFormError] = useState<string | null>(null);

  const listQuery = useQuery({
    queryKey: ["graduation-requests"],
    queryFn: () => graduationApi.listRequests(token!),
    enabled: mounted && !!token,
  });

  const createMutation = useMutation({
    mutationFn: () =>
      graduationApi.createRequest(token!, { student_user_id: studentUserId.trim() }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["graduation-requests"] });
      setStudentUserId("");
      setFormError(null);
    },
    onError: (err: unknown) => {
      if (err instanceof ApiError) {
        setFormError(t("create_error"));
        return;
      }
      setFormError(t("create_error"));
    },
  });

  if (!mounted || listQuery.isLoading) {
    return <Skeleton className="h-40 w-full" />;
  }
  if (listQuery.isError) {
    return (
      <ErrorState
        description={t("error")}
        onRetry={() => listQuery.refetch()}
        retryLabel={t("retry")}
      />
    );
  }

  const rows: GraduationRequestRead[] = listQuery.data ?? [];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">{t("title")}</h2>
        <p className="text-sm text-gray-500">{t("subtitle")}</p>
      </div>

      <form
        className="space-y-3 rounded-lg border border-gray-200 bg-white p-4"
        onSubmit={(e) => {
          e.preventDefault();
          if (!studentUserId.trim()) {
            setFormError(t("student_id_required"));
            return;
          }
          createMutation.mutate();
        }}
      >
        <div className="space-y-2">
          <Label htmlFor="grad-student-id">{t("student_id_label")}</Label>
          <Input
            id="grad-student-id"
            value={studentUserId}
            onChange={(e) => setStudentUserId(e.target.value)}
            placeholder={t("student_id_placeholder")}
            data-testid="graduation-student-id"
          />
        </div>
        {formError ? (
          <p className="text-sm text-red-600" role="alert">
            {formError}
          </p>
        ) : null}
        <Button
          type="submit"
          loading={createMutation.isPending}
          data-testid="graduation-create-submit"
        >
          {t("create_button")}
        </Button>
      </form>

      {rows.length === 0 ? (
        <EmptyState
          icon={GraduationCap}
          title={t("empty_title")}
          description={t("empty_description")}
        />
      ) : (
        <ul className="divide-y divide-gray-100 rounded-lg border border-gray-200 bg-white">
          {rows.map((row) => (
            <li
              key={row.id}
              className="flex flex-wrap items-center justify-between gap-3 px-4 py-3"
              data-testid={`graduation-row-${row.id}`}
            >
              <div>
                <p className="text-sm font-medium text-gray-900">
                  {t("student_label", { id: row.student_user_id })}
                </p>
                <p className="text-xs text-gray-500">{t("status_label", { status: row.status })}</p>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
