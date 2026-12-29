export const STAFF_ROUTES = {
  home: "/backoffice",
  signIn: "/backoffice/ingresar",
  users: "/backoffice/usuarios",
  audit: "/backoffice/auditoria",
  categories: "/backoffice/categorias",
  products: "/backoffice/productos",
  newProduct: "/backoffice/productos/nuevo",
  product: (id: string) => `/backoffice/productos/${id}`,
} as const;
