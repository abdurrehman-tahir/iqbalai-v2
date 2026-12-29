"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";

import { authApi } from "@/lib/api";

export function VerifyEmailClient() {
  const t = useTranslations("auth.verifyEmail");
  const router = useRouter();
  const searchParams = useSearchParams();
  const token = searchParams.get("token") ?? "";
  const [message, setMessage] = useState<string | null>(null);
  const [isError, setIsError] = useState(false);

  useEffect(() => {
    if (!token) {
      setMessage(t("error"));
      setIsError(true);
      return;
    }
    let cancelled = false;
    (async () => {
      try {
        await authApi.verifyEmail({ token });
        if (!cancelled) {
          setMessage(t("success"));
          setIsError(false);
          router.prefetch("/login");
        }
      } catch {
        if (!cancelled) {
          setMessage(t("error"));
          setIsError(true);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [token, t, router]);

  if (!message) {
    return (
      <p className="text-sm text-gray-500" aria-live="polite">
        {t("loading")}
      </p>
    );
  }

  return (
    <p
      className={isError ? "text-sm text-destructive" : "text-sm text-gray-700"}
      role={isError ? "alert" : "status"}
    >
      {message}
    </p>
  );
}