"use client";

import { useMemo, useState } from "react";
import { Check, Loader2, X } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from "@/components/ui/select";
import { WORLD_LANGUAGES } from "@/lib/languages";
import { useDebouncedValue } from "@/lib/use-debounced-value";
import { FallbackContactPicker } from "@/components/FallbackContactPicker";
import { FieldInfo } from "@/components/FieldInfo";
import type { FallbackContactEntry } from "@/lib/fallback-contact";

type BotNameStatus = "idle" | "checking" | "available" | "taken";

interface IdentityTabProps {
    name: string;
    onNameChange: (value: string) => void;
    botName: string;
    onBotNameChange: (value: string) => void;
    botNameStatus: BotNameStatus;
    botNameHint?: string;
    description: string;
    onDescriptionChange: (value: string) => void;
    systemPrompt: string;
    onSystemPromptChange: (value: string) => void;
    defaultLanguage: string;
    onDefaultLanguageChange: (value: string) => void;
    fallbackContacts: FallbackContactEntry[];
    fallbackContactError: string | null;
    onFallbackContactsChange: (contacts: FallbackContactEntry[]) => void;
}

export function IdentityTab({
    name,
    onNameChange,
    botName,
    onBotNameChange,
    botNameStatus,
    botNameHint,
    description,
    onDescriptionChange,
    systemPrompt,
    onSystemPromptChange,
    defaultLanguage,
    onDefaultLanguageChange,
    fallbackContacts,
    fallbackContactError,
    onFallbackContactsChange,
}: IdentityTabProps) {
    const [languageQuery, setLanguageQuery] = useState("");
    const debouncedLanguageQuery = useDebouncedValue(languageQuery, 250);

    const filteredLanguages = useMemo(() => {
        const query = debouncedLanguageQuery.trim().toLowerCase();
        if (!query) {
            return WORLD_LANGUAGES;
        }

        return WORLD_LANGUAGES.filter(
            (language) =>
                language.name.toLowerCase().includes(query) ||
                language.code.toLowerCase().includes(query)
        );
    }, [debouncedLanguageQuery]);

    const languageOptions = useMemo(() => {
        const hasSelected = filteredLanguages.some(
            (language) => language.name === defaultLanguage
        );

        if (hasSelected || !defaultLanguage.trim()) {
            return filteredLanguages;
        }

        return [{ code: "custom", name: defaultLanguage }, ...filteredLanguages];
    }, [defaultLanguage, filteredLanguages]);

    return (
        <div className="space-y-6">
            <section aria-labelledby="assistant-profile" className="space-y-4">
                <h3 id="assistant-profile" className="text-sm font-semibold">Assistant profile</h3>
                <div className="grid gap-4 sm:grid-cols-2 sm:gap-5">
                    <div className="min-w-0 space-y-2">
                        <Label htmlFor="assistant-name">
                            Assistant name <span className="text-destructive">*</span>{" "}
                            <FieldInfo content="The display name of your assistant shown to visitors in the chat widget and on its public page." />
                        </Label>
                        <Input
                            id="assistant-name"
                            placeholder="My Company Support"
                            value={name}
                            onChange={(e) => onNameChange(e.target.value)}
                            className="h-10"
                        />
                    </div>
                    <div className="min-w-0 space-y-2">
                        <Label htmlFor="bot-name">
                            Bot name <span className="text-destructive">*</span>{" "}
                            <FieldInfo content="A unique lowercase identifier (letters, numbers and hyphens only) used in your assistant's public URL, e.g. /bot/mycompanybot. It must be unique and at least 3 characters." />
                        </Label>
                        <div className="relative">
                            <Input
                                id="bot-name"
                                placeholder="mycompanybot"
                                value={botName}
                                onChange={(e) =>
                                    onBotNameChange(
                                        e.target.value
                                            .toLowerCase()
                                            .replace(/[^a-z0-9-]/g, "")
                                    )
                                }
                                aria-invalid={botNameStatus === "taken" || (botName.length > 0 && botName.length < 3)}
                                aria-describedby="bot-name-feedback"
                                className="h-10 pr-10 aria-invalid:border-destructive! aria-invalid:ring-destructive/30"
                            />
                            <div className="absolute right-3 top-1/2 -translate-y-1/2">
                                {botNameStatus === "checking" && (
                                    <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />
                                )}
                                {botNameStatus === "available" && (
                                    <Check className="h-4 w-4 text-green-500" />
                                )}
                                {botNameStatus === "taken" && (
                                    <X className="h-4 w-4 text-destructive" />
                                )}
                            </div>
                        </div>
                        <div id="bot-name-feedback" aria-live="polite" className="space-y-1">
                            {botNameStatus === "taken" && (
                                <p className="text-xs text-destructive">
                                    Bot name already taken. Please choose another.
                                </p>
                            )}
                            {botName && botName.length < 3 && (
                                <p className="text-xs text-destructive">
                                    Bot name must be at least 3 characters.
                                </p>
                            )}
                            {botNameHint && botNameStatus !== "taken" && (
                                <p className="text-xs wrap-anywhere text-muted-foreground">{botNameHint}</p>
                            )}
                            {botNameStatus === "checking" && (
                                <p className="flex items-center text-xs text-muted-foreground">
                                    <Loader2 className="mr-1.5 h-3 w-3 animate-spin" /> Checking
                                    availability...
                                </p>
                            )}
                            {botNameStatus === "available" && (
                                <p className="flex items-center text-xs text-emerald-700 dark:text-emerald-400">
                                    <Check className="mr-1.5 h-3 w-3" /> Bot name is available!
                                </p>
                            )}
                        </div>
                    </div>
                </div>
                <div className="space-y-2">
                    <Label htmlFor="description">
                        Business description{" "}
                        <FieldInfo content="A brief description of your business or website. This helps the AI understand the context it is answering questions about." />
                    </Label>
                    <Textarea
                        id="description"
                        placeholder="A brief description of your business or website..."
                        value={description}
                        onChange={(e) => onDescriptionChange(e.target.value)}
                        rows={3}
                    />
                </div>
            </section>

            <section aria-labelledby="assistant-responses" className="space-y-4 border-t border-border pt-6">
                <h3 id="assistant-responses" className="text-sm font-semibold">AI responses</h3>
                <div className="space-y-2">
                    <Label htmlFor="system-prompt">
                        System prompt{" "}
                        <FieldInfo content="Instructions that define how the AI behaves, its tone, boundaries and how it should respond to users. This takes priority over the assistant's default behaviour." />
                    </Label>
                    <Textarea
                        id="system-prompt"
                        placeholder="Instructions for the AI assistant..."
                        value={systemPrompt}
                        onChange={(e) => onSystemPromptChange(e.target.value)}
                        rows={4}
                    />
                </div>

                <div className="space-y-2">
                    <Label htmlFor="language-search">
                        Default response language{" "}
                        <FieldInfo content="Visitors can still get replies in the language they use. Press Enter to set a custom language." />
                    </Label>
                    <div className="grid gap-2 sm:grid-cols-2">
                        <Input
                            id="language-search"
                            aria-label="Search response languages"
                            placeholder="Search languages"
                            value={languageQuery}
                            onChange={(e) => setLanguageQuery(e.target.value)}
                            onKeyDown={(e) => {
                                if (e.key === "Enter") {
                                    const customValue = languageQuery.trim();
                                    if (customValue) {
                                        e.preventDefault();
                                        onDefaultLanguageChange(customValue);
                                    }
                                }
                            }}
                            className="h-10"
                        />
                        <Select
                            value={defaultLanguage}
                            onValueChange={onDefaultLanguageChange}
                        >
                            <SelectTrigger aria-label="Default response language" className="h-10">
                                <SelectValue placeholder="Select a default language" />
                            </SelectTrigger>
                            <SelectContent>
                                {languageOptions.length > 0 ? (
                                    languageOptions.map((language) => (
                                        <SelectItem key={language.code} value={language.name}>
                                            {language.name} ({language.code})
                                        </SelectItem>
                                    ))
                                ) : (
                                    <SelectItem value={defaultLanguage} disabled>
                                        No language match found
                                    </SelectItem>
                                )}
                            </SelectContent>
                        </Select>
                    </div>
                </div>
            </section>

            <div className="rounded-xl border border-border bg-muted/25 p-3.5 sm:p-4">
                <FallbackContactPicker
                    contacts={fallbackContacts}
                    error={fallbackContactError}
                    onChange={onFallbackContactsChange}
                />
            </div>
        </div>
    );
}
