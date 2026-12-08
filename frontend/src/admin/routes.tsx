import type { RouteObject } from "react-router";

export const adminRoute: RouteObject = {
  path: "/admin",
  children: [
    {
      path: "login",
      lazy: async () => ({ Component: (await import("./auth/LoginPage")).LoginPage }),
    },
    {
      lazy: async () => ({ Component: (await import("./auth/AdminShell")).AdminShell }),
      children: [
        {
          index: true,
          lazy: async () => ({ Component: (await import("./journal/JournalPage")).JournalPage }),
        },
        {
          path: "barbers",
          lazy: async () => ({ Component: (await import("./barbers/BarbersPage")).BarbersPage }),
        },
        {
          path: "barbers/:barberId",
          lazy: async () => ({
            Component: (await import("./barbers/SchedulePage")).SchedulePage,
          }),
        },
        {
          path: "services",
          lazy: async () => ({
            Component: (await import("./services/ServicesPage")).ServicesPage,
          }),
        },
        {
          path: "stats",
          lazy: async () => ({ Component: (await import("./stats/StatsPage")).StatsPage }),
        },
      ],
    },
  ],
};
