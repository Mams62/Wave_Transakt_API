import { DurableObject } from "cloudflare:workers";

// Initial deployment is a closed, health-only staging probe; do not expose
// registration, identity or payment routes. No container starts without secrets.
const keys = ["WAVE_DB_URL","WAVE_DB_USERNAME","WAVE_DB_PASSWORD","WAVE_JWT_SECRET","STAGING_PROBE_TOKEN"];
const flags = {"PORT":"8080","WAVE_SQL_LOGGING":"false","WAVE_INTERSWITCH_ENABLED":"false","WAVE_INTERSWITCH_TRANSFER_ENABLED":"false","WAVE_INTERSWITCH_TRANSFER_PRODUCT_APPROVED":"false","WAVE_INTERSWITCH_ACQUIRING_ENABLED":"false","WAVE_INTERSWITCH_MERCHANT_ONBOARDING_ENABLED":"false","WAVE_INTERSWITCH_QR_ACCEPTANCE_ENABLED":"false","WAVE_INTERSWITCH_SMART_POS_ENABLED":"false","WAVE_INTERSWITCH_CONTACTLESS_ENABLED":"false","WAVE_INTERSWITCH_SETTLEMENT_ENABLED":"false","WAVE_INTERSWITCH_REPORTING_ENABLED":"false","WAVE_INTERSWITCH_TERMINAL_LINK_ENABLED":"false","WAVE_INTERSWITCH_TRANSACTION_INQUIRY_ENABLED":"false","WAVE_INTERSWITCH_SETTLEMENT_INQUIRY_ENABLED":"false","WAVE_INTERSWITCH_WEBHOOK_VERIFICATION_CONFIGURED":"false","WAVE_INTERSWITCH_CARD_ISSUING_ENABLED":"false","WAVE_INTERSWITCH_CARD_ISSUING_PRODUCT_APPROVED":"false","WAVE_INTERSWITCH_CARD_CONTACTLESS_PROGRAM_APPROVED":"false","WAVE_RETURN_VERIFICATION_CODE":"false","WAVE_RATE_LIMITS_ENABLED":"true","WAVE_ANDROID_FORCE_UPDATE":"false","WAVE_LIVENESS_PROVIDER_CONFIGURED":"false","WAVE_LEGACY_PAYSTACK_ENABLED":"false","WAVE_LOCAL_MONEY_MOVEMENT_ENABLED":"false","WAVE_EXTERNAL_BANK_TRANSFER_EXECUTION_ENABLED":"false","WAVE_SERVICE_PAYMENTS_ENABLED":"false"};
function allowed(request, env) {
  const path = new URL(request.url).pathname;
  return request.method === "GET" && (path === "/api/health" || path === "/api/health/ready") &&
    keys.every(key => typeof env[key] === "string" && env[key].length > 0) &&
    request.headers.get("Authorization") === "Bearer " + env.STAGING_PROBE_TOKEN;
}
const closed = () => new Response("Staging access unavailable", {status: 503, headers: {"Cache-Control":"no-store"}});
export class StagingApi extends DurableObject {
  async fetch(request) {
    if (!allowed(request, this.env)) return closed();
    const container = this.ctx.container;
    if (!container) return closed();
    try {
      if (!container.running) {
        const runtimeEnv = {...flags};
        for (const key of keys.slice(0,4)) runtimeEnv[key] = this.env[key];
        container.start({env: runtimeEnv, enableInternet: true});
      }
      await container.setInactivityTimeout(120000);
      const target = "http://container" + new URL(request.url).pathname;
      for (let attempt=0;attempt<10;attempt++) {
        try {
          const res=await container.getTcpPort(8080).fetch(target, {method:"GET"});
          return new Response(res.body, {status:res.status, headers:{"Content-Type":res.headers.get("Content-Type") || "application/json","Cache-Control":"no-store"}});
        } catch {
          await new Promise(resolve=>setTimeout(resolve,1000));
        }
      }
    } catch {}
    return closed();
  }
}
export default {
  async fetch(request, env) {
    if (!allowed(request,env)) return closed();
    return env.STAGING_API.getByName("isolated-health").fetch(request);
  }
};
