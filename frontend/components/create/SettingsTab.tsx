"use client";

import { Headset } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { FieldInfo } from "@/components/FieldInfo";
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from "@/components/ui/select";

interface SettingsTabProps {
    widgetPosition: string;
    onWidgetPositionChange: (value: string) => void;
    allowedOrigin: string;
    onAllowedOriginChange: (value: string) => void;
    humanChatEnabled: boolean;
    onHumanChatEnabledChange: (value: boolean) => void;
}

export function SettingsTab({
    widgetPosition,
    onWidgetPositionChange,
    allowedOrigin,
    onAllowedOriginChange,
    humanChatEnabled,
    onHumanChatEnabledChange,
}: SettingsTabProps) {
    return (
        <div className="space-y-6">
            <section aria-labelledby="widget-settings-title" className="space-y-4">
                <h3 id="widget-settings-title" className="text-sm font-semibold">Website widget</h3>
                <div className="grid gap-4 sm:grid-cols-2 sm:gap-5">
                    <div className="min-w-0 space-y-2">
                        <Label htmlFor="widget-position">
                            Widget position{" "}
                            <FieldInfo content="Where the chat widget launcher appears on your website." />
                        </Label>
                        <Select value={widgetPosition} onValueChange={onWidgetPositionChange}>
                            <SelectTrigger id="widget-position" className="h-10">
                                <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                                <SelectItem value="BOTTOM_RIGHT">Bottom Right</SelectItem>
                                <SelectItem value="BOTTOM_LEFT">Bottom Left</SelectItem>
                                <SelectItem value="CENTER">Center</SelectItem>
                            </SelectContent>
                        </Select>
                    </div>

                    <div className="min-w-0 space-y-2">
                        <Label htmlFor="allowed-origin">Allowed website origin</Label>
                        <Input
                            id="allowed-origin"
                            aria-describedby="allowed-origin-hint"
                            placeholder="https://example.com"
                            value={allowedOrigin}
                            onChange={(e) => onAllowedOriginChange(e.target.value)}
                            className="h-10"
                        />
                        <p id="allowed-origin-hint" className="text-xs leading-relaxed text-muted-foreground">
                            Enter comma-separated origins such as https://example.com. Leave blank for first-party previews only.
                        </p>
                    </div>
                </div>
            </section>

            <div className="flex items-start gap-3 rounded-xl border border-border bg-muted/25 p-3.5 sm:items-center sm:p-4">
                <Headset aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-brand sm:mt-0" />
                <div className="min-w-0 flex-1 space-y-1">
                    <Label htmlFor="human-live-chat">
                        Human live chat{" "}
                        <FieldInfo content="You'll hear an alarm and get a dashboard notification (Pro plan). If no one joins within 30 seconds, visitors see your fallback contact options." />
                    </Label>
                    <p id="human-live-chat-hint" className="text-xs leading-relaxed text-muted-foreground">
                        Allow visitors to request a chat with a real person.
                    </p>
                </div>
                <button
                    id="human-live-chat"
                    type="button"
                    role="switch"
                    aria-checked={humanChatEnabled}
                    aria-describedby="human-live-chat-hint"
                    onClick={() => onHumanChatEnabledChange(!humanChatEnabled)}
                    className={`inline-flex h-6 w-11 shrink-0 cursor-pointer items-center rounded-full transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring ${
                        humanChatEnabled ? "bg-emerald-600" : "bg-muted-foreground/55"
                    }`}
                >
                    <span
                        className={`inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform ${
                            humanChatEnabled ? "translate-x-6" : "translate-x-1"
                        }`}
                    />
                </button>
            </div>
        </div>
    );
}
