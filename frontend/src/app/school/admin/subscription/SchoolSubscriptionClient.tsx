"use client";

import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useFormatter, useTranslations } from "next-intl";
import { CreditCard } from "lucide-react";
import { ApiError, subscriptionsApi, type SubscriptionStateRead } from "@/lib/api";
import { useClientAuth } from "@/hooks/use-client-auth";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState } from "@/components/empty-state";
import { ErrorState } from "@/components/error-state";
import { Button } from "@/components/ui/button";
import { Modal } from "@/components/ui/modal";
import { Badge } from "@/components/ui/badge";

function subscriptionStateLabel(
  status: SubscriptionStateRead["status"],
  t: ReturnType<typeof useTranslations>,
): string {
  switch (status) {
    case "no_subscription":
      return t("state_none");
    default: {
      const exhaustive: never = status;
      throw new Error(`unhandled subscription status: ${String(exhaustive)}`);
    }
  }
}

export function SchoolSubscriptionClient() {
  const t = useTranslations("school_admin.subscription");
  const format = useFormatter();
  const { mounted, token } = useClientAuth();
  const [showComingSoon, setShowComingSoon] = useState(false);
  const [preconditionError, setPreconditionError] = useState<string | null>(null);

  const tiersQuery = useQuery({
    queryKey: ["subscription-tiers", "scoped"],
    queryFn: () => subscriptionsApi.listScoped(token!),
    enabled: mounted && !!token,
  });
  const stateQuery = useQuery({
    queryKey: ["subscriptions", "me"],
    queryFn: () => subscriptionsApi.getOwnState(token!),
    enabled: mounted && !!token,
  });

  const upgradeMutation = useMutation({
    mutationFn: () => subscriptionsApi.attemptUpgrade(token ?? ""),
    onSuccess: () => {
      setPreconditionError(null);
      setShowComingSoon(true);
    },
    onError: (err: unknown) => {
      if (err instanceof ApiError && err.code === "PRECONDITION_FAILED") {
        setPreconditionError(t("precondition"));
        return;
      }
      setPreconditionError(t("error"));
    },
  });

  const isLoading = !mounted || tiersQuery.isLoading || stateQuery.isLoading;
  const isError = tiersQuery.isError || stateQuery.isError;

  function refetchAll() {
    void tiersQuery.refetch();
    void stateQuery.refetch();
  }

  const heading = (
    <div>
      <h1 className="text-2xl font-semibold text-gray-900">{t("title")}</h1>
      <p className="mt-1 text-sm text-gray-500">{t("subtitle")}</p>
    </div>
  );

  if (isLoading) {
    return (
      <div className="space-y-6">
        {heading}
        <Skeleton className="h-24 w-full" aria-hidden="true" />
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-36 w-full" />
          ))}
        </div>
      </div>
    );
  }

  if (isError) {
    return (
      <div className="space-y-6">
        {heading}
        <ErrorState
          description={t("error")}
          onRetry={refetchAll}
          retryLabel={t("retry")}
        />
      </div>
    );
  }

  const tiers = tiersQuery.data ?? [];
  const state = stateQuery.data;
  const upgradeAllowed = state?.upgrade_allowed !== false;

  function openUpgrade() {
    setPreconditionError(null);
    upgradeMutation.mutate();
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        {heading}
        {upgradeAllowed ? (
          <Button
            variant="primary"
            size="lg"
            onClick={openUpgrade}
            disabled={upgradeMutation.isPending}
          >
            {t("upgrade")}
          </Button>
        ) : null}
      </div>

      <p className="rounded-lg border border-yellow-200 bg-yellow-50 p-4 text-sm text-yellow-800">
        {t("schema_only_banner")}
      </p>

      {state?.inherited_from_district ? (
        <p className="rounded-lg border border-gray-200 bg-white p-4 text-sm text-gray-700">
          {t("inherited")}
        </p>
      ) : null}

      {preconditionError ? (
        <p className="text-sm text-red-600" role="alert">
          {preconditionError}
        </p>
      ) : null}

      <div className="rounded-lg border border-gray-200 bg-white p-5">
        <p className="text-sm text-gray-500">{t("state_label")}</p>
        <p className="mt-1 text-base font-medium text-gray-900">
          {subscriptionStateLabel(state?.status ?? "no_subscription", t)}
        </p>
      </div>

      {tiers.length === 0 ? (
        <EmptyState
          icon={CreditCard}
          title={t("empty.title")}
          description={t("empty.description")}
          action={
            upgradeAllowed
              ? { label: t("upgrade"), onClick: openUpgrade }
              : undefined
          }
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {tiers.map((tier) => (
            <div
              key={tier.id}
              className="flex flex-col gap-2 rounded-lg border border-gray-200 bg-white p-5 shadow-sm"
            >
              <div className="flex items-start justify-between gap-2">
                <h2 className="text-base font-semibold text-gray-900">{tier.name}</h2>
                <Badge variant="success">{t("published")}</Badge>
              </div>
              <p className="text-sm text-gray-500">
                {format.number(tier.pricing_monthly_pkr, {
                  style: "currency",
                  currency: "PKR",
                })}{" "}
                / {t("month")}
              </p>
            </div>
          ))}
        </div>
      )}

      <Modal
        open={showComingSoon}
        onClose={() => setShowComingSoon(false)}
        title={t("modal.title")}
        description={t("modal.description")}
        size="sm"
        closeLabel={t("modal.close")}
      >
        <div className="flex justify-end">
          <Button variant="primary" size="lg" onClick={() => setShowComingSoon(false)}>
            {t("modal.close")}
          </Button>
        </div>
      </Modal>
    </div>
  );
}
