// Last Stop Worker. Runs before the static files (assets.runWorkerFirst), so it can:
//  1. send the old workers.dev address to laststop.shawngreco.dev (301, same path and query;
//     the browser carries any #fragment across on its own),
//  2. serve the app from public/ with security headers on every response.
import { CSP } from "./csp.js"; // written by build.sh: hashes of the page's inline scripts

const HOME = "laststop.shawngreco.dev";

const SECURITY_HEADERS = {
  "content-security-policy": CSP,
  "strict-transport-security": "max-age=63072000; includeSubDomains; preload",
  "x-content-type-options": "nosniff",
  "referrer-policy": "no-referrer",
  "permissions-policy": "geolocation=(self), camera=(), microphone=(), payment=(), usb=(), interest-cohort=()",
  "cross-origin-opener-policy": "same-origin",
  "x-frame-options": "DENY",
};

const secure = res => {
  const out = new Response(res.body, res);
  for (const [k, v] of Object.entries(SECURITY_HEADERS)) out.headers.set(k, v);
  return out;
};

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (url.hostname.endsWith(".workers.dev")) {
      return Response.redirect(`https://${HOME}${url.pathname}${url.search}`, 301);
    }
    if (req.method !== "GET" && req.method !== "HEAD") return secure(new Response("Method not allowed", { status: 405, headers: { allow: "GET, HEAD" } }));
    return secure(await env.ASSETS.fetch(req));
  },
};
