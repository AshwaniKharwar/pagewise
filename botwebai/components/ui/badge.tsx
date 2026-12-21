"use client";

import * as React from "react";
import { cn } from "@/lib/utils";

function Badge({
    className,
    variant = "default",
    ...props
}: React.HTMLAttributes<HTMLDivElement> & {
    variant?: "default" | "secondary" | "destructive" | "outline";
}) {
    const variantClasses = {
        default: "bg-brand-surface text-brand",
        secondary: "bg-secondary text-secondary-foreground",
        destructive: "bg-destructive text-destructive-foreground",
        outline: "border-border text-foreground",
    };

    return (
        <div
            className={cn(
                "inline-flex items-center rounded-full border border-transparent px-2.5 py-0.5 text-xs font-semibold",
                variantClasses[variant],
                className
            )}
            {...props}
        />
    );
}

export { Badge };
