import { pointOf } from "@/features/location/point";

const MAPS_SEARCH = "https://www.google.com/maps/search/?api=1&query=";
const PROVINCE = "San Luis, Argentina";

type Address = {
  street: string;
  street_number: string;
  locality_name: string;
  latitude?: number | null;
  longitude?: number | null;
};

/**
 * Opens the place in Google Maps: the marked point when there is one, or else the typed
 * address, which is only approximate. Google gets it when the link is opened.
 */
export function mapLink(address: Address) {
  const point = pointOf(address);
  const street = [address.street, address.street_number].filter(Boolean).join(" ");
  const query = point
    ? `${point.latitude},${point.longitude}`
    : [street, address.locality_name, PROVINCE].join(", ");
  return `${MAPS_SEARCH}${encodeURIComponent(query)}`;
}
