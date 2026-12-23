import { describe, it, expect, vi } from "vitest";
import { screen } from "@testing-library/react";
import { IndependentStudentShell } from "../IndependentStudentShell";
import { renderWithQuery } from "@/test/helpers/render-admin";

vi.mock("next-intl", () => import("@/test/mocks/next-intl"));
vi.mock("next/navigation", () => ({
  usePathname: () => "/independent/student",
}));
vi.mock("@/hooks/use-current-user", () => ({
  useCurrentUser: () => ({
    user: { email: "student@test.com", role: "independent_student" },
    isLoading: false,
  }),
}));
vi.mock("../IndependentStudentOnboardingGate", () => ({
  IndependentStudentOnboardingGate: ({ children }: { children: React.ReactNode }) => children,
}));

describe("IndependentStudentShell — T-266", () => {
  it("does not render a Subscription nav item", () => {
    renderWithQuery(
      <IndependentStudentShell>
        <p>home</p>
      </IndependentStudentShell>,
    );
    expect(screen.queryByRole("link", { name: "nav.subscription" })).not.toBeInTheDocument();
    expect(screen.queryByText(/subscription/i)).not.toBeInTheDocument();
  });
});
