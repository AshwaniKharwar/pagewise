import assert from "node:assert/strict";
import { readdirSync } from "node:fs";
import test from "node:test";
import config from "../next.config";
import { api } from "../lib/api";

test("Next.js owns no API routes", () => {
    const routes = readdirSync("app", {recursive: true}).filter(path => /(^|[/\\])route\.[jt]sx?$/.test(String(path)));
    assert.deepEqual(routes, []);
});

test("HTTP and socket paths share the FastAPI rewrite", async () => {
    const rules = await config.rewrites!();
    assert.ok(!Array.isArray(rules));
    const target = new URL(process.env.FASTAPI_URL || "http://127.0.0.1:8000");
    assert.deepEqual(rules.beforeFiles?.filter(rule => rule.source.startsWith("/api")), [
        {source: "/api/:path*", destination: target.origin + "/api/:path*"},
    ]);
});

test("chat handles split SSE frames and final-only answers", async (t) => {
    for (const streamed of [true, false]) {
        const tokens: string[] = [];
        const prefix = streamed ? 'data: {"type":"token","text":"Hello"}\n\n' : "";
        const bytes = new TextEncoder().encode(prefix + 'data: {"type":"done","response":"Hello"}\n\n');
        t.mock.method(globalThis, "fetch", (url: string, options: RequestInit) => {
            assert.equal(url, "/api/chat");
            assert.equal(options.credentials, "include");
            return new Response(new ReadableStream({
                start(controller) {
                    for (const byte of bytes) controller.enqueue(Uint8Array.of(byte));
                    controller.close();
                },
            }));
        });
        await api.streamMessage({botName:"sample",message:"Hi"}, {onToken: token => tokens.push(token)});
        assert.deepEqual(tokens, ["Hello"]);
        t.mock.restoreAll();
    }
});
