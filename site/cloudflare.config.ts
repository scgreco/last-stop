import { bindings, defineConfig, exports } from "cf/config";

export default defineConfig({
  worker: {
    "name": "last-stop-food",
    "compatibilityDate": "2026-10-19",
    "entrypoint": "./src/index.js",
    "observability": {
      "enabled": true
    },
    // The app's own address. The old workers.dev address stays on and redirects here (see src/index.js).
    "domains": ["laststop.shawngreco.dev"],
    // Keep the old address on: it only redirects to the new one (src/index.js). Old QR codes still work.
    "workersDev": true,
    // The Worker runs before the static files, to redirect the old address and add security headers.
    "assets": {
      "runWorkerFirst": true
    },
    "env": {
      ASSETS: bindings.assets(),
    },
    "exports": {
      // The card dealer was retired after class (Dec 12): this deletes its Durable Object and its counter.
      Dealer: exports.durableObject({ state: "deleted" }),
    },
  }
});
