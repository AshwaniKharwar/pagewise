export const FALLBACK_CONTACT_TYPES = [
  "EMAIL",
  "WHATSAPP",
  "TELEGRAM",
  "PHONE",
] as const;

export type FallbackContactTypeValue = (typeof FALLBACK_CONTACT_TYPES)[number];

export type FallbackContactEntry = {
  type: FallbackContactTypeValue;
  value: string;
};

export const FALLBACK_CONTACT_LABELS: Record<FallbackContactTypeValue, string> = {
  EMAIL: "Email",
  WHATSAPP: "WhatsApp",
  TELEGRAM: "Telegram",
  PHONE: "Call",
};

export const FALLBACK_CONTACT_PLACEHOLDERS: Record<FallbackContactTypeValue, string> = {
  EMAIL: "support@example.com",
  WHATSAPP: "+919898989898",
  TELEGRAM: "username",
  PHONE: "+919898989898",
};

export function isFallbackContactType(value: unknown): value is FallbackContactTypeValue {
  return typeof value === "string" && FALLBACK_CONTACT_TYPES.includes(value as FallbackContactTypeValue);
}

function normalizeOneContact(
  type: FallbackContactTypeValue,
  value: unknown
): { entry?: FallbackContactEntry; error?: string } {
  const trimmed = typeof value === "string" ? value.trim() : "";
  if (!trimmed) {
    return { error: `${FALLBACK_CONTACT_LABELS[type]} value is required` };
  }

  if (type === "EMAIL") {
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmed)) {
      return { error: "Enter a valid email address" };
    }
    return { entry: { type, value: trimmed } };
  }

  if (type === "TELEGRAM") {
    const username = trimmed.replace(/^@/, "");
    if (!/^[a-zA-Z0-9_]{5,32}$/.test(username)) {
      return { error: "Enter a valid Telegram username" };
    }
    return { entry: { type, value: username } };
  }

  const phone = trimmed.replace(/[^\d+]/g, "");
  const digits = phone.replace(/\D/g, "");
  if (digits.length < 7) {
    return { error: `Enter a valid ${FALLBACK_CONTACT_LABELS[type].toLowerCase()} number` };
  }

  return {
    entry: { type, value: phone.startsWith("+") ? `+${digits}` : digits },
  };
}

/** Normalize a list of contacts from the API / form. Empty array clears. */
export function normalizeFallbackContacts(
  input: unknown
): { contacts: FallbackContactEntry[]; error?: string } {
  if (input === null || input === undefined) {
    return { contacts: [] };
  }

  if (!Array.isArray(input)) {
    return { contacts: [], error: "Fallback contacts must be an array" };
  }

  if (input.length === 0) {
    return { contacts: [] };
  }

  const seen = new Set<FallbackContactTypeValue>();
  const contacts: FallbackContactEntry[] = [];

  for (const item of input) {
    if (!item || typeof item !== "object") {
      return { contacts: [], error: "Invalid fallback contact entry" };
    }
    const type = (item as { type?: unknown }).type;
    const value = (item as { value?: unknown }).value;
    if (!isFallbackContactType(type)) {
      return { contacts: [], error: "Invalid fallback contact type" };
    }
    if (seen.has(type)) {
      return { contacts: [], error: `Duplicate ${FALLBACK_CONTACT_LABELS[type]} contact` };
    }
    seen.add(type);
    const result = normalizeOneContact(type, value);
    if (result.error || !result.entry) {
      return { contacts: [], error: result.error || "Invalid fallback contact" };
    }
    contacts.push(result.entry);
  }

  return { contacts };
}

/** Read contacts from bot JSON field, with legacy single-field fallback. */
export function parseBotFallbackContacts(bot: {
  fallbackContacts?: unknown;
  fallbackContactType?: unknown;
  fallbackContactValue?: unknown;
}): FallbackContactEntry[] {
  const fromJson = normalizeFallbackContacts(bot.fallbackContacts);
  if (!fromJson.error && fromJson.contacts.length > 0) {
    return fromJson.contacts;
  }

  if (isFallbackContactType(bot.fallbackContactType) && typeof bot.fallbackContactValue === "string") {
    const legacy = normalizeOneContact(bot.fallbackContactType, bot.fallbackContactValue);
    if (legacy.entry) return [legacy.entry];
  }

  return [];
}

export function buildFallbackContactHref(
  type: FallbackContactTypeValue,
  value: string
): string {
  if (type === "EMAIL") {
    return `mailto:${value}`;
  }
  if (type === "WHATSAPP") {
    const digits = value.replace(/\D/g, "");
    return `https://wa.me/${digits}`;
  }
  if (type === "TELEGRAM") {
    const username = value.replace(/^@/, "");
    return `https://t.me/${username}`;
  }
  return `tel:${value}`;
}
