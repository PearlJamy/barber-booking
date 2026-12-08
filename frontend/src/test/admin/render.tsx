import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { configure, render } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { HttpHandler } from "msw";
import { createMemoryRouter, RouterProvider } from "react-router";

import { adminRoute } from "../../admin/routes";
import type { StaffRole } from "../../api/types";
import { server } from "../server";
import { createDb, type Db } from "./db";
import { adminHandlers } from "./handlers";

// Lazy admin chunks are transformed on first use, which can be slow on a cold run.
configure({ asyncUtilTimeout: 3000 });

interface Options {
  role?: StaffRole | null;
  setup?: (db: Db) => void;
  /** Handlers that take precedence over the in-memory admin API. */
  overrides?: HttpHandler[];
}

export function renderAdmin(path: string, { role = "owner", setup, overrides = [] }: Options = {}) {
  const db = createDb(role);
  setup?.(db);
  server.use(...overrides, ...adminHandlers(db));
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  const router = createMemoryRouter(
    [{ id: "root", HydrateFallback: () => null, children: [adminRoute] }],
    { initialEntries: [path] },
  );
  render(
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
  return { db, router, user: userEvent.setup() };
}
