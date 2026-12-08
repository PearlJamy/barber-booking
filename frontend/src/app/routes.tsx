import type { RouteObject } from "react-router";

import { NotFound } from "./NotFound";
import { PageLoading } from "./PageLoading";
import { siteRoutes } from "../site/routes";

export const routes: RouteObject[] = [
  {
    id: "root",
    HydrateFallback: PageLoading,
    children: [
      ...siteRoutes,
      {
        path: "/admin",
        lazy: async () => {
          const { AdminLayout } = await import("../admin/AdminLayout");
          return { Component: AdminLayout };
        },
        children: [
          {
            index: true,
            lazy: async () => ({ Component: (await import("../admin/pages")).JournalPage }),
          },
          {
            path: "barbers",
            lazy: async () => ({ Component: (await import("../admin/pages")).BarbersPage }),
          },
          {
            path: "services",
            lazy: async () => ({ Component: (await import("../admin/pages")).ServicesPage }),
          },
          {
            path: "stats",
            lazy: async () => ({ Component: (await import("../admin/pages")).StatsPage }),
          },
        ],
      },
      { path: "*", element: <NotFound /> },
    ],
  },
];
