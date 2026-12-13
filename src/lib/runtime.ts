// A hosted build must never offer the loopback-only inference or download routes.
export const hosted = import.meta.env.MODE === 'vercel';
