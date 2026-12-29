const $ = (s) => document.querySelector(s);
document
  .querySelectorAll("[data-i]")
  .forEach((el) => (el.outerHTML = icon(el.dataset.i)));
const replay = mountReport($("#demo"), recording, { demo: true });
$("[data-play=watch]").onclick = () => {
  location.hash = "product";
  $("#product").scrollIntoView();
  replay.play(true);
};
const menuOpen = (on) => {
  $("#menu").classList.toggle("open", on);
  $("#toggle").setAttribute("aria-expanded", on);
  $("#toggle").innerHTML = icon(on ? "close" : "menu");
};
$("#toggle").onclick = (e) => {
  e.stopPropagation();
  menuOpen(!$("#menu").classList.contains("open"));
};
$("#landing").addEventListener("click", (e) => {
  if (!e.target.closest("#toggle")) menuOpen(false);
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && $("#menu").classList.contains("open")) {
    menuOpen(false);
    $("#toggle").focus();
  }
});
const features = [
  [
    "Understand the failure",
    "Parallax checks the failed GitHub Actions step, retrieves attendance.py at the exact commit and reproduces the bug. Two boundary cases fail before any changes.",
    `<div class="timeline"><div>${icon("branch")} GitHub Actions · 31c20f0</div><div>${icon("file")} attendance.py</div><code>assert not valid(60, 60)</code><div class="red">${icon("close")} AssertionError · Pass accepted at expiry</div></div>`,
  ],
  [
    "Investigate in parallel",
    "Qwen selects three candidate changes from a reviewed set. Each runs on its own Fly.io Sprite with the same test inputs.",
    graph(recording, 0, 9, false),
  ],
  [
    "Test every candidate",
    "Fixing the original failure is only part of the job. Rounding the age rejects a valid scan at 59.5 seconds. An earlier cutoff breaks three checks.",
    `<div class="term"><code>$ python3 run.py --ai --fly --run 52571916669</code>${compare(recording)}</div>`,
  ],
  [
    "Decide with evidence",
    "Only the exclusive boundary passes all eight checks. Review the diff and download the patch. You decide whether to apply it.",
    `<div class="sideDiff"><code>Original<br><span class="red">age &lt;= ttl</span></code><code>Proposed<br><span class="green">age &lt; ttl</span></code><p class="green">${icon("check")} 8 of 8 checks passed</p></div>`,
  ],
];
$("#features").innerHTML = features
  .map(
    ([name, text, visual], i) =>
      `<article class="feature reveal"><div><small>0${i + 1} / 04</small><h3>${name}</h3><p>${text}</p></div><div class="visual">${visual}</div></article>`,
  )
  .join("");
const observer = new IntersectionObserver((entries) =>
  entries.forEach((entry) => {
    if (entry.isIntersecting) {
      entry.target.classList.add("shown");
      observer.unobserve(entry.target);
    }
  }),
);
document.querySelectorAll(".reveal").forEach((el) => observer.observe(el));
