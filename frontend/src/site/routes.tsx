import type { RouteObject } from "react-router";

import { BarberPage } from "./BarberPage";
import { BookingPage } from "./BookingPage";
import { SiteLayout } from "./SiteLayout";

export const siteRoutes: RouteObject[] = [
  {
    path: "/",
    element: <SiteLayout />,
    children: [
      { index: true, element: <BookingPage /> },
      { path: "barber/:slug", element: <BarberPage /> },
      {
        path: "my",
        lazy: async () => ({ Component: (await import("./my/MyBookingsPage")).MyBookingsPage }),
      },
    ],
  },
];
