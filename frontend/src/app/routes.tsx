import type { RouteObject } from "react-router";

import { adminRoute } from "../admin/routes";
import { NotFound } from "./NotFound";
import { PageLoading } from "./PageLoading";
import { siteRoutes } from "../site/routes";

export const routes: RouteObject[] = [
  {
    id: "root",
    HydrateFallback: PageLoading,
    children: [...siteRoutes, adminRoute, { path: "*", element: <NotFound /> }],
  },
];
