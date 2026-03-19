/**
 * NeuralPulse / CareCompass — Cloudflare Worker CORS Proxy
 * 
 * Deploy this as a Cloudflare Worker to get your own private CORS proxy.
 * Free tier: 100,000 requests/day — more than enough for RSS feeds.
 * 
 * Setup:
 * 1. Go to https://dash.cloudflare.com → Workers & Pages → Create
 * 2. Click "Create Worker"
 * 3. Paste this code into the editor
 * 4. Click "Deploy"
 * 5. Your proxy URL will be: https://your-worker-name.your-subdomain.workers.dev
 * 6. Update the CLOUDFLARE_PROXY_URL in your NeuralPulse/CareCompass HTML
 * 
 * Usage: https://your-worker.workers.dev/?url=https://example.com/feed.xml
 */

export default {
  async fetch(request) {
    // Handle CORS preflight
    if (request.method === "OPTIONS") {
      return new Response(null, {
        status: 200,
        headers: corsHeaders(),
      });
    }

    const url = new URL(request.url);
    const targetUrl = url.searchParams.get("url");

    if (!targetUrl) {
      return new Response("RSS CORS Proxy — pass ?url=<feed_url>", {
        status: 200,
        headers: { "Content-Type": "text/plain", ...corsHeaders() },
      });
    }

    try {
      const response = await fetch(targetUrl, {
        headers: {
          "User-Agent": "Mozilla/5.0 (compatible; RSSReader/1.0)",
          "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*",
        },
        // Follow redirects
        redirect: "follow",
      });

      // Clone the response with CORS headers
      const body = await response.arrayBuffer();
      const contentType = response.headers.get("Content-Type") || "application/xml";

      return new Response(body, {
        status: response.status,
        headers: {
          "Content-Type": contentType,
          ...corsHeaders(),
        },
      });

    } catch (err) {
      return new Response(`Proxy error: ${err.message}`, {
        status: 502,
        headers: { "Content-Type": "text/plain", ...corsHeaders() },
      });
    }
  },
};

function corsHeaders() {
  return {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
  };
}
