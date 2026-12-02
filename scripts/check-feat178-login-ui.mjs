// Check the dedicated IdP's real, empty login form in a fresh local browser.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createHash, randomBytes } from "node:crypto";
import { once } from "node:events";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { setTimeout as delay } from "node:timers/promises";

const profile = await mkdtemp(path.join(tmpdir(), "yijie-feat178-login-"));
const chrome = spawn("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", [
  "--headless=new", "--disable-background-networking", "--disable-sync", "--no-first-run",
  "--no-default-browser-check", "--remote-debugging-pipe", "--user-data-dir=" + profile, "about:blank",
], { stdio: ["ignore", "ignore", "ignore", "pipe", "pipe"] });
const exited = once(chrome, "exit");
const pending = new Map();
let sequence = 0;
let buffer = "";
chrome.stdio[4].setEncoding("utf8").on("data", (chunk) => {
  buffer += chunk;
  let end;
  while ((end = buffer.indexOf("\0")) >= 0) {
    const message = JSON.parse(buffer.slice(0, end));
    buffer = buffer.slice(end + 1);
    const resolve = pending.get(message.id);
    if (resolve) resolve(message);
  }
});
function rpc(method, params = {}, sessionId) {
  const id = ++sequence;
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      pending.delete(id);
      reject(new Error(method + " timed out"));
    }, 15000);
    pending.set(id, (message) => {
      clearTimeout(timer);
      pending.delete(id);
      if (message.error) reject(new Error(method + " failed"));
      else resolve(message.result);
    });
    chrome.stdio[3].write(JSON.stringify({ id, method, params, sessionId }) + "\0");
  });
}

try {
  const url = new URL("https://localhost:18443/realms/yijie-178/protocol/openid-connect/auth");
  const fresh = () => randomBytes(32).toString("base64url");
  url.search = new URLSearchParams({
    client_id: "yijie-personal-desktop", redirect_uri: "http://127.0.0.1/oauth/callback",
    response_type: "code", scope: "openid", state: fresh(), nonce: fresh(), max_age: "0", prompt: "login",
    code_challenge_method: "S256", code_challenge: createHash("sha256").update(fresh()).digest("base64url"),
  });
  const { targetId } = await rpc("Target.createTarget", { url: "about:blank" });
  const { sessionId } = await rpc("Target.attachToTarget", { targetId, flatten: true });
  await rpc("Target.activateTarget", { targetId });
  const tab = (method, params) => rpc(method, params, sessionId);
  const evaluate = async (expression) => {
    const result = await tab("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
    assert(!result.exceptionDetails, "login page check raised an exception");
    return result.result.value;
  };
  const press = async (key, code, windowsVirtualKeyCode) => {
    for (const type of ["keyDown", "keyUp"]) {
      await tab("Input.dispatchKeyEvent", { type, key, code, windowsVirtualKeyCode });
    }
  };
  await tab("Page.navigate", { url: url.href });
  const deadline = Date.now() + 10000;
  while (!(await evaluate("document.readyState === 'complete' && !!document.querySelector('#phone')"))) {
    assert(Date.now() < deadline, "trusted login form unavailable");
    await delay(100);
  }
  const axe = await readFile(new URL("../../yijie-desktop/node_modules/axe-core/axe.min.js", import.meta.url), "utf8");
  await evaluate(axe + "\n;true");
  const accessible = async () => {
    const issues = await evaluate("axe.run(document).then(r => r.violations.filter(v => ['serious','critical'].includes(v.impact)).map(v=>v.id))");
    assert.deepEqual(issues, []);
  };
  for (const [width, height, color] of [[390, 844, "light"], [1200, 800, "dark"]]) {
    await tab("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false });
    await tab("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: color }] });
    assert(await evaluate("document.documentElement.scrollWidth <= innerWidth && send.disabled && login.disabled && !phone.value && !code.value"));
    await accessible();
    const policies = await evaluate(`Array.from(document.querySelectorAll(".agreement .policy-name"), name => {
      const rect = name.getBoundingClientRect();
      return { name: name.textContent, x: rect.x + rect.width / 2, y: rect.y + rect.height / 2 };
    })`);
    assert.deepEqual(policies.map(policy => policy.name), ["用户服务协议", "隐私政策"]);
    const loginUrl = await evaluate("location.href");
    for (const checked of [false, true]) {
      for (const { x, y } of policies) {
        for (const type of ["mousePressed", "mouseReleased"]) {
          await tab("Input.dispatchMouseEvent", { type, x, y, button: "left", clickCount: 1 });
        }
        assert(await evaluate("location.href") === loginUrl);
        assert.equal(await evaluate("agreement.checked"), checked);
        assert(await evaluate(`!document.querySelector('dialog[open], [role="dialog"], [role="alert"], [role="tooltip"]') &&
          Array.from(document.querySelectorAll('[role="status"]')).every(status => !status.textContent.trim())`));
      }
      await evaluate("code.focus()");
      await press("Tab", "Tab", 9);
      assert(await evaluate("document.activeElement === agreement"));
      await press(" ", "Space", 32);
      assert.equal(await evaluate("agreement.checked"), !checked);
      await press("Tab", "Tab", 9);
      assert(await evaluate("!document.activeElement.closest('.agreement')"));
    }
    console.log(JSON.stringify({ width, height, color, static_policy_names: policies.length, serious_or_critical: 0, sent_sms: false }));
  }
} finally {
  await rpc("Browser.close");
  await exited;
  await rm(profile, { recursive: true });
}
