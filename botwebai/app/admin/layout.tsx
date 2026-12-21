"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { authClient, useSession, signOut } from "@/lib/auth-client";
import { isAdminEmail } from "@/lib/admin";
import { BrandLogo } from "@/components/BrandLogo";
import { WorkspaceRouteContent } from "@/components/RouteTransition";
import { ThemeToggle } from "@/components/theme-toggle";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import {
    LogOut,
    Menu,
    Users,
    X,
} from "lucide-react";

export default function AdminLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    const router = useRouter();
    const pathname = usePathname();
    const { data: session, isPending } = useSession();
    const [sidebarOpen, setSidebarOpen] = useState(false);
    const [checked, setChecked] = useState(false);

    useEffect(() => {
        if (isPending) return;

        let cancelled = false;

        const gate = async () => {
            let current = session;
            if (!current) {
                const { data } = await authClient.getSession();
                if (cancelled) return;
                if (data) {
                    authClient.$store.notify("$sessionSignal");
                    current = data;
                }
            }

            if (!current) {
                router.replace("/login?callbackUrl=/admin");
                return;
            }

            if (!isAdminEmail(current.user.email)) {
                router.replace("/dashboard");
                return;
            }

            setChecked(true);
        };

        void gate();

        return () => {
            cancelled = true;
        };
    }, [session, isPending, router]);

    if (isPending || !checked || !session) {
        return (
            <div className="min-h-screen flex items-center justify-center bg-background">
                <div className="animate-pulse flex items-center gap-2 text-muted-foreground">
                    <BrandLogo className="size-8" label="BotWebAI" />
                    <span>Checking admin access...</span>
                </div>
            </div>
        );
    }

    const handleSignOut = async () => {
        await signOut();
        router.push("/login");
    };

    const navItems = [
        { href: "/admin", label: "Users", icon: Users },
    ];

    return (
        <div className="workspace-shell flex h-dvh overflow-hidden bg-background text-foreground">
            <aside
                className={`fixed inset-y-0 left-0 z-50 w-72 border-r border-border bg-secondary backdrop-blur transform transition-all duration-300 ease-in-out lg:translate-x-0 lg:relative lg:h-full ${sidebarOpen ? "translate-x-0" : "-translate-x-full"}`}
            >
                <div className="flex flex-col h-full">
                    <div className="flex items-center justify-between p-4 h-16">
                        <Link href="/admin" className="flex items-center gap-2 overflow-hidden shrink-0">
                            <BrandLogo className="size-8" label="BotWebAI" />
                            <span className="font-semibold text-lg tracking-tight">Admin</span>
                        </Link>
                        <Button
                            variant="ghost"
                            size="icon"
                            className="lg:hidden"
                            aria-label="Close sidebar"
                            onClick={() => setSidebarOpen(false)}
                        >
                            <X className="h-4 w-4" />
                        </Button>
                    </div>
                    <Separator className="bg-border" />

                    <nav aria-label="Workspace" className="flex-1 p-4 space-y-1">
                        {navItems.map((item) => {
                            const active =
                                item.href === "/admin"
                                    ? pathname === "/admin" || pathname.startsWith("/admin/users")
                                    : pathname.startsWith(item.href);
                            return (
                                <Link
                                    key={item.href}
                                    href={item.href}
                                    aria-current={active ? "page" : undefined}
                                    className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors ${active
                                        ? "bg-brand-surface text-brand"
                                        : "text-muted-foreground hover:bg-accent hover:text-foreground"
                                        }`}
                                    onClick={() => setSidebarOpen(false)}
                                >
                                    <item.icon className="h-4 w-4 shrink-0" />
                                    <span>{item.label}</span>
                                </Link>
                            );
                        })}
                    </nav>

                    <div className="p-4 space-y-3">
                        <Separator className="bg-border" />
                        <div className="flex items-center gap-3 rounded-xl border border-border bg-card px-3 py-2">
                            <div className="w-8 h-8 rounded-full flex items-center justify-center bg-brand-surface text-xs font-semibold text-brand shrink-0">
                                {session.user.name?.charAt(0)?.toUpperCase() || "A"}
                            </div>
                            <div className="flex-1 min-w-0">
                                <p className="text-sm font-medium truncate">{session.user.name}</p>
                                <p className="text-xs text-muted-foreground truncate">
                                    {session.user.email}
                                </p>
                            </div>
                        </div>
                        <Button
                            variant="ghost"
                            className="w-full justify-start gap-3 rounded-xl text-muted-foreground hover:bg-accent hover:text-foreground"
                            onClick={handleSignOut}
                        >
                            <LogOut className="h-4 w-4 shrink-0" />
                            <span>Sign out</span>
                        </Button>
                    </div>
                </div>
            </aside>

            {sidebarOpen && (
                <div
                    className="fixed inset-0 z-40 bg-black/50 lg:hidden"
                    onClick={() => setSidebarOpen(false)}
                />
            )}

            <div className="flex h-full min-w-0 flex-1 flex-col overflow-hidden">
                <header className="h-16 border-b border-border flex items-center justify-between px-4 sm:px-6 bg-background/90 backdrop-blur shrink-0 z-30">
                    <Button
                        variant="ghost"
                        size="icon"
                        className="lg:hidden"
                        aria-label="Open sidebar"
                        aria-expanded={sidebarOpen}
                        onClick={() => setSidebarOpen(true)}
                    >
                        <Menu className="h-5 w-5" />
                    </Button>
                    <span className="ml-3 flex-1 text-sm font-semibold lg:ml-0">Administration</span>
                    <ThemeToggle />
                </header>

                <WorkspaceRouteContent>{children}</WorkspaceRouteContent>
            </div>
        </div>
    );
}
