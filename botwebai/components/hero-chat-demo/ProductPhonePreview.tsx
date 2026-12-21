"use client";

import { BookOpen, FileText, Globe2 } from "lucide-react";
import { BrandLogo } from "@/components/BrandLogo";
import { Badge } from "./stageshow/controls/Badge";
import { Bubble, Thread } from "./stageshow/messages";
import { Phone } from "./stageshow/phone";
import { Stage } from "./stageshow/stage";
import { Bar } from "./stageshow/window";
import styles from "./product-phone-preview.module.css";

export function ProductPhonePreview({ id }: { id: string }) {
  return (
    <div id={id} className={styles.frame} aria-hidden="true">
      <Stage className={styles.stage} width={520} height={378} compact={{ below: 390, width: 350, height: 198 }}>
        {(_, __, layout) => {
          const compact = layout === "compact";

          return (
            <>
              <Phone className={styles.phone} frame="bezel" width={compact ? 190 : 262} wallpaper="#fbfcff">
                <div className={styles.screen}>
                  <div className={styles.title}>Site assistant</div>
                  <Thread app="chat" className={styles.thread}>
                    <Bubble from="me">{compact ? "Add chat to my site?" : "Can I add chat to my site?"}</Bubble>
                    <Bubble from="them">{compact ? "Yes, with one script." : "Yes. Add one script to your site and the chat widget will appear."}</Bubble>
                  </Thread>
                  {!compact && (
                    <>
                      <Badge tone="accent" className={styles.citation} icon={<BookOpen size={23} />}>Setup guide</Badge>
                      <div className={styles.detail}>
                        <Bar w="82%" h={8} tone={3} />
                        <Bar w="61%" h={8} tone={3} />
                      </div>
                    </>
                  )}
                </div>
              </Phone>

              <Badge className={`${styles.source} ${styles.website}`} icon={<span><Globe2 size={15} /></span>}>
                Website
              </Badge>
              <Badge className={`${styles.source} ${styles.documents}`} icon={<span><FileText size={15} /></span>}>
                PDFs
              </Badge>

              <div className={styles.logoTile}>
                <BrandLogo className={styles.logo} />
              </div>
              <span className={styles.blueDot} />
              <span className={styles.yellowDot} />
            </>
          );
        }}
      </Stage>
    </div>
  );
}
