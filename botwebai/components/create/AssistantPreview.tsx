import type { ComponentProps } from "react";
import { ChatWidgetPreview } from "@/components/ChatWidgetPreview";
import { Window } from "@/components/hero-chat-demo/stageshow/window";
import styles from "./assistant-preview.module.css";

type AssistantPreviewProps = Omit<ComponentProps<typeof ChatWidgetPreview>, "inline">;

export function AssistantPreview(props: AssistantPreviewProps) {
    return (
        <aside
            id="widget-preview"
            aria-label="Live widget preview"
            className="w-full min-w-0 max-w-[380px] scroll-mt-46 justify-self-center sm:scroll-mt-36 xl:sticky xl:top-[var(--assistant-preview-top,11rem)] xl:justify-self-end"
        >
            <Window title="Live widget preview" lights="grey" className={styles.window}>
                <ChatWidgetPreview {...props} inline />
            </Window>
        </aside>
    );
}
