// Offline demonstration only. No credentials, network, identity data or account access.
"use strict";
const assert = require("node:assert/strict");
function evaluateFixture(fixture) {
  const states = new Set(["success", "pending", "rejected", "timeout", "unavailable", "malformed", "duplicate"]);
  const displayState = states.has(fixture?.scenario) ? fixture.scenario : "malformed";
  return Object.freeze({
    displayState,
    simulated: true,
    identityVerified: false,
    registrationAllowed: false,
    paymentsAllowed: false
  });
}
for (const scenario of ["success", "pending", "rejected", "timeout", "unavailable", "malformed", "duplicate", "unknown"]) {
  const result = evaluateFixture({scenario});
  assert.equal(result.displayState, scenario === "unknown" ? "malformed" : scenario);
  assert.equal(result.simulated, true);
  assert.equal(result.identityVerified, false);
  assert.equal(result.registrationAllowed, false);
  assert.equal(result.paymentsAllowed, false);
}
assert.equal(evaluateFixture(null).displayState, "malformed");
console.log("PASS: 9 offline fixture scenarios; no authorization or payments.");
