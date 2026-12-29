/** Page addresses, in Spanish because customers read them. The API builds two of them. */
export const ROUTES = {
  register: "/registro",
  login: "/ingresar",
  verifyEmail: "/verificar-email",
  forgotPassword: "/olvide-mi-contrasena",
  resetPassword: "/nueva-contrasena",
  account: "/mi-cuenta",
  confirmNewEmail: "/confirmar-email-nuevo",
  closeAccount: "/mi-cuenta/cerrar",
} as const;
