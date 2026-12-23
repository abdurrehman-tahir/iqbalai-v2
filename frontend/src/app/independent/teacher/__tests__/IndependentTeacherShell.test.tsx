import { describe, it, expect, vi } from "vitest";
import { screen } from "@testing-library/react";
import { IndependentTeacherShell } from "../IndependentTeacherShell";
import { renderWithQuery } from "@/test/helpers/render-admin";

vi.mock("next-intl", () => import("@/test/mocks/next-intl"));
vi.mock("next/navigation", () => ({
  usePathname: () => "/independent/teacher",
}));
vi.mock("@/hooks/use-current-user", () => ({
  useCurrentUser: () => ({
    user: { email: "teacher@test.com", role: "independent_teacher" },
    isLoading: false,
  }),
}));
vi.mock("../IndependentTeacherOnboardingGate", () => ({
  IndependentTeacherOnboardingGate: ({ children }: { children: React.ReactNode }) => children,
}));

describe("IndependentTeacherShell — T-266", () => {
  it("does not render a Subscription nav item", () => {
    renderWithQuery(
      <IndependentTeacherShell>
        <p>home</p>
      </IndependentTeacherShell>,
    );
    expect(screen.queryByRole("link", { name: "nav.subscription" })).not.toBeInTheDocument();
    expect(screen.queryByText(/subscription/i)).not.toBeInTheDocument();
  });
});
