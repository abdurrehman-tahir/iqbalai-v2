import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { NextIntlClientProvider } from "next-intl";
import { GraduationApprovalsClient } from "../GraduationApprovalsClient";

const approve = vi.fn();
const adminListRequests = vi.fn();

vi.mock("@/lib/api", () => ({
  graduationApi: {
    adminListRequests: (...args: unknown[]) => adminListRequests(...args),
    adminApprove: (...args: unknown[]) => approve(...args),
  },
}));

vi.mock("@/hooks/use-client-auth", () => ({
  useClientAuth: () => ({ mounted: true, token: "tok" }),
}));

const messages = {
  school_admin: {
    graduation: {
      title: "Graduation approvals",
      subtitle: "Approve",
      error: "Failed",
      retry: "Retry",
      empty_title: "Empty",
      empty_description: "None",
      student_label: "Student {id}",
      pending_hint: "Pending",
      approve: "Approve",
      generic_error: "Error",
    },
  },
};

function renderClient() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <NextIntlClientProvider locale="en" messages={messages}>
        <GraduationApprovalsClient />
      </NextIntlClientProvider>
    </QueryClientProvider>
  );
}

describe("GraduationApprovalsClient", () => {
  beforeEach(() => {
    adminListRequests.mockReset();
    approve.mockReset();
    adminListRequests.mockResolvedValue([
      {
        id: "gr-1",
        student_user_id: "stu-1",
        school_id: "school-1",
        requested_by_user_id: "coord-1",
        status: "pending",
        requested_at: new Date().toISOString(),
      },
    ]);
    approve.mockResolvedValue({ id: "gr-1", status: "approved" });
  });

  it("lists pending and approves", async () => {
    const user = userEvent.setup();
    renderClient();
    expect(await screen.findByTestId("graduation-approve-row-gr-1")).toBeInTheDocument();
    await user.click(screen.getByTestId("graduation-approve-gr-1"));
    await waitFor(() => expect(approve).toHaveBeenCalledWith("tok", "gr-1"));
  });
});
