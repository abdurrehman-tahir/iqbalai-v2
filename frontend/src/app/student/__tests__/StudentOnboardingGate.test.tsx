import { render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { describe, expect, it, vi, beforeEach } from "vitest";
import { StudentOnboardingGate } from "../StudentOnboardingGate";

const replace = vi.fn();
let pathname = "/student";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace }),
  usePathname: () => pathname,
}));

vi.mock("@/hooks/use-client-auth", () => ({
  useClientAuth: () => ({ mounted: true, token: "tok" }),
}));

const getOnboarding = vi.fn();

vi.mock("@/lib/api", () => ({
  studentOnboardingApi: {
    getOnboarding: (...args: unknown[]) => getOnboarding(...args),
  },
}));

function renderGate() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <StudentOnboardingGate>
        <p>student-home</p>
      </StudentOnboardingGate>
    </QueryClientProvider>
  );
}

describe("StudentOnboardingGate", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    pathname = "/student";
  });

  it("renders children when the student is ready to study", async () => {
    getOnboarding.mockResolvedValue({
      ready_to_study: true,
      school_read_only: false,
    });
    renderGate();
    expect(await screen.findByText("student-home")).toBeInTheDocument();
    expect(replace).not.toHaveBeenCalled();
  });

  it("lets a graduated school-read-only student stay on the dashboard", async () => {
    getOnboarding.mockResolvedValue({
      ready_to_study: false,
      school_read_only: true,
    });
    renderGate();
    expect(await screen.findByText("student-home")).toBeInTheDocument();
    expect(replace).not.toHaveBeenCalled();
  });

  it("redirects an incomplete profile to onboarding", async () => {
    getOnboarding.mockResolvedValue({
      ready_to_study: false,
      school_read_only: false,
    });
    renderGate();
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/student/onboarding"));
    expect(screen.queryByText("student-home")).not.toBeInTheDocument();
  });
});
