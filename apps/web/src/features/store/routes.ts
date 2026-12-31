export const STORE_ROUTES = {
  home: "/",
  products: "/productos",
  product: (slug: string) => `/productos/${slug}`,
  category: (slug: string) => `/categorias/${slug}`,
  cart: "/carrito",
  withdrawal: "/arrepentimiento",
  checkout: (locality: string) => `/checkout?localidad=${encodeURIComponent(locality)}`,
  order: (id: string, token: string) => `/pedido/${id}/${token}`,
} as const;
