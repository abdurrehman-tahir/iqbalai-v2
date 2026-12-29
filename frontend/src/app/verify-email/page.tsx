import { useTranslations } from "next-intl";
import Link from "next/link";
import { Suspense } from "react";

import LanguageSwitcher from "@/components/LanguageSwitcher";

import { VerifyEmailClient } from "./VerifyEmailClient";

export default function VerifyEmailPage() {
  const t = useTranslations("auth.verifyEmail");
  const tApp = useTranslations("app");

  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-8">
      <div className="w-full max-w-sm space-y-8">
        <div className="text-center">
          <h1 className="text-3xl font-bold text-brand-700">{tApp("name")}</h1>
        </div>
        <div className="rounded-xl border border-gray-200 bg-white p-8 shadow-sm space-y-6 text-center">
          <h2 className="text-xl font-semibold text-gray-900">{t("title")}</h2>
          <Suspense fallback={<p className="text-sm text-gray-500">{t("loading")}</p>}>
            <VerifyEmailClient />
          </Suspense>
          <Link href="/login" className="text-sm text-brand-700 underline">
            {t("backToLogin")}
          </Link>
        </div>
        <div className="flex justify-center">
          <LanguageSwitcher />
        </div>
      </div>
    </main>
  );
}