import BrandenburgGate from "@/components/auth/brandenburg-gate";
import PageTransition from "@/components/motion/page-transition";

export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    // `auth-theme` (globals.css): white and orange in every theme of the visitor
    <main lang="uz" className="auth-theme relative flex min-h-screen items-center justify-center overflow-hidden bg-surface-bg px-4 py-6 sm:py-12">
      <div className="pointer-events-none absolute -left-32 -top-32 h-[420px] w-[420px] rounded-full bg-[#ff8a1e]/20 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-32 -right-32 h-[420px] w-[420px] rounded-full bg-[#ffc400]/20 blur-3xl" />

      <BrandenburgGate className="pointer-events-none absolute bottom-0 left-1/2 h-[220px] w-[720px] -translate-x-1/2 text-[#ea580c]/[0.08]" />

      <div className="relative z-10 w-full">
        <PageTransition>{children}</PageTransition>
      </div>
    </main>
  );
}
