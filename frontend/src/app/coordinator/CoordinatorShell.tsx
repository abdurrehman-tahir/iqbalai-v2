"use client";

import { useTranslations } from "next-intl";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BookOpen,
  GraduationCap,
  LayoutDashboard,
  Library,
  LogOut,
  Upload,
  Award,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { performLogout } from "@/lib/auth";
import { useQuery } from "@tanstack/react-query";
import { usersApi } from "@/lib/api";
import { useClientAuth } from "@/hooks/use-client-auth";
import { useCurrentUser } from "@/hooks/use-current-user";
import { AcademicSessionHeader } from "./AcademicSessionHeader";

const NAV = [
  { key: "dashboard", href: "/coordinator", icon: LayoutDashboard },
  { key: "subjects", href: "/coordinator/subjects", icon: BookOpen },
  { key: "grades", href: "/coordinator/grades", icon: GraduationCap },
  { key: "graduation", href: "/coordinator/graduation", icon: Award },
  { key: "curriculum", href: "/coordinator/library/curriculum/upload", icon: Library },
  { key: "bulk_import", href: "/coordinator/bulk-import", icon: Upload },
] as const;

export function CoordinatorShell({ children }: { children: React.ReactNode }) {
  const t = useTranslations("coordinator");
  const pathname = usePathname();
  const { mounted, token } = useClientAuth();
  const { user } = useCurrentUser();

  const { data: profile } = useQuery({
    queryKey: ["users", "me"],
    queryFn: () => usersApi.getMe(token!),
    enabled: mounted && !!token,
  });

  function handleLogout() {
    void performLogout();
  }

  const scopeLabel = profile?.scoped_ids?.split(",").join(", ") ?? null;

  return (
    <div className="flex min-h-screen">
      <aside className="hidden md:flex md:w-64 md:flex-col border-e border-border bg-card/40">
        <div className="flex h-16 items-center px-6">
          <span className="text-xl font-semibold tracking-tight text-foreground">IqbalAI</span>
        </div>
        <nav className="px-3 py-4" aria-label={t("nav.aria_label")}>
          <ul className="space-y-1">
            {NAV.map(({ key, href, icon: Icon }) => (
              <li key={key}>
                <Link
                  href={href}
                  className={cn(
                    "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium",
                    pathname === href ||
                      (key === "curriculum" &&
                        pathname.startsWith("/coordinator/library/curriculum"))
                      ? "bg-card text-foreground shadow-sm"
                      : "text-gray-600 hover:bg-card/60"
                  )}
                >
                  <Icon className="size-5" aria-hidden="true" />
                  {t(`nav.${key}`)}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
        <div className="mt-auto px-3 py-4 border-t border-border">
          <Button
            variant="ghost"
            size="md"
            className="w-full justify-start gap-3"
            onClick={handleLogout}
          >
            <LogOut className="size-5" aria-hidden="true" />
            {t("logout")}
          </Button>
        </div>
      </aside>
      <div className="flex flex-1 flex-col">
        <header className="h-16 border-b border-border bg-card/40 px-6 flex items-center justify-between gap-4">
          <div className="flex flex-col gap-0.5">
            <h1 className="text-lg font-semibold text-gray-900">{t("header_title")}</h1>
            <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
              {scopeLabel && (
                <p className="text-xs text-gray-500">{t("scope_label", { scope: scopeLabel })}</p>
              )}
              <AcademicSessionHeader />
            </div>
          </div>
          <span className="text-sm text-gray-500 shrink-0">{user?.email}</span>
        </header>
        <main className="flex-1 p-6 md:p-8">{children}</main>
      </div>
    </div>
  );
}
