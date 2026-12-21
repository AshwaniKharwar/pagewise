import { resolve } from "node:path";

export function postgresConnectionString(connectionString: string) {
    const url = new URL(connectionString);
    if (!url.hostname.endsWith(".pooler.supabase.com") && !/^db\.[^.]+\.supabase\.co$/.test(url.hostname)) {
        return connectionString;
    }

    // pg parses URL SSL options after Pool options, so keep the CA and mode together.
    url.searchParams.set("sslmode", "verify-full");
    if (!url.searchParams.has("sslrootcert")) {
        url.searchParams.set("sslrootcert", resolve("certs/supabase-root-2021.crt"));
    }
    return url.toString();
}
