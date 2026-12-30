import { describe, expect, it } from "vitest";
import { formPoint, pointOf, roundPoint } from "./point";

describe("points", () => {
  it("keeps six decimals", () => {
    const rounded = roundPoint({ latitude: -32.50123456, longitude: -64.987 });

    expect(rounded).toEqual({ latitude: -32.501235, longitude: -64.987 });
  });

  it("is only a point with both", () => {
    expect(pointOf({ latitude: -32.5, longitude: null })).toBeUndefined();
    expect(pointOf({ latitude: 0, longitude: 0 })).toEqual({ latitude: 0, longitude: 0 });
  });

  it("reads the point of a form, or none", () => {
    const form = new FormData();

    expect(formPoint(form)).toEqual({ latitude: null, longitude: null });
    form.set("latitude", "-32.5");
    form.set("longitude", "-64.9");
    expect(formPoint(form)).toEqual({ latitude: -32.5, longitude: -64.9 });
  });
});
