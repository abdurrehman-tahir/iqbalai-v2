"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter, useSearchParams } from "next/navigation";
import { useTranslations } from "next-intl";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { authApi } from "@/lib/api";

const schema = z
  .object({
    password: z.string().min(8),
    confirm: z.string().min(8),
  })
  .refine((v) => v.password === v.confirm, { path: ["confirm"], message: "mismatch" });

type FormValues = z.infer<typeof schema>;

export function ResetPasswordClient() {
  const t = useTranslations("auth.resetPassword");
  const router = useRouter();
  const searchParams = useSearchParams();
  const token = searchParams.get("token") ?? "";
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({ resolver: zodResolver(schema) });

  const onSubmit = async (values: FormValues) => {
    if (!token) {
      setError(t("errorToken"));
      return;
    }
    setError(null);
    setLoading(true);
    try {
      await authApi.resetPassword({ token, password: values.password });
      router.replace("/login?reset=1");
    } catch {
      setError(t("errorToken"));
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
      <div className="space-y-1">
        <label className="text-sm font-medium" htmlFor="password">
          {t("password")}
        </label>
        <Input
          id="password"
          type="password"
          autoComplete="new-password"
          disabled={loading}
          {...register("password")}
        />
        {errors.password && (
          <p className="text-sm text-destructive" role="alert">
            {t("errorPassword")}
          </p>
        )}
      </div>
      <div className="space-y-1">
        <label className="text-sm font-medium" htmlFor="confirm">
          {t("confirm")}
        </label>
        <Input
          id="confirm"
          type="password"
          autoComplete="new-password"
          disabled={loading}
          {...register("confirm")}
        />
        {errors.confirm && (
          <p className="text-sm text-destructive" role="alert">
            {t("errorMismatch")}
          </p>
        )}
      </div>
      {error && (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      )}
      <Button type="submit" className="w-full" disabled={loading || !token}>
        {loading ? t("loading") : t("cta")}
      </Button>
    </form>
  );
}