"use client";

import { useCallback, useEffect, useState } from "react";

import * as vizuPayService from "../services/vizu-pay-service";
import type { Offer, OrderListResponse, PaymentCard, SubscriptionStatus } from "../types";

export function useVizuPay() {
  const [offers, setOffers] = useState<Offer[]>([]);
  const [paymentCards, setPaymentCards] = useState<PaymentCard[]>([]);
  const [status, setStatus] = useState<SubscriptionStatus | null>(null);
  const [orders, setOrders] = useState<OrderListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  // quiet: reload in place (no skeleton, so an open checkout keeps what the student typed and picked)
  const load = useCallback(async (quiet = false) => {
    if (!quiet) setLoading(true);
    setError(false);
    try {
      const [offersRes, cardsRes, statusRes, ordersRes] = await Promise.all([
        vizuPayService.getOffers(),
        vizuPayService.getPaymentCards(),
        vizuPayService.getStatus(),
        vizuPayService.getMyOrders(),
      ]);
      setOffers(offersRes);
      setPaymentCards(cardsRes);
      setStatus(statusRes);
      setOrders(ordersRes);
    } catch (err) {
      console.warn("Failed to load Angebote data:", err);
      if (!quiet) setError(true);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function submitOrder(input: vizuPayService.CreateOrderInput) {
    await vizuPayService.createOrder(input);
    await load();
  }

  async function cancelOrder(orderId: string) {
    await vizuPayService.cancelOrder(orderId);
    await load();
  }

  const reload = useCallback(() => load(true), [load]);

  return { offers, paymentCards, status, orders, loading, error, refetch: load, reload, submitOrder, cancelOrder };
}
