"use client";

import { useCallback, useRef, useState } from "react";
import { ArrowUp, BookOpen, Bot, Play, RotateCcw, SkipForward } from "lucide-react";
import { Button } from "@/components/ui/button";
import { SITE_NAME } from "@/lib/seo";
import { useReducedMotion } from "./stageshow/reduced-motion";
import { Stage, type LookTokens } from "./stageshow/stage";
import type { Act } from "./stageshow/act";
import { Badge } from "./stageshow/controls/Badge";
import { Button as SceneButton } from "./stageshow/controls/Button";
import { Field } from "./stageshow/controls/Field";
import { Collapse } from "./stageshow/motion/Collapse";
import { Stream } from "./stageshow/motion/Stream";
import { Card } from "./stageshow/parts/Card";
import { Window } from "./stageshow/window";
import styles from "./hero-chat-demo.module.css";

const question = "How do I install the widget?";
const answer = "Copy the embed script from your dashboard and paste it before the closing </body> tag.";
const answerLength = answer.split(" ").length;

type Scene = {
  draft: string;
  focused: boolean;
  phase: "ready" | "sent" | "thinking" | "answer";
  words: number;
  sourced: boolean;
};

const opening: Scene = { draft: "", focused: false, phase: "ready", words: 0, sourced: false };
const poster: Scene = { ...opening, phase: "answer", words: answerLength, sourced: true };

const tokens: LookTokens = {
  "--ss-font": "var(--font-instrument), system-ui, sans-serif",
  "--ss-canvas": "var(--card)",
  "--ss-surface": "var(--card)",
  "--ss-chrome": "var(--card)",
  "--ss-text": "var(--muted-foreground)",
  "--ss-text-strong": "var(--foreground)",
  "--ss-text-faint": "var(--muted-foreground)",
  "--ss-line": "var(--border)",
  "--ss-ink-1": "var(--background)",
  "--ss-ink-2": "var(--secondary)",
  "--ss-ink-3": "var(--muted)",
  "--ss-ink-4": "var(--border)",
};

const cursor = { at: { wide: { x: 514, y: 444 }, compact: { x: 290, y: 450 } }, ripple: true };

async function runDemo(act: Act<Scene>) {
  await act.wait(300);
  act.mark("type");
  await act.click({ at: "composer", x: 0.75 });
  await act.set({ focused: true });
  await act.type("draft", question, { interval: 45 });
  await act.wait(350);

  act.mark("send");
  await act.move("send", {
    path: (progress, from, to) => ({
      x: from.x + (to.x - from.x) * progress,
      y: from.y + (to.y - from.y) * progress - 26 * Math.sin(Math.PI * progress),
    }),
  });
  await act.click("send");
  await act.set({ phase: "sent", focused: false });
  // Keep the draft visible while the sent bubble begins to appear.
  await act.wait(320);
  await act.set({ draft: "" });
  const send = act.rect("send");
  await act.move({ x: send.x - 32, y: send.y + 86 });
  await act.set({ phase: "thinking" });
  await act.wait(850);

  act.mark("answer");
  await act.set({ phase: "answer" });
  for (let words = 1; words <= answerLength; words++) {
    act.put({ words });
    await act.wait(72);
  }

  act.mark("source");
  await act.set({ sourced: true });
  await act.wait(2300);
}

export function HeroChatDemo() {
  const [playback, setPlayback] = useState<"ready" | "playing" | "finished">("ready");
  const frameRef = useRef<HTMLDivElement>(null);
  const reducedMotion = useReducedMotion();
  const playing = playback === "playing" && !reducedMotion;
  const play = useCallback(async (act: Act<Scene>) => {
    await runDemo(act);
    setPlayback("finished");
  }, []);
  const PlaybackIcon = playing ? SkipForward : playback === "finished" ? RotateCcw : Play;

  function togglePlayback() {
    if (!playing) frameRef.current?.scrollIntoView({ block: "nearest", behavior: "instant" });
    setPlayback(playing ? "finished" : "playing");
  }

  return (
    <figure className={styles.figure}>
      <figcaption className="sr-only">
        Sample Pagewise conversation. A visitor asks, “{question}” The assistant answers from the setup guide. {answer}
      </figcaption>

      <div className={styles.controls}>
        <Button
          id="hero-view-demo"
          type="button"
          variant="ghost"
          size="sm"
          aria-controls="hero-chat-demo"
          className="gap-2 px-3 text-brand hover:text-foreground"
          onClick={togglePlayback}
        >
          <PlaybackIcon aria-hidden="true" size={15} />
          {playing ? "Show answer" : playback === "finished" ? "Replay demo" : "Watch demo"}
        </Button>
      </div>

      <div ref={frameRef} id="hero-chat-demo" className={styles.frame} aria-hidden="true">
        <Stage
          className={styles.stage}
          width={600}
          height={434}
          compact={{ below: 500, width: 358, height: 440 }}
          initial={opening}
          poster={poster}
          script={playing ? play : undefined}
          play="once"
          cursor={cursor}
          accent="var(--brand)"
          tokens={tokens}
        >
          {(scene) => (
            <>
              <Window className={styles.browser} url={`${SITE_NAME} Docs`} urlShape="pill" lights="grey">
                <div className={styles.document}>
                  <BookOpen size={18} />
                  <div className={styles.documentTitle}>Install the widget</div>
                  <div className={styles.documentGuide}>Add the script to your site.</div>
                  <Card className={styles.codeSample} pad="small" tone="sunken">
                    <code>{"<script …>"}<br />{"</script>"}<br />{"</body>"}</code>
                  </Card>
                </div>
              </Window>

              <Card className={styles.widget} pad="small" flush>
                <div className={styles.header}>
                  <div>
                    <div className={styles.assistantName}>Pagewise</div>
                    <div className={styles.assistantDescription}>Website assistant</div>
                  </div>
                  <span className={styles.assistantIcon}><Bot size={20} /></span>
                </div>

                <div className={styles.thread}>
                  <div className={styles.greeting}>Hi! How can I help?</div>
                  <Collapse open={scene.phase !== "ready"} reveal="drop" from="below">
                    <div className={styles.question}><span>{question}</span></div>
                  </Collapse>
                  <Collapse open={scene.phase === "thinking"}>
                    <div className={styles.thinking}>Looking up the answer…</div>
                  </Collapse>
                  <Collapse open={scene.phase === "answer"}>
                    <div className={styles.answer}>
                      <Stream className={styles.answerText} text={answer} count={scene.words} />
                      <div className={styles.source} data-shown={scene.sourced || undefined}>
                        <Badge tone="accent" icon={<BookOpen size={14} />}>Setup guide</Badge>
                      </div>
                    </div>
                  </Collapse>
                </div>

                <div className={styles.composer}>
                  <Field
                    value={scene.draft}
                    focused={scene.focused}
                    placeholder="Ask a question…"
                    box={{ "data-target": "composer" }}
                    trailing={(
                      <SceneButton variant="primary" size="medium" icon={<ArrowUp size={16} />} data-target="send" />
                    )}
                  />
                </div>
              </Card>
            </>
          )}
        </Stage>
      </div>
    </figure>
  );
}
