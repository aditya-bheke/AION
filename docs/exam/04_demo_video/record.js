// Records a feature walkthrough of the real AION dashboard (all actions are real clicks on the running app).
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs');

const BASE = 'http://127.0.0.1:8000/';
const PROD = 'http://127.0.0.1:8101';
const PW = 'Aion@Demo2026';
const OUT = __dirname + '/raw';
const ff = [];            // [start, end] seconds to fast-forward in post
let t0 = 0;
const now = () => (Date.now() - t0) / 1000;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const log = (...a) => console.log(now().toFixed(1).padStart(6), ...a);

const OVERLAY = `
(() => {
  const mk = () => {
    if (document.getElementById('__cap')) return;
    const st = document.createElement('style');
    st.textContent = '#__cap{position:fixed;left:50%;bottom:22px;transform:translateX(-50%);max-width:1180px;width:calc(100% - 120px);background:rgba(17,24,39,.92);color:#fff;font:16px/1.45 Inter,Segoe UI,Arial,sans-serif;padding:14px 22px;border-radius:12px;box-shadow:0 8px 30px rgba(0,0,0,.35);z-index:2147483647;display:none}#__cap b{display:block;font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:#93c5fd;margin-bottom:3px}#__ff{position:fixed;top:70px;right:24px;background:#111827;color:#fbbf24;font:600 15px Inter,Arial,sans-serif;padding:8px 14px;border-radius:8px;z-index:2147483647;display:none}#__cur{position:fixed;width:22px;height:22px;margin:-3px 0 0 -3px;z-index:2147483647;pointer-events:none;left:-50px;top:-50px;transition:transform .08s}#__cur.down{transform:scale(.8)}';
    document.documentElement.appendChild(st);
    const c = document.createElement('div'); c.id = '__cap'; document.documentElement.appendChild(c);
    const f = document.createElement('div'); f.id = '__ff'; f.textContent = '⏩ fast-forward'; document.documentElement.appendChild(f);
    const k = document.createElement('div'); k.id = '__cur';
    k.innerHTML = '<svg width="22" height="22" viewBox="0 0 22 22"><path d="M3 2 L3 18 L7.5 13.8 L10.5 20 L13 19 L10 12.8 L16 12.8 Z" fill="#111" stroke="#fff" stroke-width="1.4"/></svg>';
    document.documentElement.appendChild(k);
    const s = window.__capState; if (s) { c.innerHTML = s; c.style.display = 'block'; }
  };
  window.__setCap = (h) => { window.__capState = h; try { sessionStorage.setItem('__cap', h); } catch (e) {} mk(); const c = document.getElementById('__cap'); c.innerHTML = h; c.style.display = h ? 'block' : 'none'; };
  window.__setFF = (on) => { mk(); document.getElementById('__ff').style.display = on ? 'block' : 'none'; };
  document.addEventListener('mousemove', (e) => { mk(); const k = document.getElementById('__cur'); k.style.left = e.clientX + 'px'; k.style.top = e.clientY + 'px'; }, true);
  document.addEventListener('mousedown', () => { const k = document.getElementById('__cur'); k && k.classList.add('down'); }, true);
  document.addEventListener('mouseup', () => { const k = document.getElementById('__cur'); k && k.classList.remove('down'); }, true);
  try { window.__capState = sessionStorage.getItem('__cap') || ''; } catch (e) {}
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mk); else mk();
})();`;

let page, mouse = { x: 720, y: 450 };

async function cap(title, text, holdMs = 0) {
  const h = title ? `<b>${title}</b>${text}` : '';
  await page.evaluate((h) => window.__setCap(h), h);
  log('CAP', title);
  if (holdMs) await sleep(holdMs);
}
async function moveTo(x, y, steps = 22) {
  await page.mouse.move(x, y, { steps });
  mouse = { x, y };
}
async function click(loc, pause = 450) {
  loc = typeof loc === 'string' ? page.locator(loc).first() : loc;
  await loc.scrollIntoViewIfNeeded();
  await sleep(250);
  const b = await loc.boundingBox();
  await moveTo(b.x + b.width / 2, b.y + b.height / 2);
  await sleep(pause);
  await page.mouse.down(); await sleep(90); await page.mouse.up();
  await sleep(500);
}
async function typeInto(loc, text) {
  loc = typeof loc === 'string' ? page.locator(loc).first() : loc;
  await click(loc, 250);
  await loc.pressSequentially(text, { delay: 45 });
  await sleep(300);
}
async function scrollTo(y, ms = 1200) {
  await page.evaluate((y) => window.scrollTo({ top: y, behavior: 'smooth' }), y);
  await sleep(ms);
}
async function scrollToEl(sel, offset = 90, ms = 1300) {
  const y = await page.evaluate(([s, o]) => { const e = document.querySelector(s); return e ? e.getBoundingClientRect().top + window.scrollY - o : 0; }, [sel, offset]);
  await scrollTo(y, ms);
}
async function scrollToText(text, offset = 110, ms = 1300) {
  const loc = page.getByText(text, { exact: false }).first();
  const y = await loc.evaluate((e, o) => e.getBoundingClientRect().top + window.scrollY - o, offset);
  await scrollTo(y, ms);
}
async function fastForward(fn, label = '') {
  await page.evaluate(() => window.__setFF(true));
  const s = now(); log('FF start', label);
  await fn();
  const e = now(); log('FF end', label, (e - s).toFixed(1) + 's');
  await page.evaluate(() => window.__setFF(false));
  ff.push([s, e]);
}
async function login(user) {
  await page.waitForSelector('button:has-text("Sign in")'); await sleep(3500);
  await typeInto('input:not([type=password])', user);
  await typeInto('input[type=password]', PW);
  const u = page.locator('input:not([type=password])').first(), p = page.locator('input[type=password]').first();
  if ((await u.inputValue()) !== user) await u.fill(user);
  if ((await p.inputValue()) !== PW) await p.fill(PW);
  await sleep(300);
  await click('button:has-text("Sign in")');
  try { await page.waitForSelector('text=Sign out', { timeout: 8000 }); }
  catch (e) { log('login retry'); await u.fill(user); await p.fill(PW); await click('button:has-text("Sign in")'); await page.waitForSelector('text=Sign out'); }
  await sleep(900);
}
async function signIn(user) { await page.goto(BASE); await login(user); }
async function signOut() { await click('button:has-text("Sign out")'); await page.waitForSelector('button:has-text("Sign in")'); await sleep(600); }
async function tab(name) { await click(page.locator('button', { hasText: new RegExp('^' + name + '$') }).first()); await sleep(700); }
async function customer(path) {
  const resp = await page.goto(PROD + path); const status = resp.status(); const body = await resp.text();
  await page.evaluate(([p, st, b]) => {
    const ok = st < 400 ? '#15803d' : st < 500 ? '#b45309' : '#b91c1c';
    const label = { 200: 'OK', 400: 'Bad Request', 500: 'Internal Server Error' }[st] || '';
    document.body.style.cssText = 'margin:0;background:#f1f5f9;font-family:Inter,Segoe UI,Arial,sans-serif';
    document.body.innerHTML = `<div style="max-width:980px;margin:120px auto;background:#fff;border-radius:16px;box-shadow:0 10px 40px rgba(0,0,0,.12);padding:40px 48px">
      <div style="font-size:15px;letter-spacing:.12em;text-transform:uppercase;color:#64748b">A customer's request to production (orders-service)</div>
      <div style="font:600 26px ui-monospace,Consolas,monospace;margin:14px 0 26px;color:#0f172a">GET ${p}</div>
      <div style="display:inline-block;background:${ok};color:#fff;font:700 30px Inter,Arial,sans-serif;padding:10px 22px;border-radius:10px">HTTP ${st} ${label}</div>
      <div style="font-size:15px;color:#64748b;margin:28px 0 8px">Response body</div>
      <pre style="font:22px/1.5 ui-monospace,Consolas,monospace;background:#0f172a;color:#e2e8f0;padding:20px 24px;border-radius:10px;white-space:pre-wrap;margin:0">${b.replace(/</g, '&lt;')}</pre></div>`;
  }, [path, status, body]);
  log('customer', path, status);
}
async function titleCard(html, ms) {
  await page.setContent(`<html><body style="margin:0;height:100vh;display:flex;align-items:center;justify-content:center;background:linear-gradient(135deg,#0f172a,#1e3a8a);font-family:Inter,Segoe UI,Arial,sans-serif;color:#fff">${html}</body></html>`);
  await page.evaluate(() => window.__setCap(''));
  await sleep(ms);
}

(async () => {
  const demo = spawn('/tmp/claude-0/s/797741362350/scratchpad/mvenv/bin/python',
    ['demo/run_demo.py', '--fresh', '--incident-after', '125', '--duration', '1800', '--no-github'],
    { cwd: '/home/user/AION', detached: true, stdio: ['ignore', fs.openSync(__dirname + '/demo.log', 'w'), fs.openSync(__dirname + '/demo.log', 'a')] });
  fs.writeFileSync(__dirname + '/demo.pid', String(demo.pid));
  const demoStart = Date.now();

  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, timezoneId: 'Asia/Kolkata', locale: 'en-IN',
    recordVideo: { dir: OUT, size: { width: 1440, height: 900 } } });
  await ctx.addInitScript(OVERLAY);
  page = await ctx.newPage();
  t0 = Date.now();
  page.on('dialog', async (d) => { log('dialog', d.message()); await sleep(1500); await d.accept(); });

  // 1. Title
  await titleCard(`<div style="text-align:center;max-width:1100px">
    <div style="font-size:22px;letter-spacing:.3em;color:#93c5fd">BE COMPUTER ENGINEERING · PROJECT STAGE I · 2026-27</div>
    <div style="font-size:84px;font-weight:800;margin:18px 0 6px">◆ AION</div>
    <div style="font-size:30px;font-weight:500">Autonomous Incident Observation &amp; Navigation</div>
    <div style="font-size:22px;color:#cbd5e1;margin-top:22px">Live demonstration of the working system — from a production error to a validated, human-approved fix</div>
    <div style="font-size:19px;color:#94a3b8;margin-top:42px">Aditya Bheke · Harshal Bhogawade · Malhar Bhoi &nbsp;|&nbsp; Guide: Dr. Yogesh Bahendwar<br>Ajeenkya DY Patil School of Engineering, Pune · Industry support: Source Tech, Pune</div></div>`, 7000);

  // 2. Login
  await page.goto(BASE); await sleep(800);
  await cap('1 · Secure sign-in', 'Every user signs in. Roles: viewer &lt; engineer &lt; approver &lt; admin. Passwords are PBKDF2-hashed; sessions expire; repeated failures lock the account.', 2500);
  await login('aditya');

  // 3. Incidents (empty)
  await cap('2 · Monitoring production', 'AION is watching the live <i>orders-service</i> (release v1.4.0), which is receiving customer traffic. No incidents yet — the background noise (cache misses, flaky payment gateway) is not reported as an incident.', 5500);

  // 4. System page: AI provider
  await click('a:has-text("System")'); await sleep(1500);
  await cap('3 · Choose the AI', 'Admins choose how AION gets its AI: a hosted model with an API key (Claude, OpenAI, Gemini, Groq…), a local model (Ollama / LM Studio), the MCP connector, or no LLM at all. Keys are stored encrypted.', 1500);
  const sel = page.locator('select').first();
  await click(sel, 300);
  await sel.selectOption('anthropic'); await sleep(1600);
  await sel.selectOption('ollama'); await sleep(1600);
  await sel.selectOption('mcp'); await sleep(1200);
  await cap('3 · Choose the AI — MCP connector', 'For this demo the AI is Claude, connected over the Model Context Protocol (MCP): it reads AION’s evidence and submits answers, but it has no tool to approve or deploy anything.', 600);
  await click('button:has-text("Save")'); await sleep(3200);

  // 5. Notifications
  await scrollToText('Notifications', 90);
  await cap('4 · Notifications', 'People are told when AION needs them — Slack, Discord or any JSON webhook. Here we add a webhook for the on-call team (the URL is stored encrypted).', 800);
  await typeInto('input[placeholder="e.g. on-call"]', 'on-call team');
  await page.locator('select').nth(1).selectOption('webhook'); await sleep(700);
  await typeInto(page.locator('label', { hasText: 'Webhook URL' }).locator('input'), 'http://127.0.0.1:9009/aion');
  const newInc = page.locator('label', { hasText: 'New incident' }).locator('input[type=checkbox]');
  if (!(await newInc.isChecked())) await click(newInc, 300);
  await click('button:has-text("Add channel")'); await sleep(1500);
  await click('button:has-text("Send test")'); await sleep(2200);

  // 6. Detection / security / deployments
  await scrollToText('Incident detection', 90);
  await cap('5 · Configuration at a glance', 'Detection: ≥ 5 errors in 60 s and a 3× spike over the 30-min baseline. Security: <b style="display:inline;color:#fde68a;text-transform:none;letter-spacing:0;font-size:16px">two-person rule</b> (2 approvals before deploy), secrets/PII redacted before anything reaches the AI. Below: deployment history recorded by CI/CD.', 3500);
  await scrollToText('Deployment history', 90); await sleep(3500);

  // 7. Wait for the bug to be triggered
  await click('a:has-text("Incidents")'); await sleep(800);
  await cap('6 · A faulty release meets real traffic', 'Release v1.4.0 added coupon expiry. Customers now start using the expired coupon SUMMER23…', 1000);
  await fastForward(async () => {
    const remaining = 125000 - (Date.now() - demoStart);
    if (remaining > 0) await sleep(remaining);
    await page.waitForSelector('text=TypeError', { timeout: 240000 });
  }, 'detection');
  await cap('6 · Incident detected automatically', 'Within seconds AION groups the new errors into one signature, sees the spike, and opens incident #1. No human was paged to find it.', 3500);

  // 8. Customer view (before)
  await customer('/orders/1004/total?coupon=SUMMER23'); await sleep(600);
  await cap('7 · What customers see', 'A customer applying coupon SUMMER23 gets <i>HTTP 500 Internal Server Error</i> from production.', 4000);
  await page.goBack(); await sleep(1200);

  // 9. Incident detail while the AI works
  await click(page.locator('text=TypeError').first()); await sleep(1500);
  await cap('8 · Automated investigation', 'The pipeline runs on its own: correlate the error with recent Git commits, ask the AI for a root cause, then a patch. Production is locked meanwhile — nothing can be deployed.', 4500);
  await cap('8 · The AI agent answers over MCP', 'AION publishes an evidence pack as a task; the connected AI agent (Claude) reads it and submits a root-cause analysis, then a code fix. AION checks every answer.', 500);
  await fastForward(async () => {
    await page.waitForSelector('text=Human approval required', { timeout: 600000 });
  }, 'ai+validation');
  await sleep(800);
  await cap('9 · Stopped at the approval gate', 'The fix passed all validation checks — and stopped. Only people can move it further; with the two-person rule, two different approvers are needed.', 4500);

  // 10. Tabs
  await scrollToText('Root cause', 140); await sleep(400);
  await cap('10 · Root cause — grounded in evidence', 'The diagnosis names the faulty commit — the coupon-expiry change shipped in v1.4.0 — with a calibrated confidence. Every fact cites an evidence ID (TRACE-1, LOG-2, COMMIT-…); inferences are kept separate from observations.', 1500);
  await scrollTo(await page.evaluate(() => window.scrollY + 520), 1500); await sleep(3500);
  await scrollToText('Root cause', 140, 900);
  await tab('Logs');
  await cap('11 · Logs', 'Thousands of raw log lines are collapsed into a few templates. The incident signature is highlighted; pre-existing noise is labelled and ignored. The stack trace is shown below.', 1200);
  await scrollTo(await page.evaluate(() => window.scrollY + 450), 1500); await sleep(2500);
  await scrollToText('Root cause', 140, 900);
  await tab('Git correlation');
  await cap('12 · Git correlation', 'Every recent commit is scored with reasons: it changed the failing line (git blame), shipped in the last deployment, touched files in the stack trace… The true culprit ranks first.', 5500);
  await tab('What the AI saw');
  await cap('13 · What the AI saw', 'The exact, bounded evidence pack sent to the AI — not raw logs. Secrets and personal data are masked before it leaves AION, and the redaction counts are shown here.', 1200);
  await scrollTo(await page.evaluate(() => window.scrollY + 400), 1500); await sleep(2800);
  await scrollToText('Root cause', 140, 900);
  await tab('Patch');
  await cap('14 · The AI-written fix', 'The patch is a commit on its own branch: unknown or expired coupons now get a clear HTTP 400 instead of a crash, plus a new regression test. The diff is shown line by line.', 1200);
  await scrollTo(await page.evaluate(() => window.scrollY + 450), 1800); await sleep(3200);
  await scrollToText('Root cause', 140, 900);
  await tab('Validation');
  await cap('15 · Validation — proof, not promises', 'Five deterministic checks: syntax, the new test fails on the old code, all unit tests pass, the fixed service starts in staging, and the real failing production requests are replayed — now fixed, while normal requests are unchanged.', 1200);
  await scrollTo(await page.evaluate(() => window.scrollY + 420), 1800); await sleep(4200);

  // 11. Approvals (two-person rule)
  await scrollTo(0, 1000);
  await cap('16 · Human approval #1 (Aditya, admin)', 'The approval is bound to this exact validated commit and recorded under the signed-in account.', 600);
  await typeInto('input[placeholder^="Comment"]', 'Reviewed RCA, diff and replay results. Approved.');
  await click('button:has-text("Approve patch")'); await sleep(2500);
  await cap('16 · Human approval #1 (Aditya, admin)', 'One of two approvals recorded. Deploy is still impossible — the two-person rule needs a second, different approver.', 3500);
  await signOut();

  await cap('17 · Roles are enforced', 'Malhar signs in with the <i>viewer</i> role: he can read everything, but no approve, reject or deploy buttons are offered (and the API refuses with 403).', 300);
  await signIn('malhar');
  await click(page.locator('text=TypeError').first()); await sleep(1500);
  await sleep(4000);
  await signOut();

  await cap('18 · Human approval #2 (Harshal, approver)', 'A second approver reviews the same fix and approves it.', 300);
  await signIn('harshal');
  await click(page.locator('text=TypeError').first()); await sleep(1500);
  await typeInto('input[placeholder^="Comment"]', 'Second review done. Approved.');
  await click('button:has-text("Approve patch")'); await sleep(2200);
  await cap('19 · Deploy to production', 'With two approvals, an approver deploys. AION fast-forwards main to the validated commit, the GitOps controller redeploys, and AION verifies that production runs the new commit.', 1500);
  await click('button:has-text("Deploy to production")');
  await fastForward(async () => { await page.waitForSelector('text=Resolved — fix deployed', { timeout: 180000 }); }, 'deploy');
  await sleep(500);
  await cap('19 · Resolved', 'Fix deployed and verified in production — a few minutes from the first error, with two humans in control of the final decision.', 4000);

  // 12. Customer view (after)
  await customer('/orders/1004/total?coupon=SUMMER23'); await sleep(600);
  await cap('20 · Production after the fix', 'The expired coupon now gets a clear <i>400 — Coupon SUMMER23 is invalid or expired</i> instead of a crash…', 3800);
  await customer('/orders/1002/total?coupon=WELCOME10'); await sleep(600);
  await cap('20 · Production after the fix', '…and valid coupons such as WELCOME10 still work exactly as before.', 3500);
  await page.goBack(); await page.goBack(); await sleep(1500);

  // 13. Audit trail
  await scrollToText('Root cause', 140, 600);
  await tab('Audit trail');
  await cap('21 · Complete audit trail', 'Every step and every actor is recorded: system:detector, system:correlator, the AI agent, system:validator, human:aditya, human:harshal, system:deployer.', 1200);
  await scrollTo(await page.evaluate(() => window.scrollY + 500), 2000); await sleep(3500);

  // 14. Rollback
  await scrollTo(0, 1000);
  await cap('22 · One-click rollback', 'If a deployed fix misbehaves, an approver can roll it back: AION reverts the fix with a new commit (history is kept), redeploys and verifies. Failed post-deploy checks trigger this automatically.', 1500);
  await click('button:has-text("Roll back this fix")');
  await fastForward(async () => { await page.waitForSelector('text=Rolled back — the fix was reverted', { timeout: 180000 }); }, 'rollback');
  await sleep(500);
  await cap('22 · Rolled back', 'Production is back on the previous code (verified). The incident re-opens, so engineers can re-run the investigation or close it.', 4500);

  // 15. Insights
  await click('a:has-text("Insights")'); await sleep(1500);
  await cap('23 · Insights', 'AION measures incident response automatically: time to detect (MTTD), time to a validated fix, human decision time, deploy time and time to resolve (MTTR).', 6000);

  // 16. Global audit + notifications deliveries
  await click('a:has-text("Audit trail")'); await sleep(1500);
  await cap('24 · System-wide audit log', 'The same append-only trail across all incidents, logins and configuration changes.', 4000);
  await click('a:has-text("System")'); await sleep(1500);
  await scrollToText('Notifications', 90);
  await sleep(1500); await page.reload(); await sleep(2000); await scrollToText('Notifications', 90);
  await click(page.getByText('Recent deliveries').first()); await sleep(800);
  await cap('25 · Notifications delivered', 'The on-call webhook received each event with a link to the incident: new incident, fix ready for approval, deployed, rolled back.', 5500);

  // 17. Closing
  await titleCard(`<div style="max-width:1150px">
    <div style="font-size:44px;font-weight:800;margin-bottom:22px">◆ AION — what you just saw</div>
    <div style="font-size:21px;line-height:1.75;color:#e2e8f0;columns:2;column-gap:60px">
    ✔ Sign-in with roles (viewer · engineer · approver · admin)<br>✔ Choice of AI: API key, local LLM, MCP connector or none<br>✔ Automatic incident detection from logs<br>✔ Git change correlation with reasons<br>✔ Evidence-grounded root-cause analysis<br>✔ Secret / PII redaction before the AI<br>✔ AI-written fix + regression test<br>✔ 5-step validation incl. staging &amp; request replay<br>✔ Two-person human approval gate<br>✔ Verified deployment &amp; one-click rollback<br>✔ Full audit trail<br>✔ Notifications &amp; incident metrics</div>
    <div style="font-size:18px;color:#94a3b8;margin-top:28px">Also built, not enabled in this recording: GitHub pull requests with a GitHub Actions CI gate, and validation inside an isolated Docker sandbox.</div></div>`, 9000);

  const vid = page.video();
  await ctx.close();
  const path = await vid.path();
  fs.writeFileSync(__dirname + '/ff.json', JSON.stringify({ video: path, ff, total: now() }));
  log('saved', path);
  await browser.close();
  try { process.kill(-demo.pid); } catch (e) {}
})().catch(async (e) => { console.error('FAILED', e); try { await page.screenshot({ path: __dirname + '/fail.png' }); } catch (_) {} process.exit(1); });
