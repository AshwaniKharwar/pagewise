"use client";

import { use, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import { RouteSkeleton } from "@/components/RouteSkeleton";
import {
    ConversationsWhatsAppView,
    type VisitorEntry,
} from "@/components/conversations/ConversationsWhatsAppView";

interface ConversationListResponse {
    bot: {
        id: string;
        name: string;
        botName: string;
    };
    visitors: VisitorEntry[];
}

export default function ConversationsBotLayout({
    children,
    params,
}: {
    children: React.ReactNode;
    params: Promise<{ id: string }>;
}) {
    const { id } = use(params);
    const routeParams = useParams<{ id: string; visitorId?: string }>();
    const [result, setResult] = useState<{ id: string; data: ConversationListResponse | null } | null>(null);

    useEffect(() => {
        let cancelled = false;

        void api
            .getAdminConversations(id)
            .then((response: ConversationListResponse) => {
                if (!cancelled) setResult({ id, data: response });
            })
            .catch((error) => {
                console.error("Failed to fetch conversations:", error);
                if (!cancelled) setResult({ id, data: null });
            });

        return () => {
            cancelled = true;
        };
    }, [id]);

    if (result?.id !== id) {
        return <RouteSkeleton />;
    }

    const { data } = result;
    let selectedVisitorId = routeParams.visitorId;
    if (selectedVisitorId) {
        try {
            selectedVisitorId = decodeURIComponent(selectedVisitorId);
        } catch {
            // keep raw param if decoding fails
        }
    }

    return (
        <>
            <ConversationsWhatsAppView
                botId={id}
                botName={data?.bot.name || "Conversations"}
                botHandle={data?.bot.botName}
                visitors={data?.visitors || []}
                selectedVisitorId={selectedVisitorId}
            />
            {/* Route segments stay for URL/history; UI lives in the persistent layout above. */}
            <div hidden>{children}</div>
        </>
    );
}
