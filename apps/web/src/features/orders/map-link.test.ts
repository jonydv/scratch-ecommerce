import { describe, expect, it } from "vitest";
import { mapLink } from "./map-link";

const address = { street: "Los Álamos", street_number: "", locality_name: "Carpintería" };
const query = (link: string) => new URL(link).searchParams.get("query");

describe("mapLink", () => {
  it("searches the address within the province", () => {
    expect(query(mapLink(address))).toBe("Los Álamos, Carpintería, San Luis, Argentina");
  });

  it("adds the number when there is one", () => {
    expect(query(mapLink({ ...address, street_number: "250" }))).toContain("Los Álamos 250,");
  });

  it("goes to the marked point when there is one", () => {
    const marked = { ...address, latitude: -32.501, longitude: -64.987 };

    expect(query(mapLink(marked))).toBe("-32.501,-64.987");
  });
});
