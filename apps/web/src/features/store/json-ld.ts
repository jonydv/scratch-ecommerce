import type { StoreProduct } from "./data";

const CENTS_PER_PESO = 100;

/** What search engines read about a product (schema.org). */
export function productJsonLd(product: StoreProduct): string {
  const data = {
    "@context": "https://schema.org",
    "@type": "Product",
    name: product.name,
    description: product.description_text,
    ...(product.brand && { brand: { "@type": "Brand", name: product.brand } }),
    offers: product.variants.map((variant) => ({
      "@type": "Offer",
      price: (variant.price_cents / CENTS_PER_PESO).toFixed(2),
      priceCurrency: "ARS",
      availability: `https://schema.org/${variant.available ? "InStock" : "OutOfStock"}`,
    })),
  };
  // Escaped so that a "</script>" inside a text cannot end the element.
  return JSON.stringify(data).replaceAll("<", "\\u003c");
}
