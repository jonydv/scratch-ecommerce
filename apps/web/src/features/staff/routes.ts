export const STAFF_ROUTES = {
  home: "/backoffice",
  signIn: "/backoffice/ingresar",
  users: "/backoffice/usuarios",
  audit: "/backoffice/auditoria",
  promotions: "/backoffice/promociones",
  contents: "/backoffice/contenidos",
  localities: "/backoffice/localidades",
  waitingList: "/backoffice/lista-de-espera",
  categories: "/backoffice/categorias",
  products: "/backoffice/productos",
  newProduct: "/backoffice/productos/nuevo",
  product: (id: string) => `/backoffice/productos/${id}`,
} as const;
