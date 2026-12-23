import { describe, it, expect, vi, beforeEach } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { SubscriptionTiersClient } from "../SubscriptionTiersClient";
import { renderWithQuery } from "@/test/helpers/render-admin";

vi.mock("next-intl", () => import("@/test/mocks/next-intl"));
vi.mock("@/hooks/use-client-auth", () => ({
  useClientAuth: () => ({ mounted: true, token: "tok" }),
}));

const mockList = vi.fn();
const mockDeprecate = vi.fn();
vi.mock("@/lib/api", () => ({
  subscriptionsApi: {
    list: (...a: unknown[]) => mockList(...a),
    create: vi.fn(),
    update: vi.fn(),
    deprecate: (...a: unknown[]) => mockDeprecate(...a),
    delete: vi.fn(),
  },
  ApiError: class ApiError extends Error {},
}));

beforeEach(() => vi.clearAllMocks());

describe("SubscriptionTiersClient — four UI states (T-235)", () => {
  it("loading shows heading", () => {
    mockList.mockReturnValue(new Promise(() => {}));
    renderWithQuery(<SubscriptionTiersClient />);
    expect(screen.getByRole("heading", { level: 1 })).toBeInTheDocument();
  });

  it("error state", async () => {
    mockList.mockRejectedValue(new Error("x"));
    renderWithQuery(<SubscriptionTiersClient />);
    await waitFor(() => expect(screen.getByText("error")).toBeInTheDocument());
  });

  it("empty state", async () => {
    mockList.mockResolvedValue([]);
    renderWithQuery(<SubscriptionTiersClient />);
    await waitFor(() => expect(screen.getByText("empty.title")).toBeInTheDocument());
  });

  it("success lists tiers", async () => {
    mockList.mockResolvedValue([
      {
        id: "tier-1",
        name: "School Basic",
        slug: "school-basic",
        description: null,
        applies_to: "school",
        pricing_monthly_pkr: 5000,
        caps: {},
        is_active: true,
        created_at: "2026-01-01T00:00:00Z",
      },
    ]);
    renderWithQuery(<SubscriptionTiersClient />);
    await waitFor(() => expect(screen.getByText("School Basic")).toBeInTheDocument());
  });

  it("deprecate asks for confirmation and is not a silent delete", async () => {
    const user = userEvent.setup();
    mockList.mockResolvedValue([
      {
        id: "tier-1",
        name: "School Basic",
        slug: "school-basic",
        description: null,
        applies_to: "school",
        pricing_monthly_pkr: 5000,
        caps: {},
        is_active: true,
        created_at: "2026-01-01T00:00:00Z",
      },
    ]);
    mockDeprecate.mockResolvedValue({ id: "tier-1", is_active: false });
    renderWithQuery(<SubscriptionTiersClient />);
    await waitFor(() => expect(screen.getByText("School Basic")).toBeInTheDocument());

    expect(screen.queryByText("actions.delete")).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "actions.deprecate" }));
    expect(screen.getByText("deprecate_modal.title")).toBeInTheDocument();
    expect(mockDeprecate).not.toHaveBeenCalled();

    await user.click(screen.getByRole("button", { name: "deprecate_modal.confirm" }));
    await waitFor(() => expect(mockDeprecate).toHaveBeenCalledWith("tok", "tier-1"));
  });
});
