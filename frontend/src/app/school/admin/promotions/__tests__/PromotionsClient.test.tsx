import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { ReactElement } from "react";
import { PromotionsClient } from "../PromotionsClient";

vi.mock("next-intl", () => import("@/test/mocks/next-intl"));

const listMock = vi.fn();
const approveMock = vi.fn();
const rejectMock = vi.fn();

vi.mock("@/hooks/use-client-auth", () => ({
  useClientAuth: () => ({ mounted: true, token: "tok" }),
}));

vi.mock("@/lib/api", () => ({
  promotionsApi: {
    list: (...a: unknown[]) => listMock(...a),
    approve: (...a: unknown[]) => approveMock(...a),
    reject: (...a: unknown[]) => rejectMock(...a),
  },
  ApiError: class ApiError extends Error {
    constructor(public status: number) {
      super("api");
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
  listMock.mockResolvedValue([
    {
      id: "req-1",
      initiating_grade_id: "grade-9",
      exclusion_list: ["stu-1"],
      status: "pending_approval",
    },
  ]);
  approveMock.mockResolvedValue({ id: "req-1", status: "approved" });
  rejectMock.mockResolvedValue({ id: "req-1", status: "rejected" });
});

describe("PromotionsClient", () => {
  it("lists pending requests and approves", async () => {
    const user = userEvent.setup();
    renderWithClient(<PromotionsClient />);
    await waitFor(() => expect(screen.getByTestId("promotion-row-req-1")).toBeInTheDocument());
    await user.click(screen.getByTestId("approve-req-1"));
    await waitFor(() => expect(approveMock).toHaveBeenCalledWith("tok", "req-1"));
  });

  it("shows empty state", async () => {
    listMock.mockResolvedValueOnce([]);
    renderWithClient(<PromotionsClient />);
    expect(await screen.findByText("empty_title")).toBeInTheDocument();
  });
});
