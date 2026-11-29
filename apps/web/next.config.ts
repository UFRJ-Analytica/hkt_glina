import type { NextConfig } from 'next';

const apiUrl = (process.env.CONTINUUM_API_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '');

const config: NextConfig = {
  poweredByHeader: false,
  devIndicators: false,
  agentRules: false,
  images: { unoptimized: true },
  async rewrites() {
    return [{ source: '/api/v1/:path*', destination: `${apiUrl}/api/v1/:path*` }];
  },
};

export default config;
