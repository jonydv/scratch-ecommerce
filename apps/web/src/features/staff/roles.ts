import type { components } from "@/lib/api/schema";

export type Role = components["schemas"]["Role"];
export type Permission = components["schemas"]["Permission"];

/** A record, so that a new role in the API does not compile until it is listed here. */
const ALL_ROLES: Record<Role, true> = {
  admin: true,
  store_manager: true,
  catalog_manager: true,
  warehouse: true,
  support: true,
  finance: true,
};

export const ROLES = Object.keys(ALL_ROLES) as Role[];
