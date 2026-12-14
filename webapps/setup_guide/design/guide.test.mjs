// Tests for the guide's logic script, loaded out of index.html (same folder) without a browser.
// Run from the repo root: node --test webapps/setup_guide/design/guide.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const html = readFileSync(new URL("./index.html", import.meta.url), "utf8");
const code = html.match(/<script id="guide-logic">([\s\S]*?)<\/script>/)[1];
const G = vm.runInNewContext(code + "\n;SetupGuide", {});

const STEP_IDS = [
  "image",
  "deploy-connection",
  "deployer-template",
  "deployer-run",
  "dhis2-connection",
  "config",
  "orchestrator",
];
const WS = "https://app.openhexa.org/workspaces/my-first-snt-workspace/";
const CARDS = () => [...G.STEPS, G.ERA5_CARD];

function memStorage(initial = {}) {
  const m = new Map(Object.entries(initial));
  return {
    getItem: (k) => (m.has(k) ? m.get(k) : null),
    setItem: (k, v) => m.set(k, String(v)),
  };
}
function brokenStorage() {
  const fail = () => {
    throw new Error("SecurityError");
  };
  return { getItem: fail, setItem: fail };
}
// Arrays and objects made inside the vm sandbox have other prototypes: copy before deepEqual.
const local = (x) => JSON.parse(JSON.stringify(x));
const step = (id) => G.STEPS.find((s) => s.id === id);
const copies = (card) => card.actions.filter((a) => a.copy).map((a) => a.copy);
const allLinks = () =>
  CARDS().flatMap((c) => [...c.actions, ...c.side].filter((x) => x.link).map((x) => x.link));

// --- step content -------------------------------------------------------------------------

test("the seven steps are in the spec's order, and the ERA5 card is separate", () => {
  assert.deepEqual(local(G.STEPS.map((s) => s.id)), STEP_IDS);
  assert.equal(G.ERA5_CARD.id, "era5");
});

test("every card has an icon, a title, actions, and a side box with a why and a done note", () => {
  for (const c of CARDS()) {
    assert.ok(c.icon && c.title, c.id);
    assert.ok(c.actions.length >= 2, c.id + " has too few actions");
    const kinds = c.side.map((n) => n.kind);
    assert.ok(kinds.includes("why") && kinds.includes("done"), c.id + " side: " + kinds);
    for (const n of c.side) assert.ok(["why", "warn", "done", "fail"].includes(n.kind), n.kind);
  }
});

test("each action is one short line, and every card opens at least one page", () => {
  for (const c of CARDS()) {
    assert.ok(c.actions.some((a) => a.link), c.id + " has no link");
    for (const a of c.actions) {
      assert.ok(a.text && a.text.length <= 90, c.id + ": " + a.text);
      assert.ok(!a.text.includes("\n"), c.id + ": " + a.text);
    }
  }
});

test("card 2 puts instructions between its two buttons", () => {
  const acts = step("deploy-connection").actions;
  const linkAt = acts.map((a, i) => (a.link ? i : -1)).filter((i) => i >= 0);
  assert.equal(linkAt.length, 2);
  assert.ok(linkAt[1] - linkAt[0] >= 3, "only " + (linkAt[1] - linkAt[0] - 1) + " actions between");
  const between = acts.slice(linkAt[0] + 1, linkAt[1]).map((a) => a.text).join(" | ");
  assert.ok(between.includes("Close the dialog"), between);
});

test("the steps carry the exact values to copy", () => {
  assert.ok(copies(step("image")).includes("blsq/openhexa-blsq-r-environment:latest"));
  assert.ok(copies(step("deploy-connection")).includes("openhexa-deploy"));
  assert.ok(copies(step("deploy-connection")).includes("token"));
  assert.deepEqual(local(copies(step("deployer-run"))), [G.RELEASE_TAG]);
  assert.equal(G.RELEASE_TAG, "v0.4.0");
  assert.ok(copies(G.ERA5_CARD).includes("api_key"));
  assert.ok(copies(G.ERA5_CARD).includes("climate-data-store"));
});

test("the deployer card shows its success lines and the empty-tag warning", () => {
  const side = step("deployer-run").side.map((n) => n.text).join(" ");
  for (const s of ["Pipelines: N/N deployed.", "Webapps: 2/2 installed or up to date.", "Cannot deploy:", "v1.0.0"])
    assert.ok(side.includes(s), s);
});

test("the orchestrator card handles the missing pipeline list before the extraction", () => {
  const texts = step("orchestrator").actions.map((a) => a.text);
  const missing = texts.findIndex((t) => t.includes("pipeline list"));
  const extract = texts.findIndex((t) => t.includes("DHIS2 extraction"));
  assert.ok(missing !== -1 && extract !== -1 && missing < extract, texts.join(" | "));
});

test("the config card names the button as OpenHEXA shows it", () => {
  const texts = step("config").actions.map((a) => a.text).join(" ");
  assert.ok(texts.includes("Publish to SNT_CONFIGURATION"), texts);
});

test("every workspace link resolves under the workspace, every outside link is Copernicus", () => {
  const links = allLinks();
  assert.ok(links.length >= 10, "only " + links.length + " links");
  for (const link of links) {
    const href = G.linkHref("my-first-snt-workspace", link);
    if (link.href) assert.ok(href.startsWith("https://cds.climate.copernicus.eu"), href);
    else assert.ok(href.startsWith(WS), href);
  }
});

// --- rich text --------------------------------------------------------------------------------

test("parseRich splits bold and code out of plain text", () => {
  assert.deepEqual(local(G.parseRich("Click **Edit** then paste `abc`.")), [
    { kind: "text", text: "Click " },
    { kind: "bold", text: "Edit" },
    { kind: "text", text: " then paste " },
    { kind: "code", text: "abc" },
    { kind: "text", text: "." },
  ]);
});

test("parseRich leaves an unclosed marker as plain text", () => {
  assert.deepEqual(local(G.parseRich("a **b")), [{ kind: "text", text: "a **b" }]);
  assert.deepEqual(local(G.parseRich("")), []);
});

test("every card's text uses only closed markers", () => {
  const texts = CARDS().flatMap((c) => [c.title, ...c.actions.map((a) => a.text), ...c.side.map((n) => n.text)]);
  for (const t of [...texts, ...G.PREREQUISITES]) {
    const plain = G.parseRich(t).filter((p) => p.kind === "text").map((p) => p.text).join("");
    assert.ok(!plain.includes("**") && !plain.includes("`"), t);
  }
});

// --- links, slug, progress ----------------------------------------------------------------------

test("workspaceUrl builds an app.openhexa.org workspace URL", () => {
  assert.equal(G.workspaceUrl("my-first-snt-workspace", "settings/"), WS + "settings/");
});

test("workspaceUrl URL-encodes an unexpected slug", () => {
  assert.ok(G.workspaceUrl("a b<", "x/").includes("a%20b%3C"));
});

test("parseSlugInput takes the slug out of a pasted workspace URL", () => {
  assert.equal(
    G.parseSlugInput(" https://app.openhexa.org/workspaces/my-first-snt-workspace/settings/ "),
    "my-first-snt-workspace",
  );
});

test("parseSlugInput accepts a bare slug and refuses anything else", () => {
  assert.equal(G.parseSlugInput("my-first-snt-workspace"), "my-first-snt-workspace");
  assert.equal(G.parseSlugInput("Not a slug!"), null);
  assert.equal(G.parseSlugInput(""), null);
});

test("resolveSlug prefers the slug OpenHEXA injects", () => {
  assert.equal(G.resolveSlug({ OPENHEXA: { workspaceSlug: "ws-a" } }, memStorage()), "ws-a");
});

test("resolveSlug falls back to the slug typed earlier, then to null", () => {
  assert.equal(G.resolveSlug({}, memStorage({ "snt_setup_guide.slug": "ws-b" })), "ws-b");
  assert.equal(G.resolveSlug({}, brokenStorage()), null);
  assert.equal(G.resolveSlug({}, null), null);
});

test("progress is kept per workspace", () => {
  assert.notEqual(G.progressKey("ws-a"), G.progressKey("ws-b"));
  const s = memStorage();
  G.saveProgress(s, "ws-a", ["image"]);
  assert.deepEqual(local(G.loadProgress(s, "ws-b")), []);
});

test("progress round-trips in step order", () => {
  const s = memStorage();
  assert.equal(G.saveProgress(s, "ws-a", ["config", "image"]), true);
  assert.deepEqual(local(G.loadProgress(s, "ws-a")), ["image", "config"]);
});

test("loadProgress survives corrupt JSON, blocked storage and old step ids", () => {
  assert.deepEqual(local(G.loadProgress(memStorage({ [G.progressKey("ws-a")]: "{oops" }), "ws-a")), []);
  assert.deepEqual(local(G.loadProgress(brokenStorage(), "ws-a")), []);
  assert.deepEqual(local(G.loadProgress(null, "ws-a")), []);
  const old = memStorage({ [G.progressKey("ws-a")]: JSON.stringify(["old-step", "image"]) });
  assert.deepEqual(local(G.loadProgress(old, "ws-a")), ["image"]);
});

test("saveProgress reports blocked storage instead of throwing", () => {
  assert.equal(G.saveProgress(brokenStorage(), "ws-a", ["image"]), false);
  assert.equal(G.saveProgress(null, "ws-a", ["image"]), false);
});

test("nextOpenStep is the first step not done", () => {
  assert.equal(G.nextOpenStep(["image"]), "deploy-connection");
  assert.equal(G.nextOpenStep(STEP_IDS), null);
});

test("progressLabel counts only real steps", () => {
  assert.equal(G.progressLabel(["image", "old-step"]), "1 of 7 done");
});
