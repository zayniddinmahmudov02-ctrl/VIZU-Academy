"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm, useWatch, type FieldErrors } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { AlertCircle, Eye, EyeOff } from "lucide-react";

import Button from "@/components/ui/button";
import Input from "@/components/ui/input";
import { useTranslation } from "@/lib/i18n/use-translation";

import { loginUrl, readNextParam, verifyPhoneUrl } from "@/lib/auth-redirect";
import { saveRefreshToken, saveToken } from "@/lib/token";

import { useLogin } from "../hooks/use-login";
import { useRegister } from "../hooks/use-register";
import { COUNTRY_CODES, composePhone } from "@/features/verification/utils/verification-utils";

import { getAuthErrorKey } from "../utils/get-error-message";
import { registerSchema, RegisterFormData } from "../validation/register.schema";

export default function RegisterForm() {
  const router = useRouter();
  const { t } = useTranslation();
  const registerMutation = useRegister();
  const loginMutation = useLogin();

  const [formError, setFormError] = useState<string | null>(null);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [country, setCountry] = useState("998");
  const [nationalPhone, setNationalPhone] = useState("");
  const [phoneErrorKey, setPhoneErrorKey] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    control,
    formState: { errors },
  } = useForm<RegisterFormData>({
    resolver: zodResolver(registerSchema),
  });

  // An e-mail account may give its phone number now (optional; a phone number as login already is one)
  const needsPhone = (useWatch({ control, name: "identifier" }) ?? "").includes("@");

  /** A required field left empty: one summary line above the fields too. */
  function onInvalid(fields: FieldErrors<RegisterFormData>) {
    setFormError(Object.values(fields).some((f) => f?.message === "auth.errRequired") ? "auth.errAllRequired" : null);
  }

  async function onSubmit(data: RegisterFormData) {
    setFormError(null);
    setPhoneErrorKey(null);

    const identifier = data.identifier.trim();
    let phone: string | undefined;
    // the phone number of an e-mail account is optional (verification can be skipped); when given it must be valid
    if (identifier.includes("@") && nationalPhone.trim()) {
      const composed = composePhone(country, nationalPhone);
      if (!composed) {
        setPhoneErrorKey("verify.errPhoneInvalid");
        return;
      }
      phone = composed;
    }
    try {
      await registerMutation.mutateAsync({
        full_name: `${data.firstName.trim()} ${data.lastName.trim()}`,
        identifier,
        password: data.password,
        password_confirm: data.confirmPassword,
        ...(phone ? { phone_number: phone } : {}),
      });
    } catch (error) {
      const key = getAuthErrorKey(error, "auth.errRegisterFailed");
      if (key === "verify.errPhoneRequired" || key === "verify.errPhoneInvalid") setPhoneErrorKey(key);
      else setFormError(key);
      return;
    }

    // The account is active immediately (no confirmation code): log straight in.
    try {
      const tokens = await loginMutation.mutateAsync({ identifier, password: data.password });
      saveToken(tokens.access_token, true);
      saveRefreshToken(tokens.refresh_token, true);
      // back to the page that sent the visitor here (?next=, e.g. a video invitation), else the dashboard
      const next = readNextParam();
      // a new account is offered the verification page once (it has a skip button); no verification is mandatory
      router.push(tokens.phone_verification_required || tokens.phone_verified === false ? verifyPhoneUrl(next) : (next ?? "/dashboard"));
    } catch {
      const next = readNextParam();
      router.push(next ? loginUrl(next) : "/login");
    }
  }

  return (
    <form onSubmit={handleSubmit(onSubmit, onInvalid)} noValidate className="space-y-5">
      {formError && (
        <div role="alert" className="flex items-start gap-2 rounded-xl bg-danger/10 px-4 py-3 text-sm text-danger">
          <AlertCircle size={16} className="mt-0.5 shrink-0" />
          <span>{t(formError)}</span>
        </div>
      )}

      <div className="grid gap-5 sm:grid-cols-2">
        <div>
          <label className="mb-2 block text-sm font-medium text-text-primary">{t("auth.firstName")}</label>
          <Input autoComplete="given-name" placeholder={t("auth.firstName")} error={!!errors.firstName} {...register("firstName")} />
          {errors.firstName && <p className="mt-2 text-sm text-danger">{t(errors.firstName.message ?? "")}</p>}
        </div>
        <div>
          <label className="mb-2 block text-sm font-medium text-text-primary">{t("auth.lastName")}</label>
          <Input autoComplete="family-name" placeholder={t("auth.lastName")} error={!!errors.lastName} {...register("lastName")} />
          {errors.lastName && <p className="mt-2 text-sm text-danger">{t(errors.lastName.message ?? "")}</p>}
        </div>
      </div>

      <div>
        <label className="mb-2 block text-sm font-medium text-text-primary">{t("auth.identifier")}</label>
        <Input
          type="text"
          inputMode="email"
          autoComplete="username"
          autoCapitalize="none"
          spellCheck={false}
          placeholder={t("auth.identifierPlaceholder")}
          error={!!errors.identifier}
          {...register("identifier")}
        />
        {errors.identifier ? (
          <p className="mt-2 text-sm text-danger">{t(errors.identifier.message ?? "")}</p>
        ) : (
          <p className="mt-2 text-xs text-text-muted">{t("auth.identifierHint")}</p>
        )}
      </div>

      {needsPhone && (
        <div data-testid="register-phone-field">
          <label htmlFor="register-phone-input" className="mb-2 block text-sm font-medium text-text-primary">{t("verify.regPhoneLabel")}</label>
          <div className="flex gap-2">
            <select
              aria-label={t("verify.countryCode")}
              value={country}
              onChange={(e) => setCountry(e.target.value)}
              className="h-11 w-[8.5rem] shrink-0 rounded-input bg-surface-card px-2 text-sm text-text-primary shadow-sm ring-1 ring-surface-border outline-none focus:ring-2 focus:ring-accent-blue/50"
              data-testid="register-country"
            >
              {COUNTRY_CODES.map((c) => (
                <option key={c.code} value={c.code}>
                  {c.label}
                </option>
              ))}
            </select>
            <Input
              id="register-phone-input"
              type="tel"
              inputMode="tel"
              autoComplete="tel-national"
              placeholder={t("verify.phonePlaceholder")}
              value={nationalPhone}
              onChange={(e) => setNationalPhone(e.target.value)}
              error={!!phoneErrorKey}
              className="min-w-0 flex-1"
              data-testid="register-phone"
            />
          </div>
          {phoneErrorKey ? (
            <p className="mt-2 text-sm text-danger" role="alert">{t(phoneErrorKey)}</p>
          ) : (
            <p className="mt-2 text-xs text-text-muted">
              {t("verify.regPhoneHint")}{" "}
              <Link href="/privacy" className="underline hover:text-text-primary" data-testid="register-privacy-link">
                {t("verify.privacyLink")}
              </Link>
            </p>
          )}
        </div>
      )}

      <div>
        <label className="mb-2 block text-sm font-medium text-text-primary">{t("auth.password")}</label>
        <div className="relative">
          <Input
            type={showPassword ? "text" : "password"}
            placeholder={t("auth.password")}
            error={!!errors.password}
            className="pr-11"
            {...register("password")}
          />
          <button
            type="button"
            onClick={() => setShowPassword((v) => !v)}
            className="absolute inset-y-0 right-0 flex w-11 items-center justify-center text-text-muted hover:text-text-secondary"
            tabIndex={-1}
            aria-label={showPassword ? t("auth.hidePassword") : t("auth.showPassword")}
          >
            {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
          </button>
        </div>
        {errors.password ? (
          <p className="mt-2 text-sm text-danger">{t(errors.password.message ?? "")}</p>
        ) : (
          <p className="mt-2 text-xs text-text-muted">{t("auth.passwordHint")}</p>
        )}
      </div>

      <div>
        <label className="mb-2 block text-sm font-medium text-text-primary">
          {t("auth.passwordConfirm")}
        </label>
        <div className="relative">
          <Input
            type={showConfirmPassword ? "text" : "password"}
            placeholder={t("auth.passwordRepeatPlaceholder")}
            error={!!errors.confirmPassword}
            className="pr-11"
            {...register("confirmPassword")}
          />
          <button
            type="button"
            onClick={() => setShowConfirmPassword((v) => !v)}
            className="absolute inset-y-0 right-0 flex w-11 items-center justify-center text-text-muted hover:text-text-secondary"
            tabIndex={-1}
            aria-label={showConfirmPassword ? t("auth.hidePassword") : t("auth.showPassword")}
          >
            {showConfirmPassword ? <EyeOff size={17} /> : <Eye size={17} />}
          </button>
        </div>
        {errors.confirmPassword && (
          <p className="mt-2 text-sm text-danger">{t(errors.confirmPassword.message ?? "")}</p>
        )}
      </div>

      <Button type="submit" fullWidth disabled={registerMutation.isPending || loginMutation.isPending}>
        {registerMutation.isPending || loginMutation.isPending ? t("auth.registering") : t("auth.createAccount")}
      </Button>
    </form>
  );
}
