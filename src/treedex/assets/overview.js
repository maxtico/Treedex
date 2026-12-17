/* Animate Overview locally; the dataset and Dash callback state stay untouched. */
(() => {
  "use strict";
  const duration = 1000;
  const numberFormat = new Intl.NumberFormat("en-US", {maximumFractionDigits: 0});

  function initialize() {
    const workspace = document.getElementById("data-manager-workspace");
    const overview = document.getElementById("data-manager-overview");
    if (!workspace || !overview) return false;

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    let visible = false;
    let targets = [];
    let frame = null;

    function readTargets() {
      return [
        ...Array.from(overview.querySelectorAll("[data-counter-target]"), node => ({
          node, kind: "count", value: Number(node.dataset.counterTarget),
        })),
        ...Array.from(overview.querySelectorAll("[data-progress-target]"), node => ({
          node, kind: "ring", value: Number(node.dataset.progressTarget),
        })),
      ].filter(target => Number.isFinite(target.value));
    }

    function paint(progress) {
      for (const target of targets) {
        if (target.kind === "count") {
          target.node.textContent = numberFormat.format(Math.round(target.value * progress));
        } else {
          const percent = Math.max(0, Math.min(100, target.value * progress));
          target.node.style.setProperty("--stat-progress", `${percent}%`);
        }
      }
    }

    function finish() {
      if (frame !== null) cancelAnimationFrame(frame);
      frame = null;
      paint(1);
    }

    function animate() {
      finish();
      if (reducedMotion.matches || targets.length === 0) return;
      paint(0);
      let start = null;
      function tick(time) {
        if (start === null) start = time;
        const elapsed = Math.min(1, (time - start) / duration);
        paint(1 - Math.pow(1 - elapsed, 3));
        frame = elapsed < 1 ? requestAnimationFrame(tick) : null;
      }
      frame = requestAnimationFrame(tick);
    }

    function refresh() {
      const next = readTargets();
      const changed = next.length !== targets.length || next.some((target, index) => {
        const old = targets[index];
        return !old || target.node !== old.node || target.value !== old.value;
      });
      const nowVisible = workspace.getClientRects().length > 0 && overview.getClientRects().length > 0;
      const entered = nowVisible && !visible;
      if (changed) finish();
      targets = next;
      if (nowVisible && (entered || changed)) animate();
      else if (!nowVisible && visible) finish();
      visible = nowVisible;
    }

    // Only observe visibility and data changes. Per-frame text/style writes
    // must not restart the animation or create an observer feedback loop.
    const visibilityObserver = new MutationObserver(refresh);
    visibilityObserver.observe(workspace, {attributes: true, attributeFilter: ["style", "class"]});
    visibilityObserver.observe(overview, {attributes: true, attributeFilter: ["style", "class"]});
    const dataObserver = new MutationObserver(records => {
      if (records.some(record => record.type === "attributes" ||
          record.target.id === "data-manager-summary" || record.target.id === "data-manager-association")) {
        refresh();
      }
    });
    dataObserver.observe(overview, {
      childList: true, subtree: true, attributes: true,
      attributeFilter: ["data-counter-target", "data-progress-target"],
    });
    reducedMotion.addEventListener("change", () => {
      if (reducedMotion.matches) finish();
    });
    refresh();
    return true;
  }

  function mount() {
    if (initialize()) return;
    const observer = new MutationObserver(() => {
      if (initialize()) observer.disconnect();
    });
    observer.observe(document.body, {childList: true, subtree: true});
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", mount, {once: true});
  else mount();
})();
