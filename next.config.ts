import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  experimental: {
    turbopackPluginRuntimeStrategy: "workerThreads",
  },
  async headers() {
    return [
      {
        source: "/(.*)",
        headers: [
          {
            key: "Content-Security-Policy",
            value: "frame-ancestors *",
          },
          {
            key: "Permissions-Policy",
            value: "camera=*, xr-spatial-tracking=*, fullscreen=*",
          },
        ],
      },
    ];
  },
};

export default nextConfig;
