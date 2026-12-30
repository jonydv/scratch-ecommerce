/** Page addresses, in Spanish because customers read them. The API builds two of them. */
export const ROUTES = {
  register: "/registro",
  login: "/ingresar",
  verifyEmail: "/verificar-email",
  forgotPassword: "/olvide-mi-contrasena",
  resetPassword: "/nueva-contrasena",
  account: "/mi-cuenta",
  google: "/ingresar/google",
  linkGoogle: "/ingresar/google/confirmar",
  confirmNewEmail: "/confirmar-email-nuevo",
  closeAccount: "/mi-cuenta/cerrar",
  orders: "/mi-cuenta/pedidos",
  addresses: "/mi-cuenta/direcciones",
} as const;
