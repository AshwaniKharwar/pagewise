import type { NextConfig } from "next";

const fastapi = new URL(process.env.FASTAPI_URL || "http://127.0.0.1:8000");

const nextConfig: NextConfig = {
  async rewrites() {
    return {
      beforeFiles: [
        ...(process.env.VERCEL === "1"
          ? [{ source: "/api/widget/widget.js", destination: "/widget.js" }]
          : [{ source: "/api/:path*", destination: `${fastapi.origin}/api/:path*` }]),
        { source: "/docs/raw", destination: "/docs.txt" },
      ],
    };
  },
  output: "standalone",
  images: {
    remotePatterns: [
      ...(process.env.NEXT_PUBLIC_R2_PUBLIC_URL
        ? [new URL("/widget-logos/**", process.env.NEXT_PUBLIC_R2_PUBLIC_URL)]
        : []),
      { protocol: "https", hostname: "lh3.googleusercontent.com" },
    ],
  },
};

export default nextConfig;
