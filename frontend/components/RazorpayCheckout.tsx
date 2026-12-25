"use client";

import { useState } from "react";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
    Dialog,
    DialogClose,
    DialogContent,
    DialogDescription,
    DialogFooter,
    DialogHeader,
    DialogTitle,
    DialogTrigger,
} from "@/components/ui/dialog";
import { api } from "@/lib/api";
import type { PaidPlanId } from "@/lib/plans";

type RazorpayCheckoutProps = {
    planId: PaidPlanId;
    currency?: string;
    description?: string;
    label?: string;
    starterUpgrade?: { price: string; paidThrough?: string };
    name?: string;
    prefill?: {
        name?: string;
        email?: string;
        contact?: string;
    };
    onSuccess?: (result: {
        subscriptionId?: string;
        paymentId: string;
        planId?: PaidPlanId;
        planName?: string;
        currentPeriodEnd?: string;
        message: string;
    }) => void;
    onError?: (message: string) => void;
    onDismiss?: () => void;
    className?: string;
    disabled?: boolean;
};

type RazorpaySuccessResponse = {
    razorpay_payment_id: string;
    razorpay_subscription_id: string;
    razorpay_signature: string;
};

type RazorpayFailureResponse = {
    error: {
        code?: string;
        description?: string;
        reason?: string;
        source?: string;
        step?: string;
    };
};

type RazorpayOptions = {
    key: string;
    name: string;
    description?: string;
    subscription_id: string;
    prefill?: RazorpayCheckoutProps["prefill"];
    theme?: { color?: string };
    handler: (response: RazorpaySuccessResponse) => void;
    modal?: {
        ondismiss?: () => void;
    };
};

type RazorpayInstance = {
    open: () => void;
    on: (
        event: "payment.failed",
        callback: (response: RazorpayFailureResponse) => void
    ) => void;
};

declare global {
    interface Window {
        Razorpay?: new (options: RazorpayOptions) => RazorpayInstance;
    }
}

let razorpayScriptPromise: Promise<void> | null = null;

function loadRazorpayScript() {
    if (typeof window === "undefined") {
        return Promise.reject(new Error("Razorpay can only load in the browser"));
    }

    if (window.Razorpay) {
        return Promise.resolve();
    }

    if (razorpayScriptPromise) {
        return razorpayScriptPromise;
    }

    razorpayScriptPromise = new Promise<void>((resolve, reject) => {
        const script = document.createElement("script");
        script.src = "https://checkout.razorpay.com/v1/checkout.js";
        script.async = true;
        script.onload = () => resolve();
        script.onerror = () => {
            razorpayScriptPromise = null;
            reject(new Error("Failed to load Razorpay checkout"));
        };
        document.body.appendChild(script);
    });

    return razorpayScriptPromise;
}

export function RazorpayCheckout({
    planId,
    description = "Pagewise monthly subscription",
    label = "Subscribe",
    starterUpgrade,
    name = "Pagewise",
    prefill,
    onSuccess,
    onError,
    onDismiss,
    className,
    disabled = false,
}: RazorpayCheckoutProps) {
    const [loading, setLoading] = useState(false);
    const [showUpgrade, setShowUpgrade] = useState(false);
    const [status, setStatus] = useState<string | null>(null);
    const [error, setError] = useState<string | null>(null);

    const handlePay = async () => {
        setLoading(true);
        setError(null);
        setStatus(null);

        try {
            await loadRazorpayScript();

            if (!window.Razorpay) {
                throw new Error("Razorpay checkout is unavailable");
            }

            const order = await api.createOrder({ planId, replaceStarter: !!starterUpgrade });

            if (!order?.subscription_id) {
                throw new Error("Failed to create monthly subscription");
            }

            const key = order.keyId;
            if (!key) {
                throw new Error("Razorpay key is not configured");
            }

            const rzp = new window.Razorpay({
                key,
                name,
                description,
                subscription_id: order.subscription_id,
                prefill,
                theme: { color: "#121212" },
                handler: async (response) => {
                    try {
                        setStatus("Verifying subscription...");
                        const verified = await api.verifyPayment({
                            razorpay_subscription_id:
                                response.razorpay_subscription_id,
                            razorpay_payment_id: response.razorpay_payment_id,
                            razorpay_signature: response.razorpay_signature,
                        });
                        setStatus(verified.message || "Subscription active");
                        onSuccess?.(verified);
                    } catch (verifyError: unknown) {
                        const message =
                            verifyError instanceof Error
                                ? verifyError.message
                                : "Payment verification failed";
                        setError(message);
                        onError?.(message);
                    } finally {
                        setLoading(false);
                    }
                },
                modal: {
                    ondismiss: () => {
                        setLoading(false);
                        setStatus(null);
                        setError("Payment cancelled");
                        onDismiss?.();
                    },
                },
            });

            rzp.on("payment.failed", (response) => {
                const message =
                    response?.error?.description ||
                    response?.error?.reason ||
                    "Payment failed";
                setLoading(false);
                setError(message);
                onError?.(message);
            });

            rzp.open();
        } catch (payError: unknown) {
            const message =
                payError instanceof Error ? payError.message : "Unable to start payment";
            setError(message);
            onError?.(message);
            setLoading(false);
        }
    };

    const checkoutButton = (
        <Button
            type="button"
            onClick={starterUpgrade ? undefined : handlePay}
            disabled={loading || disabled}
            className={className}
        >
            {loading ? (
                <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Processing...
                </>
            ) : (
                label
            )}
        </Button>
    );

    return (
        <div className="space-y-2">
            {starterUpgrade ? (
                <Dialog open={showUpgrade} onOpenChange={setShowUpgrade}>
                    <DialogTrigger asChild>{checkoutButton}</DialogTrigger>
                    <DialogContent className="w-[calc(100%-2rem)] max-w-md gap-5">
                        <DialogHeader className="pr-5 text-left">
                            <DialogTitle className="text-xl">Upgrade to Pro</DialogTitle>
                            <DialogDescription>
                                Pro starts as soon as Razorpay verifies your payment.
                            </DialogDescription>
                        </DialogHeader>
                        <div className="rounded-xl border border-border bg-secondary p-4">
                            <div className="flex items-baseline justify-between gap-4">
                                <span className="text-sm font-medium">Due today</span>
                                <span className="text-2xl font-semibold tabular-nums">
                                    {starterUpgrade.price}
                                </span>
                            </div>
                            <p className="mt-1 text-sm text-muted-foreground">
                                Billed monthly. No Starter credit applies.
                            </p>
                        </div>
                        <p className="text-sm leading-relaxed text-muted-foreground">
                            Continuing turns off Starter auto-renewal. If you leave
                            checkout without paying, you’ll keep Starter access until{" "}
                            {starterUpgrade.paidThrough || "the end of your paid period"}.
                        </p>
                        <DialogFooter className="gap-2 sm:space-x-0">
                            <DialogClose asChild>
                                <Button type="button" variant="outline" className="rounded-xl">
                                    Go back
                                </Button>
                            </DialogClose>
                            <Button
                                type="button"
                                className="rounded-xl"
                                disabled={loading || disabled}
                                onClick={() => {
                                    setShowUpgrade(false);
                                    void handlePay();
                                }}
                            >
                                Continue to Razorpay
                            </Button>
                        </DialogFooter>
                    </DialogContent>
                </Dialog>
            ) : checkoutButton}
            {status && (
                <p className="text-sm text-emerald-700 dark:text-emerald-400">{status}</p>
            )}
            {error && (
                <p className="text-sm text-red-600 dark:text-red-400">{error}</p>
            )}
        </div>
    );
}
