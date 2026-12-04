import { bindings, defineConfig, defineContainer, exports } from "cf/config";

const apiContainer = defineContainer({
  name: "wave-transakt-api",
  image: { dockerfile: "./Dockerfile" },
  instanceType: "standard-1",
  maxInstances: 1,
});

export default defineConfig({
  worker: {
    name: "wave-transakt-api",
    entrypoint: "./deploy/cloudflare/worker.js",
    compatibilityDate: "2026-12-04",
    workersDev: false,
    previewUrls: false,
    exports: {
      StagingApi: exports.durableObject({ storage: "sqlite", container: apiContainer }),
    },
    env: {
      STAGING_API: bindings.durableObject({ worker: "wave-transakt-api", exportName: "StagingApi" }),
    },
  },
  containers: [apiContainer],
});
