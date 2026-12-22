"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslations } from "next-intl";
import { GraduationCap } from "lucide-react";
import { graduationApi, type GraduationRequestRead } from "@/lib/api";
import { useClientAuth } from "@/hooks/use-client-auth";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { ErrorState } from "@/components/error-state";
import { EmptyState } from "@/components/empty-state";

export function GraduationApprovalsClient() {
  const t = useTranslations("school_admin.graduation");
  const qc = useQueryClient();
  const { mounted, token } = useClientAuth();
  const [actionError, setActionError] = useState<string | null>(null);

  const listQuery = useQuery({
    queryKey: ["admin-graduation-requests"],
    queryFn: () => graduationApi.adminListRequests(token!),
    enabled: mounted && !!token,
  });

  const approveMutation = useMutation({
    mutationFn: (id: string) => graduationApi.adminApprove(token!, id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-graduation-requests"] });
      setActionError(null);
    },
    onError: () => setActionError(t("generic_error")),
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

  const rows: GraduationRequestRead[] = (listQuery.data ?? []).filter(
    (r) => r.status === "pending"
  );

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
              data-testid={`graduation-approve-row-${row.id}`}
            >
              <div>
                <p className="text-sm font-medium text-gray-900">
                  {t("student_label", { id: row.student_user_id })}
                </p>
                <p className="text-xs text-gray-500">{t("pending_hint")}</p>
              </div>
              <Button
                size="sm"
                loading={approveMutation.isPending}
                onClick={() => approveMutation.mutate(row.id)}
                data-testid={`graduation-approve-${row.id}`}
              >
                {t("approve")}
              </Button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
