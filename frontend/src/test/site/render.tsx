import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";

import { routes } from "../../app/routes";
import { server } from "../server";
import { NOW } from "./fixtures";
import { siteHandlers } from "./handlers";

export function newQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: { queries: { retry: false, staleTime: 30_000 }, mutations: { retry: false } },
  });
}

/** Renders the real route tree at `path` with the default site API mocked and the clock pinned. */
export function renderSite(path: string) {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(NOW);
  server.use(...siteHandlers);
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  const client = newQueryClient();
  render(
    <QueryClientProvider client={client}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
  return { router, client };
}

afterEach(() => {
  vi.useRealTimers();
});
