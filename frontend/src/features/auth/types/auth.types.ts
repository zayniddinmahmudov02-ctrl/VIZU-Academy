/** `identifier` = e-mail address OR phone number (the login). */
export interface LoginRequest {
  identifier: string;
  password: string;
  /** "Angemeldet bleiben": long (30 d) vs short (24 h) server session. */
  remember_me?: boolean;
}

export interface RegisterRequest {
  full_name: string;
  identifier: string;
  password: string;
  password_confirm: string;
  /** required by the server for an e-mail account while phone verification is mandatory */
  phone_number?: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  /** mandatory phone verification: false = only /verify-phone works until the number is confirmed */
  phone_verified?: boolean;
  phone_verification_required?: boolean;
}

export interface UserResponse {
  id: string;
  email: string;
  username: string;
  login_phone?: string | null;
}

export interface VerifyAdminPasswordRequest {
  password: string;
}

export interface JwtPayload {
  sub: string;
  email: string;
  role: string;
  iat: number;
  exp: number;
}
