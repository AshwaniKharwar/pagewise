import { GoogleGenAI } from "@google/genai";

export function createGeminiClient(): GoogleGenAI {
    const apiKey = process.env.GOOGLE_API_KEY || process.env.GEMINI_API_KEY || process.env.API_KEY;
    if (!apiKey) {
        throw new Error("Gemini API key is not configured. Set GOOGLE_API_KEY or GEMINI_API_KEY.");
    }

    return new GoogleGenAI({ apiKey });
}
