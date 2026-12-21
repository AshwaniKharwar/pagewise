"use client";

import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { DEFAULT_BOT_LANGUAGE } from "@/lib/languages";
import { Button } from "@/components/ui/button";
import {
    Card,
    CardContent,
    CardDescription,
    CardFooter,
    CardHeader,
} from "@/components/ui/card";
import {
    normalizeFallbackContacts,
    parseBotFallbackContacts,
    type FallbackContactEntry,
} from "@/lib/fallback-contact";
import { AssistantPreview } from "@/components/create/AssistantPreview";
import { IdentityTab } from "@/components/create/IdentityTab";
import { AppearanceTab } from "@/components/create/AppearanceTab";
import {
    KnowledgeTab,
    type KnowledgeSource,
} from "@/components/create/KnowledgeTab";
import { SettingsTab } from "@/components/create/SettingsTab";
import { TooltipProvider } from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";
import {
    ArrowLeft,
    ArrowRight,
    BookOpen,
    Check,
    Loader2,
    Palette,
    Settings,
    User,
} from "lucide-react";

type TabId = "identity" | "appearance" | "knowledge" | "settings";

const TABS: { id: TabId; label: string; title?: string; icon: typeof User }[] = [
    { id: "identity", label: "Identity", icon: User },
    { id: "appearance", label: "Appearance", icon: Palette },
    { id: "knowledge", label: "Knowledge", title: "Knowledge base", icon: BookOpen },
    { id: "settings", label: "Settings", icon: Settings },
];

export interface AssistantFormBot {
    id: string;
    name: string;
    botName: string;
    description: string | null;
    systemPrompt: string;
    defaultLanguage: string;
    mode: string;
    widgetPosition: string;
    allowedOrigin: string | null;
    logo: string | null;
    themeColor: string | null;
    logoBgColor?: string | null;
    widgetLogo?: string | null;
    widgetLogoBgColor?: string | null;
    welcomeTitle: string | null;
    welcomeSubtitle: string | null;
    quickQuestions: string | null;
    teaserMessage: string | null;
    teaserDelay: number | null;
    fallbackContacts?: unknown;
    humanChatEnabled?: boolean;
    knowledgeSources?: Array<{
        id: string;
        type: string;
        name: string | null;
        content?: string | null;
    }>;
}

interface AssistantFormProps {
    mode: "create" | "edit";
    initialBot?: AssistantFormBot;
}

export function AssistantForm({ mode, initialBot }: AssistantFormProps) {
    const isEdit = mode === "edit";
    const router = useRouter();
    const headerRef = useRef<HTMLDivElement>(null);
    const contentRef = useRef<HTMLDivElement>(null);
    const sectionRef = useRef<HTMLElement>(null);
    const sectionHeadingRef = useRef<HTMLHeadingElement>(null);
    const previousTabRef = useRef<TabId>("identity");
    const [activeTab, setActiveTab] = useState<TabId>("identity");
    const [loading, setLoading] = useState(false);
    const [creatingBot, setCreatingBot] = useState(false);
    const [knowledgeGateError, setKnowledgeGateError] = useState<string | null>(
        null
    );

    useLayoutEffect(() => {
        const header = headerRef.current;
        const content = contentRef.current;
        if (!header || !content) return;

        const syncPreviewTop = () => {
            const headerHeight = header.getBoundingClientRect().height;
            const contentPadding = getComputedStyle(content).paddingTop;
            content.style.setProperty(
                "--assistant-preview-top",
                `calc(${headerHeight}px + ${contentPadding})`
            );
        };

        syncPreviewTop();
        const observer = new ResizeObserver(syncPreviewTop);
        observer.observe(header, { box: "border-box" });
        return () => observer.disconnect();
    }, []);

    useLayoutEffect(() => {
        if (previousTabRef.current === activeTab) return;

        previousTabRef.current = activeTab;
        sectionHeadingRef.current?.focus({ preventScroll: true });
        sectionRef.current?.scrollIntoView({ block: "start" });
    }, [activeTab]);

    // Identity
    const [name, setName] = useState("");
    const [botName, setBotName] = useState("");
    const [botNameStatus, setBotNameStatus] = useState<
        "idle" | "checking" | "available" | "taken"
    >("idle");
    const [description, setDescription] = useState("");
    const [systemPrompt, setSystemPrompt] = useState(
        "Answer users politely and help them understand our services."
    );
    const [defaultLanguage, setDefaultLanguage] = useState(DEFAULT_BOT_LANGUAGE);
    const [fallbackContacts, setFallbackContacts] = useState<
        FallbackContactEntry[]
    >([]);
    const [fallbackContactError, setFallbackContactError] = useState<
        string | null
    >(null);

    // Appearance
    const [logo, setLogo] = useState<string | null>(null);
    const [persistedLogo, setPersistedLogo] = useState<string | null>(null);
    const [themeColor, setThemeColor] = useState("#2563eb");
    const [logoBgColor, setLogoBgColor] = useState("#ffffff");
    const [widgetLogo, setWidgetLogo] = useState<string | null>(null);
    const [persistedWidgetLogo, setPersistedWidgetLogo] = useState<string | null>(null);
    const [widgetLogoBgColor, setWidgetLogoBgColor] = useState("#2678FF");
    const [welcomeTitle, setWelcomeTitle] = useState("");
    const [welcomeSubtitle, setWelcomeSubtitle] = useState("");
    const [quickQuestions, setQuickQuestions] = useState(
        "What do you do?,How can you help me?,Tell me more"
    );
    const [teaserMessage, setTeaserMessage] = useState("");
    const [teaserDelay, setTeaserDelay] = useState(5);

    // Settings
    const [widgetPosition, setWidgetPosition] = useState("BOTTOM_RIGHT");
    const [allowedOrigin, setAllowedOrigin] = useState("");
    const [humanChatEnabled, setHumanChatEnabled] = useState(false);

    // Knowledge
    const [createdBotId, setCreatedBotId] = useState<string | null>(null);
    const [knowledgeSources, setKnowledgeSources] = useState<KnowledgeSource[]>(
        []
    );
    const [uploading, setUploading] = useState(false);

    // Populate from an existing bot in edit mode
    useEffect(() => {
        if (!isEdit || !initialBot) return;
        const bot = initialBot;
        setName(bot.name);
        setBotName(bot.botName);
        setBotNameStatus("idle");
        setDescription(bot.description || "");
        setSystemPrompt(bot.systemPrompt);
        setDefaultLanguage(bot.defaultLanguage || DEFAULT_BOT_LANGUAGE);
        setWidgetPosition(bot.widgetPosition);
        setAllowedOrigin(bot.allowedOrigin || "");
        setHumanChatEnabled(Boolean(bot.humanChatEnabled));
        setLogo(bot.logo || null);
        setPersistedLogo(bot.logo || null);
        setThemeColor(bot.themeColor || "#2563eb");
        setLogoBgColor(bot.logoBgColor || "#ffffff");
        setWidgetLogo(bot.widgetLogo || null);
        setPersistedWidgetLogo(bot.widgetLogo || null);
        // Old default was #ffffff which makes the shared SVG look blank — normalize to shared blue
        {
            const raw = bot.widgetLogoBgColor || "#2678FF";
            const normalized = raw.trim().toLowerCase();
            setWidgetLogoBgColor(
                !bot.widgetLogo && (normalized === "#fff" || normalized === "#ffffff")
                    ? "#2678FF"
                    : raw
            );
        }
        setWelcomeTitle(bot.welcomeTitle || "");
        setWelcomeSubtitle(bot.welcomeSubtitle || "");
        setQuickQuestions(
            bot.quickQuestions ||
            "What do you do?,How can you help me?,Tell me more"
        );
        setTeaserMessage(bot.teaserMessage || "");
        setTeaserDelay(bot.teaserDelay ?? 5);
        setFallbackContacts(parseBotFallbackContacts(bot));
        setFallbackContactError(null);
        setCreatedBotId(bot.id);
        setKnowledgeSources(
            (bot.knowledgeSources ?? []).map((s) => ({
                id: s.id,
                type: s.type,
                name: s.name || "Unnamed",
                content: s.content ?? undefined,
            }))
        );
    }, [isEdit, initialBot]);

    // Check bot name availability with debounce
    const checkBotName = useCallback(
        async (value: string) => {
            const originalSlug = isEdit ? initialBot?.botName : undefined;
            if (value === originalSlug || value.length < 3) {
                setBotNameStatus("idle");
                return;
            }
            setBotNameStatus("checking");
            try {
                const result = await api.checkBotName(
                    value,
                    isEdit ? initialBot?.id : undefined
                );
                setBotNameStatus(result.available ? "available" : "taken");
            } catch {
                setBotNameStatus("idle");
            }
        },
        [isEdit, initialBot]
    );

    useEffect(() => {
        const timer = setTimeout(() => {
            if (botName.length >= 3) {
                checkBotName(botName);
            }
        }, 500);
        return () => clearTimeout(timer);
    }, [botName, checkBotName]);

    const slugValid = botName.trim().length >= 3;
    const slugTaken = botNameStatus === "taken";
    const slugChecking = botNameStatus === "checking";
    const identityComplete = Boolean(
        name.trim() &&
        slugValid &&
        (isEdit ? !slugTaken : botNameStatus === "available")
    );

    const buildBotPayload = () => {
        const normalized = normalizeFallbackContacts(fallbackContacts);
        return {
            name,
            botName: botName.toLowerCase(),
            description,
            systemPrompt,
            defaultLanguage,
            mode: "CHAT",
            widgetPosition,
            allowedOrigin: allowedOrigin || null,
            logo,
            themeColor,
            logoBgColor,
            widgetLogo,
            widgetLogoBgColor,
            welcomeTitle,
            welcomeSubtitle,
            quickQuestions,
            teaserMessage,
            teaserDelay,
            fallbackContacts: normalized.error ? [] : normalized.contacts,
            humanChatEnabled,
        };
    };

    const ensureBotCreated = async (): Promise<string | null> => {
        if (createdBotId) return createdBotId;

        if (!identityComplete) {
            setKnowledgeGateError(
                "Fill in the required Identity fields first (Assistant Name and an available Bot Name)."
            );
            return null;
        }

        const normalized = normalizeFallbackContacts(fallbackContacts);
        if (normalized.error) {
            setFallbackContactError(normalized.error);
            setKnowledgeGateError(normalized.error);
            setActiveTab("identity");
            return null;
        }

        setCreatingBot(true);
        try {
            const bot = await api.createBot(buildBotPayload());
            setCreatedBotId(bot.id);
            setPersistedLogo(bot.logo || null);
            setKnowledgeGateError(null);
            return bot.id;
        } catch (error) {
            console.error("Failed to create bot:", error);
            setKnowledgeGateError(
                error instanceof Error
                    ? error.message
                    : "Failed to create your assistant."
            );
            return null;
        } finally {
            setCreatingBot(false);
        }
    };

    const goToTab = async (tab: TabId) => {
        setActiveTab(tab);
        if (tab === "knowledge" && !isEdit) {
            await ensureBotCreated();
        }
    };

    const handleUploadFile = async (file: File) => {
        const botId = await ensureBotCreated();
        if (!botId) return;

        setUploading(true);
        try {
            const result = await api.uploadKnowledge(botId, file);
            setKnowledgeSources((prev) => [
                ...prev,
                {
                    id: result.id,
                    type: result.type,
                    name: result.name || file.name,
                },
            ]);
        } catch (error) {
            console.error("Upload failed:", error);
        } finally {
            setUploading(false);
        }
    };

    const handleDeleteKnowledge = async (id: string) => {
        try {
            await api.deleteKnowledge(id);
            setKnowledgeSources((prev) => prev.filter((s) => s.id !== id));
        } catch (error) {
            console.error("Delete failed:", error);
        }
    };

    const handleDeleteAllKnowledge = async () => {
        if (!createdBotId) return;
        await api.deleteAllKnowledge(createdBotId);
        setKnowledgeSources([]);
    };

    const handleSave = async () => {
        const normalized = normalizeFallbackContacts(fallbackContacts);
        if (normalized.error) {
            setFallbackContactError(normalized.error);
            setActiveTab("identity");
            return;
        }
        setFallbackContactError(null);
        setLoading(true);
        try {
            const payload = buildBotPayload();
            if (createdBotId) {
                await api.updateBot(createdBotId, payload);
            } else {
                await api.createBot(payload);
            }
            if (isEdit) {
                toast.success("Assistant saved");
            } else {
                router.push("/dashboard");
            }
        } catch (error) {
            console.error("Failed to save assistant:", error);
            toast.error("Failed to save assistant");
        } finally {
            setLoading(false);
        }
    };

    const tabIndex = TABS.findIndex((t) => t.id === activeTab);
    const currentTab = TABS[tabIndex];
    const isFirstTab = tabIndex === 0;
    const isLastTab = tabIndex === TABS.length - 1;

    const canSave =
        !loading &&
        !creatingBot &&
        Boolean(
            name.trim() &&
            slugValid &&
            !slugTaken &&
            !slugChecking &&
            (isEdit || botNameStatus === "available")
        );

    const nextTab = async () => {
        if (isLastTab) return;
        await goToTab(TABS[tabIndex + 1].id);
    };

    const prevTab = () => {
        if (isFirstTab) return;
        goToTab(TABS[tabIndex - 1].id);
    };

    const nextDisabled =
        activeTab === "identity" &&
        (!identityComplete || slugChecking || slugTaken);

    const sectionDescription = {
        identity: "Set how your assistant introduces itself and responds to visitors.",
        appearance: (
            <>
                Customize the chat widget and test your changes in the{" "}
                <a href="#widget-preview" className="font-medium text-brand underline underline-offset-3">
                    live preview
                </a>.
            </>
        ),
        knowledge: "Add documents and website content your assistant can use to answer questions.",
        settings: "Manage widget placement, website access, and live chat.",
    }[activeTab];

    return (
        <TooltipProvider delayDuration={100}>
            <div className="-mx-(--workspace-gutter)">
                <div ref={headerRef} className="sticky top-0 z-30 border-b border-border bg-background px-4 pt-4 sm:px-6 sm:pt-6 lg:px-8">
                    <div className="mx-auto max-w-[1320px]">
                        <div className="flex items-start gap-3 sm:gap-4">
                            <Button
                                type="button"
                                variant="outline"
                                size="icon"
                                aria-label="Go back"
                                className="mt-0.5 shrink-0 rounded-xl text-muted-foreground"
                                onClick={() => router.back()}
                            >
                                <ArrowLeft className="h-4 w-4" />
                            </Button>
                            <div className="min-w-0">
                                <h1 className="text-xl leading-tight font-semibold tracking-tight sm:text-2xl">
                                    {isEdit
                                        ? "Edit Assistant"
                                        : "Create AI Assistant"}
                                </h1>
                                <p className="mt-1 truncate text-sm text-muted-foreground">
                                    {isEdit
                                        ? initialBot?.name || "Assistant settings"
                                        : "Set up and preview your widget."}
                                </p>
                            </div>
                        </div>

                        <nav aria-label="Assistant sections" className="-mb-px mt-3 grid grid-cols-4 sm:mt-4 sm:max-w-lg sm:gap-1">
                            {TABS.map((tab) => {
                                const Icon = tab.icon;
                                const isActive = activeTab === tab.id;
                                const isDone = !isEdit && tab.id === "identity" && identityComplete;
                                const sourceCount =
                                    tab.id === "knowledge"
                                        ? knowledgeSources.length
                                        : 0;
                                return (
                                    <button
                                        key={tab.id}
                                        type="button"
                                        aria-current={isActive ? "step" : undefined}
                                        aria-controls="assistant-section"
                                        onClick={() => goToTab(tab.id)}
                                        className={cn(
                                            "flex min-w-0 cursor-pointer flex-col items-center justify-center gap-1.5 rounded-t-lg border-b-2 px-0.5 pt-2.5 pb-2 text-xs font-medium transition-colors focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-ring sm:flex-row sm:gap-2 sm:px-2 sm:text-sm",
                                            isActive
                                                ? "border-brand! bg-brand-surface/55 text-brand"
                                                : "border-transparent! text-muted-foreground hover:bg-muted/60 hover:text-foreground"
                                        )}
                                    >
                                        <Icon aria-hidden="true" className="size-4 shrink-0" />
                                        <span>{tab.label}</span>
                                        {isDone && (
                                            <Check aria-label="Complete" className="hidden size-3 shrink-0 sm:inline" />
                                        )}
                                        {sourceCount > 0 && (
                                            <span className="hidden min-w-5 shrink-0 rounded-full bg-muted px-1.5 py-0.5 text-[11px] leading-none font-semibold text-muted-foreground tabular-nums md:inline-block">
                                                {sourceCount}
                                            </span>
                                        )}
                                    </button>
                                );
                            })}
                        </nav>
                    </div>
                </div>

                <div ref={contentRef} className="mx-auto max-w-[1320px] px-4 pt-5 pb-8 sm:px-6 sm:pt-6 lg:px-8">
                    <div className="grid items-start gap-5 sm:gap-6 xl:grid-cols-[minmax(0,1fr)_minmax(320px,380px)] xl:gap-8">
                        <section
                            ref={sectionRef}
                            id="assistant-section"
                            aria-labelledby="assistant-section-title"
                            className="min-w-0 scroll-mt-(--assistant-preview-top)"
                        >
                            <Card className="rounded-2xl shadow-xs">
                                <CardHeader className="space-y-1 border-b border-border px-4 py-4 sm:px-6 sm:py-5">
                                    <h2
                                        ref={sectionHeadingRef}
                                        id="assistant-section-title"
                                        tabIndex={-1}
                                        className="text-lg leading-tight font-semibold tracking-tight outline-none sm:text-xl"
                                    >
                                        {currentTab.title ?? currentTab.label}
                                    </h2>
                                    <CardDescription className="leading-relaxed">{sectionDescription}</CardDescription>
                                </CardHeader>
                                <CardContent className="p-4 sm:p-6 sm:pt-6">
                                    {activeTab === "identity" && (
                                        <IdentityTab
                                            name={name}
                                            onNameChange={setName}
                                            botName={botName}
                                            onBotNameChange={setBotName}
                                            botNameStatus={botNameStatus}
                                            botNameHint={
                                                isEdit
                                                    ? `Public page: /bot/${botName || initialBot?.botName}`
                                                    : undefined
                                            }
                                            description={description}
                                            onDescriptionChange={setDescription}
                                            systemPrompt={systemPrompt}
                                            onSystemPromptChange={setSystemPrompt}
                                            defaultLanguage={defaultLanguage}
                                            onDefaultLanguageChange={setDefaultLanguage}
                                            fallbackContacts={fallbackContacts}
                                            fallbackContactError={fallbackContactError}
                                            onFallbackContactsChange={(contacts) => {
                                                setFallbackContacts(contacts);
                                                setFallbackContactError(null);
                                            }}
                                        />
                                    )}

                                    {activeTab === "appearance" && (
                                        <AppearanceTab
                                            name={name}
                                            themeColor={themeColor}
                                            onThemeColorChange={setThemeColor}
                                            logoBgColor={logoBgColor}
                                            onLogoBgColorChange={setLogoBgColor}
                                            logo={logo}
                                            onLogoChange={setLogo}
                                            persistedLogo={persistedLogo}
                                            widgetLogo={widgetLogo}
                                            onWidgetLogoChange={setWidgetLogo}
                                            widgetLogoBgColor={widgetLogoBgColor}
                                            onWidgetLogoBgColorChange={setWidgetLogoBgColor}
                                            persistedWidgetLogo={persistedWidgetLogo}
                                            welcomeTitle={welcomeTitle}
                                            onWelcomeTitleChange={setWelcomeTitle}
                                            welcomeSubtitle={welcomeSubtitle}
                                            onWelcomeSubtitleChange={setWelcomeSubtitle}
                                            quickQuestions={quickQuestions}
                                            onQuickQuestionsChange={setQuickQuestions}
                                            teaserMessage={teaserMessage}
                                            onTeaserMessageChange={setTeaserMessage}
                                            teaserDelay={teaserDelay}
                                            onTeaserDelayChange={setTeaserDelay}
                                        />
                                    )}

                                    {activeTab === "knowledge" && (
                                        <KnowledgeTab
                                            botId={createdBotId}
                                            creatingBot={creatingBot}
                                            gateError={knowledgeGateError}
                                            sources={knowledgeSources}
                                            uploading={uploading}
                                            onSourcesChange={setKnowledgeSources}
                                            onUploadFile={handleUploadFile}
                                            onDeleteSource={handleDeleteKnowledge}
                                            onDeleteAll={handleDeleteAllKnowledge}
                                            onGoToIdentity={() => goToTab("identity")}
                                        />
                                    )}

                                    {activeTab === "settings" && (
                                        <SettingsTab
                                            widgetPosition={widgetPosition}
                                            onWidgetPositionChange={setWidgetPosition}
                                            allowedOrigin={allowedOrigin}
                                            onAllowedOriginChange={setAllowedOrigin}
                                            humanChatEnabled={humanChatEnabled}
                                            onHumanChatEnabledChange={setHumanChatEnabled}
                                        />
                                    )}
                                </CardContent>

                                <CardFooter className="flex-col items-stretch gap-3 rounded-b-2xl border-t border-border bg-muted/30 p-4 sm:px-6">
                                    {activeTab === "identity" && !identityComplete && (
                                        <p className="text-sm text-muted-foreground">
                                            Enter an assistant name and an available bot name to continue.
                                        </p>
                                    )}
                                    <div className="flex justify-between gap-3">
                                        <Button
                                            type="button"
                                            variant="outline"
                                            onClick={prevTab}
                                            disabled={isFirstTab || loading}
                                            className="h-10 rounded-lg"
                                        >
                                            <ArrowLeft aria-hidden="true" />
                                            Back
                                        </Button>

                                        {isLastTab ? (
                                            <Button
                                                type="button"
                                                onClick={handleSave}
                                                disabled={!canSave}
                                                className="h-10 rounded-lg"
                                            >
                                                {loading ? <Loader2 aria-hidden="true" className="animate-spin" /> : <Check aria-hidden="true" />}
                                                {isEdit ? "Save changes" : "Create assistant"}
                                            </Button>
                                        ) : (
                                            <Button
                                                type="button"
                                                onClick={nextTab}
                                                disabled={nextDisabled}
                                                className="h-10 rounded-lg"
                                            >
                                                Next
                                                <ArrowRight aria-hidden="true" />
                                            </Button>
                                        )}
                                    </div>
                                </CardFooter>
                            </Card>
                        </section>

                        <AssistantPreview
                            name={name}
                            logo={logo}
                            themeColor={themeColor}
                            logoBgColor={logoBgColor}
                            widgetLogo={widgetLogo}
                            widgetLogoBgColor={widgetLogoBgColor}
                            welcomeTitle={welcomeTitle}
                            welcomeSubtitle={welcomeSubtitle}
                            quickQuestions={quickQuestions}
                            teaserMessage={teaserMessage}
                            teaserDelay={teaserDelay}
                            knowledgeSourcesCount={knowledgeSources.length}
                            botId={createdBotId}
                            botName={botName}
                            widgetPosition={widgetPosition}
                        />
                    </div>
                </div>
            </div>
        </TooltipProvider>
    );
}
