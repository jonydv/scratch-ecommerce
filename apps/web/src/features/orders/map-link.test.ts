import { describe, expect, it } from "vitest";
import { mapLink } from "./map-link";

describe("mapLink", () => {
  it("searches the address within the province", () => {
    const link = new URL(mapLink("Los Álamos", "", "Carpintería"));

    expect(link.searchParams.get("query")).toBe("Los Álamos, Carpintería, San Luis, Argentina");
  });

  it("adds the number when there is one", () => {
    const link = new URL(mapLink("Ruta 1", "250", "Merlo"));

    expect(link.searchParams.get("query")).toContain("Ruta 1 250, Merlo");
  });
});
