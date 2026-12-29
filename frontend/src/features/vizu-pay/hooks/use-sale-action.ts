"use client";

import { useQuery } from "@tanstack/react-query";

import { getSaleAction } from "../services/vizu-pay-service";

/** The time-limited offer running right now, or null. One shared query for the banner and the price badges. */
export function useSaleAction() {
  return useQuery({ queryKey: ["vizu-pay", "action"], queryFn: getSaleAction, staleTime: 60_000, retry: 1 });
}
