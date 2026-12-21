import type { Embeddings } from '@langchain/core/embeddings';
import { createGeminiClient } from '@/lib/google-genai';
import { loadRAGConfig } from '../config';

type EmbeddingProvider = Pick<Embeddings, 'embedQuery' | 'embedDocuments'>;

export async function createEmbeddings(): Promise<EmbeddingProvider> {
  const config = loadRAGConfig();

  switch (config.embedding.provider) {
    case 'openai': {
      const { OpenAIEmbeddings } = await import('@langchain/openai');
      return new OpenAIEmbeddings({
        modelName: config.embedding.model,
        dimensions: config.embedding.dimensions,
        apiKey: process.env.OPENAI_API_KEY,
      });
    }
    case 'gemini': {
      const ai = createGeminiClient();

      const embedDocuments = async (documents: string[]): Promise<number[][]> => {
        const vectors: number[][] = [];
        for (let offset = 0; offset < documents.length; offset += 100) {
          const batch = documents.slice(offset, offset + 100);
          const result = await ai.models.embedContent({
            model: config.embedding.model,
            contents: batch.map((text) => ({ role: 'user', parts: [{ text }] })),
            config: { outputDimensionality: config.embedding.dimensions },
          });
          const embeddings = result.embeddings ?? [];
          if (embeddings.length !== batch.length) {
            throw new Error(`Gemini returned ${embeddings.length} embeddings for ${batch.length} documents`);
          }
          for (const embedding of embeddings) {
            const values = embedding.values;
            if (!values || values.length !== config.embedding.dimensions) {
              throw new Error(`Gemini returned an embedding with ${values?.length ?? 0} dimensions; expected ${config.embedding.dimensions}`);
            }
            vectors.push(values);
          }
        }
        return vectors;
      };

      return {
        embedDocuments,
        embedQuery: async (query: string) => (await embedDocuments([query]))[0],
      };
    }
    default:
      throw new Error(`Unsupported embedding provider: ${config.embedding.provider}`);
  }
}
