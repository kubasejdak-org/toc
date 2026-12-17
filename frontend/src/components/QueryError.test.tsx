import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";
import { QueryError } from "./QueryError";

it("shows the reason as text and retries on request", async () => {
  const onRetry = vi.fn();
  render(<QueryError title="Could not load tasks" error={new Error("Cannot reach the server")} onRetry={onRetry} />);

  expect(screen.getByRole("alert")).toHaveTextContent("Could not load tasks: Cannot reach the server");
  await userEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(onRetry).toHaveBeenCalledOnce();
});
