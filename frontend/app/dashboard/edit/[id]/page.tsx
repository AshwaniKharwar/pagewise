"use client";

import { useEffect, useState, use } from "react";
import { api } from "@/lib/api";
import { RouteSkeleton } from "@/components/RouteSkeleton";
import {
    AssistantForm,
    type AssistantFormBot,
} from "@/components/AssistantForm";

export default function EditAssistantPage({
    params,
}: {
    params: Promise<{ id: string }>;
}) {
    const { id } = use(params);
    const [bot, setBot] = useState<AssistantFormBot | null>(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchBot = async () => {
            try {
                const data = await api.getBot(id);
                setBot(data);
            } catch (error) {
                console.error("Failed to fetch bot:", error);
            } finally {
                setLoading(false);
            }
        };
        fetchBot();
    }, [id]);

    if (loading) {
        return <RouteSkeleton />;
    }

    if (!bot) {
        return (
            <div className="text-center py-16">
                <p className="text-muted-foreground">Assistant not found</p>
            </div>
        );
    }

    return <AssistantForm mode="edit" initialBot={bot} />;
}
