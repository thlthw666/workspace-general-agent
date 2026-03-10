import assert from 'node:assert/strict';
import fs from 'node:fs';
import { n as resolveAgentRoute } from '/usr/lib/node_modules/openclaw/dist/resolve-route-C4DUT14V.js';

const cfg = JSON.parse(fs.readFileSync('/root/.openclaw/openclaw.json', 'utf8'));

function testCurrentAccountStillMatchesBinding() {
  const route = resolveAgentRoute({
    cfg,
    channel: 'feishu',
    accountId: 'main',
    peer: { kind: 'direct', id: 'u_demo' }
  });
  assert.equal(route.agentId, 'general-agent');
  assert.equal(route.matchedBy, 'binding.account');
}

function testConfiguredChannelRejectsUnmatchedAccount() {
  assert.throws(
    () => resolveAgentRoute({
      cfg,
      channel: 'feishu',
      accountId: '__no_such_account__',
      peer: { kind: 'direct', id: 'u_demo' }
    }),
    /No route binding matched/
  );
}

function testUnknownChannelMayStillUseDefault() {
  const route = resolveAgentRoute({
    cfg,
    channel: '__no_such_channel__',
    accountId: 'main',
    peer: { kind: 'direct', id: 'u_demo' }
  });
  assert.equal(route.agentId, 'general-agent');
  assert.equal(route.matchedBy, 'default');
}

try {
  testCurrentAccountStillMatchesBinding();
  testConfiguredChannelRejectsUnmatchedAccount();
  testUnknownChannelMayStillUseDefault();
  console.log('PASS test-feishu-routing-strict');
} catch (error) {
  console.error('FAIL test-feishu-routing-strict');
  console.error(error?.stack || error);
  process.exit(1);
}
