import Link from "next/link";

import Logo from "@/components/common/logo";
import HomeRedirect from "@/features/auth/components/home-redirect";
import IntroScreen from "@/features/intro/intro-screen";

export default function HomePage() {
  return (
    <>
      {/* on every entry to the site, the app or the installed web app; lies over the page below */}
      <IntroScreen />
      {/* "/" has no page of its own: a session goes to its panel, a guest to the sign-in page. The link is what stays without scripts */}
      <main className="flex min-h-screen flex-col items-center justify-center gap-5 bg-surface-bg px-4">
        <HomeRedirect />
        <Logo size={56} showText={false} />
        <Link href="/login" className="inline-flex min-h-11 items-center px-4">
          {/* colour on the child: globals.css `a { color: inherit }` beats utilities on the <a> */}
          <span className="text-sm font-semibold text-accent-blue">Kirish</span>
        </Link>
      </main>
    </>
  );
}
