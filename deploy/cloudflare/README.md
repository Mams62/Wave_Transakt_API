# Cloudflare staging deployment handoff

Source: faf68ebc00cd4aca0754513181f9b5f55e2a32db. Existing Java 21 Maven Dockerfile and entrypoint are preserved. Cloudflare Containers access was confirmed on 2026-12-04; Workers Builds repository connection returned code 8000008 (disconnected Git account). No container deployment or DNS cutover has occurred.

## Administrator checklist

- Repair the Cloudflare GitHub integration or build the original Dockerfile in an authorized local/CI environment and publish the image to an approved private registry. Do not make credentials or images public.
- Configure a separate staging Worker and Container with port 8080, one instance initially, and a conservative resource limit selected after memory testing. See https://developers.cloudflare.com/containers/guides/deploy/.
- Use the existing isolated Neon staging database with TLS, not any production database. Provide JDBC URL, username, password, and a distinct JWT secret via secure runtime secrets. Do not set WAVE_DB_HOST alongside WAVE_DB_URL because the entrypoint replaces the URL when that variable is set.
- Apply staging.env.example with real-money, provider, live KYC and verification-code-return flags disabled. Use synthetic fixtures only. Do not copy Render's old provider settings or secrets wholesale.
- Verify image build and application startup, then GET /api/health and /api/health/ready; check database migrations and negative tests for prohibited provider calls. Verify no real customer data or financial transactions are processed.
- Only after verified readiness, review the staging hostname cutover. Preserve the current DNS, website, email and old hosting until replacement passes. Paid usage should be monitored by the authorized company administrator.

This is a configuration handoff, not a deployed service or a completed KYC integration. Do not connect live financial or identity providers as part of this migration.
