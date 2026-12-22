import catalog from "./plan-catalog.json";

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

export function formatPlanPrice(plan: Plan): string {
    if (!plan.isPaid) return "Free";
    return `₹${plan.amountRupees.toLocaleString("en-IN")}`;
}
