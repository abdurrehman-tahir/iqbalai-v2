import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { ReactElement } from "react";
import { PromoteModal } from "../PromoteModal";

vi.mock("next-intl", () => import("@/test/mocks/next-intl"));

const listRosterMock = vi.fn();
const createMock = vi.fn();

vi.mock("@/lib/api", () => ({
  promotionsApi: {
    listRoster: (...a: unknown[]) => listRosterMock(...a),
    create: (...a: unknown[]) => createMock(...a),
  },
  ApiError: class ApiError extends Error {
    constructor(
      public status: number,
      public code = "CONFLICT",
      message = "conflict"
    ) {
      super(message);
    }
  },
}));

function renderWithClient(ui: ReactElement) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(<QueryClientProvider client={qc}>{ui}</QueryClientProvider>);
}

beforeEach(() => {
  vi.clearAllMocks();
  listRosterMock.mockResolvedValue([
    {
      student_user_id: "stu-1",
      display_name: "Alice",
      email: "alice@test.com",
      section_id: "sec-a",
    },
    {
      student_user_id: "stu-2",
      display_name: "Bob",
      email: "bob@test.com",
      section_id: "sec-a",
    },
  ]);
  createMock.mockResolvedValue({
    id: "req-1",
    status: "pending_approval",
    exclusion_list: ["stu-1"],
  });
});

describe("PromoteModal", () => {
  it("loads roster, checks held-back students, and submits", async () => {
    const user = userEvent.setup();
    renderWithClient(
      <PromoteModal
        open
        onClose={() => undefined}
        gradeId="grade-9"
        gradeName="Grade 9"
        token="tok"
      />
    );

    await waitFor(() => expect(screen.getByText("Alice")).toBeInTheDocument());
    await user.click(screen.getByLabelText(/Alice/i));
    await user.click(screen.getByRole("button", { name: "submit" }));

    await waitFor(() =>
      expect(createMock).toHaveBeenCalledWith("tok", "grade-9", {
        initiating_grade_id: "grade-9",
        exclusion_list: ["stu-1"],
      })
    );
    expect(await screen.findByText("success")).toBeInTheDocument();
  });

  it("shows empty state when roster is empty", async () => {
    listRosterMock.mockResolvedValueOnce([]);
    renderWithClient(
      <PromoteModal
        open
        onClose={() => undefined}
        gradeId="grade-9"
        gradeName="Grade 9"
        token="tok"
      />
    );
    expect(await screen.findByText("empty_title")).toBeInTheDocument();
  });

  it("shows error state when roster fails", async () => {
    listRosterMock.mockRejectedValueOnce(new Error("boom"));
    renderWithClient(
      <PromoteModal
        open
        onClose={() => undefined}
        gradeId="grade-9"
        gradeName="Grade 9"
        token="tok"
      />
    );
    expect(await screen.findByText("roster_error")).toBeInTheDocument();
  });
});
