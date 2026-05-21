/** @type {import('next').NextConfig} */
const nextConfig = {
  // standalone — для Docker; на Vercel используется стандартный output
  ...(process.env.VERCEL ? {} : { output: "standalone" }),
};

module.exports = nextConfig;
