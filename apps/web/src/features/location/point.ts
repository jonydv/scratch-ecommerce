export type Point = { latitude: number; longitude: number };

/** About eleven centimetres, more than any phone or finger can tell. */
const DECIMALS = 6;

export function roundPoint({ latitude, longitude }: Point): Point {
  return {
    latitude: Number(latitude.toFixed(DECIMALS)),
    longitude: Number(longitude.toFixed(DECIMALS)),
  };
}

/** What the API gives, with both or neither. */
export function pointOf(address: {
  latitude?: number | null;
  longitude?: number | null;
}): Point | undefined {
  const { latitude, longitude } = address;
  return latitude == null || longitude == null ? undefined : { latitude, longitude };
}

/** The point a form carries, ready for the API. */
export function formPoint(form: FormData) {
  const latitude = form.get("latitude");
  const longitude = form.get("longitude");
  return latitude && longitude
    ? { latitude: Number(latitude), longitude: Number(longitude) }
    : { latitude: null, longitude: null };
}
