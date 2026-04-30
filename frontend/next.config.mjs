/** @type {import('next').NextConfig} */
const nextConfig = {
  // Prevent Next.js from 308-redirecting trailing-slash URLs before the proxy rewrite runs
  skipTrailingSlashRedirect: true,

  // Proxy /api/* to the FastAPI backend during development.
  // Use (.*) to capture the full path including any trailing slash,
  // which :path* drops before forwarding.
  async rewrites() {
    const backend = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'
    return [
      {
        source: '/api/:path(.*)',
        destination: `${backend}/api/:path`,
      },
      {
        source: '/health',
        destination: `${backend}/health`,
      },
    ]
  },
}

export default nextConfig
