"use client";

import { ReactNode, useState } from "react";
import { usePathname } from "next/navigation";
import { motion } from "framer-motion";

import { pageTransition } from "@/lib/motion";

/** A new page fades in. No exit animation on purpose: in the App Router the leaving wrapper already renders the NEW page, so waiting
 * for its exit mounted that page twice (about a second apart) and wiped whatever the visitor had typed in between. */
export default function PageTransition({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const [firstPath] = useState(pathname);
  const [moved, setMoved] = useState(false);
  if (!moved && pathname !== firstPath) setMoved(true); // the first page of a visit appears without an animation

  return (
    <motion.div key={pathname} variants={pageTransition} initial={moved ? "initial" : false} animate="animate">
      {children}
    </motion.div>
  );
}
