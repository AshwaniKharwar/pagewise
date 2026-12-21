import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <main className="grid min-h-svh place-items-center bg-background px-5 py-10 text-foreground">
      <div className="w-full max-w-lg rounded-[30px] border border-border bg-secondary p-8 text-center sm:p-12">
        <p className="text-sm font-semibold text-brand">404</p>
        <h1 className="mt-2 font-display text-4xl">Page not found</h1>
        <p className="mt-3 text-muted-foreground">The page you’re looking for may have moved.</p>
        <Button asChild className="mt-6">
          <Link href="/"><ArrowLeft aria-hidden="true" /> Back to home</Link>
        </Button>
      </div>
    </main>
  );
}
