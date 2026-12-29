"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslations } from "next-intl";
import { ClipboardCheck } from "lucide-react";
import { promotionsApi, ApiError, type GradePromotionRequestRead } from "@/lib/api";
import { useClientAuth } from "@/hooks/use-client-auth";
import { Button } from "@/components/ui/button";
import { Modal } from "@/components/ui/modal";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { ErrorState } from "@/components/error-state";
import { EmptyState } from "@/components/empty-state";

export function PromotionsClient() {
  const t = useTranslations("school_admin.promotions");
  const qc = useQueryClient();
  const { mounted, token } = useClientAuth();
  const [rejectTarget, setRejectTarget] = useState<GradePromotionRequestRead | null>(null);
  const [rejectReason, setRejectReason] = useState("");
  const [actionError, setActionError] = useState<string | null>(null);

  const listQuery = useQuery({
    queryKey: ["promotion-requests", "pending_approval"],
    queryFn: () => promotionsApi.list(token!, "pending_approval"),
    enabled: mounted && !!token,
  });

  const approveMutation = useMutation({
    mutationFn: (id: string) => promotionsApi.approve(token!, id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["promotion-requests"] });
      setActionError(null);
    },
    onError: () => setActionError(t("generic_error")),
  });

  const rejectMutation = useMutation({
    mutationFn: ({ id, reason }: { id: string; reason: string }) =>
      promotionsApi.reject(token!, id, { reason }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["promotion-requests"] });
      setRejectTarget(null);
      setRejectReason("");
      setActionError(null);
    },
    onError: (err: unknown) => {
      if (err instanceof ApiError) {
        setActionError(t("generic_error"));
        return;
      }
      setActionError(t("generic_error"));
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

  const rows = listQuery.data ?? [];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">{t("title")}</h2>
        <p className="text-sm text-gray-500">{t("subtitle")}</p>
      </div>

      {actionError ? (
        <p className="text-sm text-red-600" role="alert">
          {actionError}
        </p>
      ) : null}

      {rows.length === 0 ? (
        <EmptyState
          icon={ClipboardCheck}
          title={t("empty_title")}
          description={t("empty_description")}
        />
      ) : (
        <ul className="divide-y divide-gray-100 rounded-lg border border-gray-200 bg-white">
          {rows.map((row) => (
            <li
              key={row.id}
              className="flex flex-wrap items-center justify-between gap-3 px-4 py-3"
              data-testid={`promotion-row-${row.id}`}
            >
              <div>
                <p className="text-sm font-medium text-gray-900">
                  {t("grade_label", { gradeId: row.initiating_grade_id })}
                </p>
                <p className="text-xs text-gray-500">
                  {t("exclusion_count", { count: row.exclusion_list.length })}
                </p>
              </div>
              <div className="flex gap-2">
                <Button
                  size="sm"
                  onClick={() => approveMutation.mutate(row.id)}
                  disabled={approveMutation.isPending}
                  data-testid={`approve-${row.id}`}
                >
                  {t("approve")}
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => {
                    setRejectTarget(row);
                    setRejectReason("");
                  }}
                  data-testid={`reject-${row.id}`}
                >
                  {t("reject")}
                </Button>
              </div>
            </li>
          ))}
        </ul>
      )}

      <Modal
        open={!!rejectTarget}
        onClose={() => setRejectTarget(null)}
        title={t("reject_modal.title")}
      >
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            if (!rejectTarget || !rejectReason.trim()) return;
            rejectMutation.mutate({ id: rejectTarget.id, reason: rejectReason.trim() });
          }}
        >
          <div className="space-y-2">
            <Label htmlFor="reject-reason">{t("reject_modal.reason_label")}</Label>
            <textarea
              id="reject-reason"
              className="min-h-24 w-full rounded-md border border-gray-300 bg-card px-3 py-2 text-sm"
              value={rejectReason}
              onChange={(e) => setRejectReason(e.target.value)}
              required
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setRejectTarget(null)}>
              {t("reject_modal.cancel")}
            </Button>
            <Button type="submit" disabled={rejectMutation.isPending || !rejectReason.trim()}>
              {t("reject_modal.confirm")}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
