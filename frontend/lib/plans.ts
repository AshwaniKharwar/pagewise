import catalog from "../../backend/app/plans.json";

export type PlanId = "FREE" | "STARTER" | "PRO";
export type PaidPlanId = "STARTER" | "PRO";

export type Plan = {
    id: PlanId;
    name: string;
    description: string;
    amountRupees: number;
    amountPaise: number;
    interval: "month";
    popular?: boolean;
    maxBots: number;
    maxConversations: number;
    showBranding: boolean;
    isPaid: boolean;
    features: string[];
};

export const PLANS = catalog as Plan[];

const PLAN_MAP = Object.fromEntries(PLANS.map((plan) => [plan.id, plan])) as Record<
    PlanId,
    Plan
>;

export function isPlanId(value: unknown): value is PlanId {
    return value === "FREE" || value === "STARTER" || value === "PRO";
}

export function isPaidPlanId(value: unknown): value is PaidPlanId {
    return value === "STARTER" || value === "PRO";
}

export function getPlan(planId: PlanId): Plan {
    return PLAN_MAP[planId];
}

export function formatPlanPrice(plan: Plan): string {
    if (!plan.isPaid) return "Free";
    return `₹${plan.amountRupees.toLocaleString("en-IN")}`;
}

export function addBillingPeriod(from: Date, months = 1): Date {
    const next = new Date(from);
    next.setMonth(next.getMonth() + months);
    return next;
}
