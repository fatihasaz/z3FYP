/** @type {import('next').NextConfig} */
const nextConfig = {
  // Prevent Next.js from 308-redirecting trailing-slash URLs before the proxy rewrite runs
  skipTrailingSlashRedirect: true,

  // Allow large file uploads through the dev proxy (matches MAX_UPLOAD_SIZE_MB on the backend).
  // This limit only applies to Next.js API route handlers; rewrite proxies stream the body
  // directly, so large multipart uploads bypass this limit automatically.
  experimental: {
    serverActions: {
      bodySizeLimit: '50mb',
    },
  },

  // Proxy /api/* to the FastAPI backend during development.
  // Use (.*) to capture the full path including any trailing slash,
  // which :path* drops before forwarding.
  async rewrites() {
    const backend = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'
    // "fallback" runs only when no local Next.js route handler matched.
    // This lets app/api/auth/... route handlers take priority over the proxy.
    return {
      fallback: [
        {
          source: '/api/:path(.*)',
          destination: `${backend}/api/:path`,
        },
        {
          source: '/health',
          destination: `${backend}/health`,
        },
      ],
    }
  },
}

export default nextConfig
