export const STORE_ROUTES = {
  home: "/",
  products: "/productos",
  product: (slug: string) => `/productos/${slug}`,
  category: (slug: string) => `/categorias/${slug}`,
  cart: "/carrito",
} as const;
