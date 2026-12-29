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
import { getPostLoginPath } from "@/lib/auth";
import Link from "next/link";

const loginSchema = z.object({
  email: z.string().email(),
  password: z.string().min(1),
});

type LoginFormValues = z.infer<typeof loginSchema>;

export function LoginClient() {
  const t = useTranslations("auth.login");
  const router = useRouter();
  const searchParams = useSearchParams();
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: searchParams.get("email") ?? "",
      password: "",
    },
  });

  const onSubmit = async (values: LoginFormValues) => {
    setError(null);
    setLoading(true);
    try {
      const next = searchParams.get("next") ?? undefined;
      const result = await authApi.login({
        email: values.email,
        password: values.password,
        next,
      });
      const path =
        result.redirect_path ||
        (result.tos_acceptance_required
          ? "/auth/callback?tos_required=1"
          : getPostLoginPath(result.role));
      router.replace(path);
    } catch {
      setError(t("errorInvalid"));
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
      <div className="space-y-1">
        <label className="text-sm font-medium" htmlFor="email">
          {t("email")}
        </label>
        <Input
          id="email"
          type="email"
          autoComplete="email"
          disabled={loading}
          {...register("email")}
        />
        {errors.email && (
          <p className="text-sm text-destructive" role="alert">
            {t("errorEmail")}
          </p>
        )}
      </div>
      <div className="space-y-1">
        <label className="text-sm font-medium" htmlFor="password">
          {t("password")}
        </label>
        <Input
          id="password"
          type="password"
          autoComplete="current-password"
          disabled={loading}
          {...register("password")}
        />
        {errors.password && (
          <p className="text-sm text-destructive" role="alert">
            {t("errorPassword")}
          </p>
        )}
      </div>
      {error && (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      )}
      <Button type="submit" className="w-full" disabled={loading}>
        {loading ? t("loading") : t("cta")}
      </Button>
      <p className="text-center text-sm">
        <Link href="/forgot-password" className="text-brand-700 underline">
          {t("forgotPassword")}
        </Link>
      </p>
    </form>
  );
}