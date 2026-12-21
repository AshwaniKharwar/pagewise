"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { RouteSkeleton } from "@/components/RouteSkeleton";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Check, Copy, Loader2, RefreshCw } from "lucide-react";

type BotApiKeyRecord = {
    id: string;
    name: string;
    botName: string;
    widgetApiKey: string;
    updatedAt: string;
};

export default function ProfilePage() {
    const [records, setRecords] = useState<BotApiKeyRecord[]>([]);
    const [loading, setLoading] = useState(true);
    const [regeneratingId, setRegeneratingId] = useState<string | null>(null);
    const [copiedValue, setCopiedValue] = useState<string | null>(null);

    useEffect(() => {
        const load = async () => {
            try {
                const apiKeys = await api.getBotApiKeys();
                setRecords(apiKeys);
            } catch (error) {
                console.error("Failed to load profile data:", error);
            } finally {
                setLoading(false);
            }
        };

        load();
    }, []);

    const getEmbedCode = (record: BotApiKeyRecord) => {
        const apiUrl = window.location.origin;
        return `<script src="${apiUrl}/api/widget/widget.js" data-bot="${record.botName}" data-api-key="${record.widgetApiKey}"></script>`;
    };

    const copyText = async (key: string, value: string) => {
        await navigator.clipboard.writeText(value);
        setCopiedValue(key);
        setTimeout(() => setCopiedValue(null), 2000);
    };

    const regenerate = async (record: BotApiKeyRecord) => {
        setRegeneratingId(record.id);
        try {
            const updated = await api.regenerateBotApiKey(record.id);
            setRecords((prev) =>
                prev.map((item) =>
                    item.id === record.id
                        ? {
                            ...item,
                            widgetApiKey: updated.widgetApiKey,
                            updatedAt: updated.updatedAt,
                        }
                        : item
                )
            );
        } catch (error) {
            console.error("Failed to regenerate API key:", error);
        } finally {
            setRegeneratingId(null);
        }
    };

    if (loading) {
        return <RouteSkeleton />;
    }

    return (
        <div className="space-y-7">
            <div className="rounded-3xl border border-border bg-secondary p-5 sm:p-6">
                <p className="text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">
                    Dashboard
                </p>
                <h1 className="text-3xl font-semibold tracking-tight">Profile</h1>
                <p className="text-muted-foreground mt-1">
                    Manage widget API keys for your assistants.
                </p>
            </div>

            {records.length === 0 ? (
                <Card className="border-dashed border-border bg-card">
                    <CardHeader>
                        <CardTitle>No assistants yet</CardTitle>
                        <CardDescription>
                            Create an assistant first to get an API key-enabled widget embed script.
                        </CardDescription>
                    </CardHeader>
                </Card>
            ) : (
                <div className="space-y-4">
                    {records.map((record) => (
                        <Card key={record.id} className="rounded-3xl border-border bg-card">
                            <CardHeader className="pb-3">
                                <div className="flex items-start justify-between gap-3">
                                    <div>
                                        <CardTitle className="text-lg">{record.name}</CardTitle>
                                        <CardDescription className="text-muted-foreground">@{record.botName}</CardDescription>
                                    </div>
                                    <Badge variant="secondary" className="rounded-full border border-border bg-brand-surface text-brand">Widget API Key</Badge>
                                </div>
                            </CardHeader>
                            <CardContent className="space-y-3">
                                <div className="space-y-2">
                                    <p className="text-xs font-medium text-muted-foreground">Current API Key</p>
                                    <div className="flex gap-2">
                                        <Input readOnly value={record.widgetApiKey} className="border-border bg-card" />
                                        <Button
                                            type="button"
                                            variant="outline"
                                            size="icon"
                                            onClick={() => copyText(`key:${record.id}`, record.widgetApiKey)}
                                        >
                                            {copiedValue === `key:${record.id}` ? (
                                                <Check className="h-4 w-4" />
                                            ) : (
                                                <Copy className="h-4 w-4" />
                                            )}
                                        </Button>
                                    </div>
                                </div>

                                <div className="space-y-2">
                                    <p className="text-xs font-medium text-muted-foreground">Embed Script</p>
                                    <div className="relative">
                                        <pre className="p-3 pr-12 bg-black/[0.04] dark:bg-white/[0.07] rounded-md overflow-x-auto text-xs text-muted-foreground whitespace-pre-wrap break-all">
                                            <code>{getEmbedCode(record)}</code>
                                        </pre>
                                        <Button
                                            type="button"
                                            variant="secondary"
                                            size="icon"
                                            className="absolute top-2 right-2 h-7 w-7"
                                            onClick={() => copyText(`embed:${record.id}`, getEmbedCode(record))}
                                        >
                                            {copiedValue === `embed:${record.id}` ? (
                                                <Check className="h-4 w-4" />
                                            ) : (
                                                <Copy className="h-4 w-4" />
                                            )}
                                        </Button>
                                    </div>
                                </div>

                                <div className="pt-1">
                                    <Button
                                        type="button"
                                        variant="outline"
                                        className="gap-2 rounded-full border-border bg-card"
                                        onClick={() => regenerate(record)}
                                        disabled={regeneratingId === record.id}
                                    >
                                        {regeneratingId === record.id ? (
                                            <Loader2 className="h-4 w-4 animate-spin" />
                                        ) : (
                                            <RefreshCw className="h-4 w-4" />
                                        )}
                                        Regenerate API Key
                                    </Button>
                                </div>
                            </CardContent>
                        </Card>
                    ))}
                </div>
            )}
        </div>
    );
}
