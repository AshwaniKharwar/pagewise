import { createGeminiClient } from "@/lib/google-genai";
import { ThinkingLevel } from "@google/genai";

const modelName = process.env.GEMINI_VOICE_MODEL || "gemini-2.5-flash";
const textModelName = process.env.GEMINI_TEXT_MODEL || "gemini-2.5-flash";

// Keep support chat responsive while using settings supported by each model.
// Gemini 3.8 Flash's lowest level is LOW; 2.5 Flash can disable thinking.
const textGenerationConfig = /^gemini-3\.8-flash(?:-|$)/.test(textModelName)
    ? { thinkingConfig: { thinkingLevel: ThinkingLevel.LOW } }
    : /^gemini-2\.5-flash(?:-|$)/.test(textModelName)
        ? { temperature: 0, thinkingConfig: { thinkingBudget: 0 } }
        : { temperature: 0 };

export async function invokeGemini(options: {
    systemInstruction: string;
    userPrompt: string;
    type?: "default" | "text";
}): Promise<string> {
    const type = options.type ?? "text";
    const model = type === "text" ? textModelName : modelName;
    const result = await createGeminiClient().models.generateContent({
        model,
        contents: options.userPrompt,
        config: {
            systemInstruction: options.systemInstruction,
            ...(type === "text" ? textGenerationConfig : { temperature: 0 }),
        },
    });
    return (result.text ?? "").trim();
}

export async function* streamGemini(options: {
    systemInstruction: string;
    userPrompt: string;
    type?: "default" | "text";
}): AsyncGenerator<string> {
    const type = options.type ?? "text";
    const model = type === "text" ? textModelName : modelName;
    const stream = await createGeminiClient().models.generateContentStream({
        model,
        contents: options.userPrompt,
        config: {
            systemInstruction: options.systemInstruction,
            ...(type === "text" ? textGenerationConfig : { temperature: 0 }),
        },
    });

    for await (const chunk of stream) {
        const text = chunk.text ?? "";
        if (text) yield text;
    }
}

export async function invokeGeminiMultimodal(options: {
    systemInstruction: string;
    text: string;
    media: { mimeType: string; data: string };
    type?: "default" | "text";
}): Promise<string> {
    const type = options.type ?? "default";
    const model = type === "text" ? textModelName : modelName;
    const result = await createGeminiClient().models.generateContent({
        model,
        contents: [{
            role: "user",
            parts: [
                { inlineData: { mimeType: options.media.mimeType, data: options.media.data } },
                { text: options.text },
            ],
        }],
        config: { systemInstruction: options.systemInstruction, temperature: 0 },
    });
    return (result.text ?? "").trim();
}

export { modelName, textModelName };
