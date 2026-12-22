/** Only ask FastAPI to clean up logos uploaded through this app. */
export function isWidgetLogoBlobUrl(url: string | null | undefined): boolean {
    if (!url) return false;
    try {
        const parsed = new URL(url, window.location.origin);
        if (parsed.origin === window.location.origin && parsed.pathname.startsWith("/api/files/widget-logos/")) return true;
        const base = process.env.NEXT_PUBLIC_R2_PUBLIC_URL;
        return !!base && parsed.href.startsWith(base.replace(/\/+$/, "") + "/widget-logos/");
    } catch {
        return false;
    }
}
