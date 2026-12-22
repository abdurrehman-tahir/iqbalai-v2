"use client";

import { useEffect } from "react";
import { useRouter, usePathname } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { studentOnboardingApi } from "@/lib/api";
import { useClientAuth } from "@/hooks/use-client-auth";

export function StudentOnboardingGate({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const { mounted, token } = useClientAuth();

  const { data: onboarding, isLoading } = useQuery({
    queryKey: ["student", "onboarding"],
    queryFn: () => studentOnboardingApi.getOnboarding(token!),
    enabled: mounted && !!token,
  });

  // Graduated students keep school_read_only access for 6 months (Flow 4 §3.9);
  // the backend reports ready_to_study=false in that window, so the gate must
  // still let them onto /student to see the graduation banner + migrate-now.
  const mayUseStudentShell =
    !!onboarding && (onboarding.ready_to_study || onboarding.school_read_only);

  useEffect(() => {
    if (isLoading || !onboarding) return;
    if (pathname.startsWith("/student/onboarding")) return;
    if (!mayUseStudentShell) {
      router.replace("/student/onboarding");
    }
  }, [isLoading, onboarding, pathname, router, mayUseStudentShell]);

  if (pathname.startsWith("/student/onboarding")) {
    return children;
  }

  if (isLoading || (onboarding && !mayUseStudentShell)) {
    return (
      <div className="flex min-h-[40vh] items-center justify-center">
        <p className="text-sm text-gray-500">Loading…</p>
      </div>
    );
  }

  return children;
}
