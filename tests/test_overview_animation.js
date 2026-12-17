/* Behaviour checks for entry animations, cancellation and reduced motion. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");

let nextFrame = 0;
const frames = new Map();
const observers = [];
const motion = {matches: false, addEventListener(_event, listener) { this.listener = listener; }};
const count = {dataset: {counterTarget: "2000"}, textContent: "2,000"};
const zero = {dataset: {counterTarget: "0"}, textContent: "0"};
const ring = {
  dataset: {progressTarget: "97.5"},
  style: {value: "97.5%", setProperty(_key, value) { this.value = value; }},
};
const workspace = {hidden: true, getClientRects() { return this.hidden ? [] : [{}]; }};
const overview = {
  hidden: false,
  getClientRects() { return workspace.hidden || this.hidden ? [] : [{}]; },
  querySelectorAll(selector) { return selector === "[data-counter-target]" ? [count, zero] : [ring]; },
};
const document = {
  readyState: "complete", body: {},
  getElementById(id) { return {"data-manager-workspace": workspace, "data-manager-overview": overview}[id]; },
};
vm.runInNewContext(fs.readFileSync(path.join(__dirname, "../src/treedex/assets/overview.js"), "utf8"), {
  document, window: {matchMedia: () => motion}, Intl,
  MutationObserver: class {
    constructor(callback) { this.callback = callback; observers.push(this); }
    observe() {} disconnect() {}
  },
  requestAnimationFrame(callback) { const id = ++nextFrame; frames.set(id, callback); return id; },
  cancelAnimationFrame(id) { frames.delete(id); },
});
function tick(time) {
  const pending = Array.from(frames.values());
  frames.clear();
  pending.forEach(callback => callback(time));
}
function visibility() { observers[0].callback([]); }
function dataChange(target) { observers[1].callback([{type: "attributes", target}]); }

// It stays readable before opening; entering starts both count and ring at zero.
assert.equal(count.textContent, "2,000");
workspace.hidden = false;
visibility();
assert.equal(count.textContent, "0");
assert.equal(ring.style.value, "0%");
assert.equal(frames.size, 1);
tick(0);
tick(500);
assert.ok(Number(count.textContent.replaceAll(",", "")) > 0);
assert.ok(parseFloat(ring.style.value) > 0 && parseFloat(ring.style.value) < 97.5);
const midway = count.textContent;
// DOM changes made by the animation must not restart it.
observers[1].callback([{type: "childList", target: count}]);
assert.equal(count.textContent, midway);
tick(1000);
assert.equal(count.textContent, "2,000");
assert.equal(zero.textContent, "0");
assert.equal(ring.style.value, "97.5%");
assert.equal(frames.size, 0);

// Both reopening the workspace and switching back to Overview replay it.
for (const node of [workspace, overview]) {
  node.hidden = true;
  visibility();
  node.hidden = false;
  visibility();
  assert.equal(count.textContent, "0");
  assert.equal(frames.size, 1);
  tick(2000);
  tick(2250);
  node.hidden = true;
  visibility();
  assert.equal(frames.size, 0);
  assert.equal(count.textContent, "2,000");
  node.hidden = false;
  visibility();
}

// Dataset changes replace the targets and do not leave competing frame loops.
count.dataset.counterTarget = "4000";
dataChange(count);
assert.equal(frames.size, 1);
assert.equal(count.textContent, "0");
tick(3000);
tick(4000);
assert.equal(count.textContent, "4,000");

// Reduced motion ends an active animation and skips subsequent entry animations.
overview.hidden = true;
visibility();
overview.hidden = false;
visibility();
assert.equal(count.textContent, "0");
motion.matches = true;
motion.listener();
assert.equal(frames.size, 0);
assert.equal(count.textContent, "4,000");
overview.hidden = true;
visibility();
overview.hidden = false;
visibility();
assert.equal(count.textContent, "4,000");
assert.equal(ring.style.value, "97.5%");
assert.equal(frames.size, 0);
console.log("Overview entry, count/ring progress, cancellation, data changes and reduced motion passed.");
