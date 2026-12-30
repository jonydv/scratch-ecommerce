const MAPS_SEARCH = "https://www.google.com/maps/search/?api=1&query=";
const PROVINCE = "San Luis, Argentina";

/**
 * Opens the address in Google Maps. It is only as good as the address: many houses have
 * no number, until the customer can mark a pin. Google gets the address when it is opened.
 */
export function mapLink(street: string, number: string, locality: string) {
  const address = [[street, number].filter(Boolean).join(" "), locality, PROVINCE].join(", ");
  return `${MAPS_SEARCH}${encodeURIComponent(address)}`;
}
