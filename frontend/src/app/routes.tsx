import type { RouteObject } from "react-router";

import { NotFound } from "./NotFound";
import { PageLoading } from "./PageLoading";
import { SiteLayout } from "../site/SiteLayout";
import { BookingPage } from "../site/BookingPage";

export const routes: RouteObject[] = [
  {
    id: "root",
    HydrateFallback: PageLoading,
    children: [
      {
        path: "/",
        element: <SiteLayout />,
        children: [{ index: true, element: <BookingPage /> }],
      },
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
