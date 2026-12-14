export default function guideArena({ data: { stage, avatars } }) {
  // This script is loaded only on an explicit request. It reads layout, never form values.
  const root = document.querySelector(".st-key-view-arena");
  if (!root) return;
  const main = root.closest('[data-testid="stMain"]');
  const nav = document.querySelector(".st-key-arena-nav");
  const find = (selector) => root.querySelector(selector);
  const setup = stage === "setup";
  const steps = [];
  function step(el, title, copy, team = steps.length % 2) {
    if (el) steps.push({ el, title, copy, team });
  }
  const heads = root.querySelectorAll(".competitor-head");
  step(heads[0], "Hi, I’m Alpha!", "I’m the purple robot. We each need three gold cores and the green exit. You set the challenge and watch us choose our moves.", 0);
  step(heads[1], "And I’m Beta", "Look below our names to see who’s playing. In Practice, we follow different routes. In a live duel, two AI models play on identical maps.", 1);
  step(find(".arena-board"), "Read the map", "Tap or hover over a tile for a clue. Walls block us. A normal step costs 1 energy, but an orange hazard costs 3.");
  step(find(".stats"), "Watch the counters", "Picking up a core costs 1 energy. Watch the gold diamonds fill up. We need enough energy and actions left to escape.");
  if (setup) {
    step(find(".st-key-match-setup [data-testid=stButtonGroup]") || find(".st-key-match-setup h3"),
      "Choose a challenge", "Start with Practice. Model duel compares two AIs with the same instructions. Prompt test gives one AI two different strategies.");
    step(find(".st-key-route-settings"),
      "Difficulty and map seed", "Normal is the default. Easy gives us more energy and actions. Hard gives us fewer. The seed sets the layout. Reuse the same map and seed to try again, or click Shuffle to rotate or flip the map.");
  } else {
    step(find(".st-key-arena-tools"), "See what we see", "Show trails draws each route. Agent view hides tiles outside our latest observation. The turn counter tells you who’s ahead.");
    step(find(".st-key-chat-panel"), "Follow our choices", "Mission chat describes what we did. A live robot can share a goal with its move. It can use earlier feedback to avoid the same wall next time.");
    step(find("[data-testid=stExpander]"), "See the tools", "Open Technical details to see requests like move and collect. The game checks each request and sends the result back to the robot.");
  }
  step(nav?.querySelectorAll("[data-testid=stPageLink]")[2], "Change our instructions", "A prompt is an instruction. In Prompt Lab, try telling one of us to avoid hazards. Then compare our energy in Results.", 0);
  step(nav?.querySelector('[class*="st-key-learn-menu-"]'), "How does the AI work?", "Open Learn, then How It Works. Try Prompts, Tools, Memory and Evaluation to see how an AI chooses a move and learns from the result.", 1);
  if (setup) {
    step(find(".st-key-start-match"), "Ready to play?", "Start match begins the first turn. Choose Next turn to go slowly or Auto play to keep going. Mission chat explains each move.", 0);
  } else {
    const help = {
      playing: "Next turn advances both robots. Auto play keeps them moving. Pause to take a closer look, or Stop to compare results.",
      replay: "Use the replay slider to revisit your turns. Exit replay brings you back to the final result.",
      results: "Replay lets you revisit your turns. See results compares energy, actions and cores. New match lets you try another challenge."
    };
    step(find(".st-key-match-controls"), "Back to your match", help[stage], 0);
  }
  if (!steps.length || !main) return;

  document.getElementById("arena-tour")?.close();
  const previousScroll = main.scrollTop;
  const dlg = document.createElement("dialog");
  dlg.id = "arena-tour";
  dlg.setAttribute("aria-label", "How to play");
  dlg.innerHTML = `
    <div class="tour-ring" aria-hidden="true"></div>
    <section class="tour-bubble">
      <header>
        <div class="tour-avatar"><img alt=""></div>
        <div class="tour-speaker"><b></b><span></span></div>
        <button class="tour-skip" type="button">Skip tutorial <span aria-hidden="true">×</span></button>
      </header>
      <div class="tour-story" aria-live="polite" aria-atomic="true">
        <h2></h2><p></p>
      </div>
      <div class="tour-progress" aria-hidden="true"></div>
      <footer>
        <button type="button" class="tour-back">← Back</button>
        <button type="button" class="tour-next" autofocus></button>
      </footer>
    </section>`;
  document.body.appendChild(dlg);
  const get = selector => dlg.querySelector(selector);
  const ring = get(".tour-ring"), bubble = get(".tour-bubble");
  const next = get(".tour-next"), back = get(".tour-back");
  const clamp = (value, min, max) => Math.max(min, Math.min(value, max));
  const progress = steps.map(() => get(".tour-progress").appendChild(document.createElement("i")));
  let index = 0, done = false;
  // Keep the speech bubble out of the spotlight, including on narrow screens.
  function place() {
    if (!dlg.open) return;
    const target = steps[index].el;
    if (!target.isConnected) { dlg.close(); return; }
    const w = dlg.clientWidth, h = dlg.clientHeight, gap = 20;
    const bw = bubble.offsetWidth, bh = bubble.offsetHeight;
    function targetRect() {
      const box = target.getBoundingClientRect();
      if (target.matches(".competitor-head")) {
        const label = target.parentElement.querySelector(".model-name");
        if (label) box.height = label.getBoundingClientRect().bottom - box.top;
      }
      return box;
    }
    const bounds = () => {
      const r = targetRect();
      const left = clamp(r.left - 7, 6, w - 6), right = clamp(r.right + 7, 6, w - 6);
      const top = Math.max(6, r.top - 7);
      return {left, right, top, bottom: Math.min(h - 6, r.bottom + 7)};
    };
    const r = targetRect();
    const beside = Math.max(w - r.right, r.left) >= bw + gap + 20;
    if (r.top < 67 || r.bottom > h - 14 || (!beside && (r.top > h * .75 || Math.max(r.top, h - r.bottom) < bh + 42))) {
      const top = beside ? (h - r.height) / 2 : 76;
      main.scrollTop += r.top - Math.max(70, top);
    }
    let {left, right, top, bottom} = bounds();
    if (!beside && h - bottom < bh + gap + 12 && top < bh + gap + 12) {
      // At the bottom of a short viewport, keep the visible part of the target above or below the bubble.
      if (top > h - bottom) top = Math.min(bottom - 12, bh + gap + 12);
      else bottom = Math.max(top + 12, h - bh - gap - 12);
    }
    const cx = (left + right) / 2, cy = (top + bottom) / 2;
    Object.assign(ring.style, {left:left+"px",top:top+"px",width:(right-left)+"px",height:(bottom-top)+"px"});
    let x, y, side;
    if (beside) {
      x = w - right > left ? right + gap : left - gap - bw;
      y = clamp(cy - bh / 2, 12, h - bh - 12);
      side = x > left ? "left" : "right";
    } else {
      x = clamp(cx - bw / 2, 12, w - bw - 12);
      y = h - bottom >= bh + gap + 10 ? bottom + gap : top - gap - bh;
      side = y > top ? "top" : "bottom";
    }
    x = clamp(x, 12, w - bw - 12);
    y = clamp(y, 12, h - bh - 12);
    bubble.dataset.side = side;
    bubble.style.setProperty("--arrow-x", clamp(cx - x, 26, bw - 26) + "px");
    bubble.style.setProperty("--arrow-y", clamp(cy - y, 26, bh - 26) + "px");
    bubble.style.transform = "translate3d("+x+"px,"+y+"px,0)";
  }
  function show(i) {
    index = i;
    const s = steps[i];
    dlg.dataset.team = s.team;
    get(".tour-avatar img").src = avatars[s.team];
    get(".tour-speaker b").textContent = s.team ? "Beta" : "Alpha";
    get(".tour-speaker span").textContent = "How to play · " + (i+1) + " of " + steps.length;
    get("h2").textContent = s.title;
    const words = s.copy.split(" ").map((word, n) => {
      const span = document.createElement("span");
      span.textContent = word + " ";
      span.style.animationDelay = (60 + n * 29) + "ms";
      return span;
    });
    get(".tour-story p").replaceChildren(...words);
    progress.forEach((el, n) => el.classList.toggle("past", n <= i));
    back.disabled = i === 0;
    next.textContent = i === steps.length - 1 ? "Got it ✓" : "Next →";
    if (i === 0) next.focus({preventScroll:true});
    place();
  }
  function advance() {
    if (index + 1 < steps.length) show(index + 1);
    else { done = true; dlg.close(); }
  }
  next.onclick = advance;
  back.onclick = () => { if (index) show(index - 1); };
  get(".tour-skip").onclick = () => dlg.close();
  dlg.onkeydown = event => {
    if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
      event.preventDefault();
      if (event.key === "ArrowRight") advance();
      else if (index) show(index - 1);
    }
  };
  const observer = new ResizeObserver(place);
  const watcher = new MutationObserver(() => { if (!root.isConnected) dlg.close(); });
  dlg.onclose = () => {
    observer.disconnect();
    watcher.disconnect();
    window.removeEventListener("resize", place);
    dlg.remove();
    if (root.isConnected) {
      if (!done) main.scrollTop = previousScroll;
      (done ? steps[index].el.querySelector("button:not(:disabled)") : find(".st-key-guide-button button"))?.focus({preventScroll:true});
    }
  };
  dlg.showModal();
  show(0);
  window.addEventListener("resize", place);
  observer.observe(bubble);
  observer.observe(root);
  watcher.observe(main, {childList:true, subtree:true});
  requestAnimationFrame(() => dlg.classList.add("tour-ready"));
  return () => { if (dlg.open) dlg.close(); };
}
