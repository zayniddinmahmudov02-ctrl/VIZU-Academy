export interface CurrentUser {
  id: string;
  email: string;
  username: string;
  firstName: string | null;
  lastName: string | null;
  phoneNumber: string | null;
  country: string | null;
  profileImage: string | null;
  preferredLanguage: string;
  isActive: boolean;
  isVerified: boolean;
  isBanned: boolean;
  suspendedUntil: string | null;
  role: string;
  createdAt: string;
  /** admin-created teacher account: an own password must be set first (Admin → Team) */
  mustChangePassword: boolean;
  /** phone verification (Telegram / SMS): null = not verified */
  phoneVerifiedAt: string | null;
  /** server switch on and this account not verified: only /verify-phone works until it is */
  phoneVerificationRequired: boolean;
}
