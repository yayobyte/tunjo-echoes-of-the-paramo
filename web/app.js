/**
 * Tunjo: Echoes of the Páramo — Web UI interactions & TitleScene atmosphere.
 * Mirrors the cosine pan, drifting mist bands, rising gold motes, and
 * cubic-Bézier panel corner ornaments from src/ui/title_scene.py & widgets.py.
 */

(function () {
  "use strict";

  // ---------------------------------------------------------------------------
  // 1. Inject cubic-Bézier gold corner curls into every [data-panel]
  //    Control points mirror make_panel() in src/ui/widgets.py
  // ---------------------------------------------------------------------------
  const CORNER_SVG =
    '<svg viewBox="0 0 38 38" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">' +
    '<path d="M12 30 C12 12, 22 10, 34 12" stroke="#e8ba4a" stroke-width="2.2" stroke-linecap="round"/>' +
    '<path d="M14 22 C16 16, 20 15, 24 17" stroke="#e8ba4a" stroke-width="1.3" stroke-linecap="round"/>' +
    "</svg>";

  document.querySelectorAll("[data-panel]").forEach((panel) => {
    ["tl", "tr", "bl", "br"].forEach((pos) => {
      const corner = document.createElement("span");
      corner.className = `panel-corner ${pos}`;
      corner.innerHTML = CORNER_SVG;
      panel.appendChild(corner);
    });
  });

  // ---------------------------------------------------------------------------
  // 2. Title Scene atmosphere: cosine pan + mist bands + rising gold motes
  // ---------------------------------------------------------------------------
  const painting = document.getElementById("heroPainting");
  const canvas = document.getElementById("atmosphereCanvas");

  if (canvas) {
    const ctx = canvas.getContext("2d");
    const MOTE_COUNT = 36;
    const PAN_PERIOD = 70.0; // seconds, matches title_scene.py

    let width = 0;
    let height = 0;
    let dpr = 1;

    function resize() {
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = canvas.clientWidth;
      height = canvas.clientHeight;
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    window.addEventListener("resize", resize);
    resize();

    const motes = Array.from({ length: MOTE_COUNT }, () => ({
      x: Math.random() * (width || 1280),
      y: Math.random() * (height || 720),
      speed: 10 + Math.random() * 18,
      sway: 6 + Math.random() * 14,
      phase: Math.random() * Math.PI * 2,
      big: Math.random() < 0.3,
    }));

    const mistPuffs = [
      { yFrac: 0.56, speed: 12, alpha: 0.075, count: 10, seed: 1 },
      { yFrac: 0.74, speed: 22, alpha: 0.1, count: 12, seed: 2 },
    ].map((band) => {
      const puffs = [];
      for (let i = 0; i < band.count; i++) {
        puffs.push({
          offset: (i / band.count) + ((i * 37 % 10) / 100),
          rx: 120 + ((i * 53 + band.seed * 19) % 140),
          ry: 28 + ((i * 29 + band.seed * 11) % 34),
          dy: ((i * 41) % 40) - 20,
        });
      }
      return { ...band, puffs };
    });

    let lastTime = performance.now();
    let elapsed = 0;

    function tick(now) {
      const dt = Math.min((now - lastTime) / 1000, 0.05);
      lastTime = now;
      elapsed += dt;

      // Cosine pan of the páramo painting
      if (painting && painting.parentElement) {
        const travel = Math.max(0, painting.offsetWidth - painting.parentElement.clientWidth);
        const pan = -travel * (1 - Math.cos((2 * Math.PI * elapsed) / PAN_PERIOD)) / 2;
        painting.style.transform = `translate3d(${pan.toFixed(2)}px, 0, 0)`;
      }

      ctx.clearRect(0, 0, width, height);

      // Drifting mist bands
      ctx.save();
      for (const band of mistPuffs) {
        const baseY = height * band.yFrac;
        for (const puff of band.puffs) {
          const wrapW = width + puff.rx * 2;
          const rawX = (puff.offset * wrapW - elapsed * band.speed) % wrapW;
          const x = (rawX < 0 ? rawX + wrapW : rawX) - puff.rx;
          const grad = ctx.createRadialGradient(x, baseY + puff.dy, 0, x, baseY + puff.dy, puff.rx);
          grad.addColorStop(0, `rgba(190, 205, 210, ${band.alpha})`);
          grad.addColorStop(1, "rgba(190, 205, 210, 0)");
          ctx.fillStyle = grad;
          ctx.beginPath();
          ctx.ellipse(x, baseY + puff.dy, puff.rx, puff.ry, 0, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      ctx.restore();

      // Rising gold motes with additive glow
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      for (const mote of motes) {
        mote.y -= mote.speed * dt;
        mote.phase += dt * 1.3;
        if (mote.y < -16) {
          mote.y = height + 14;
          mote.x = Math.random() * width;
        }
        const mx = mote.x + Math.sin(mote.phase) * mote.sway;
        const r = mote.big ? 14 : 8;
        const grad = ctx.createRadialGradient(mx, mote.y, 0, mx, mote.y, r);
        grad.addColorStop(0, "rgba(232, 186, 74, 0.72)");
        grad.addColorStop(0.4, "rgba(232, 186, 74, 0.25)");
        grad.addColorStop(1, "rgba(232, 186, 74, 0)");
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(mx, mote.y, r, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();

      requestAnimationFrame(tick);
    }

    requestAnimationFrame(tick);
  }

  // Space / Enter on hero scrolls smoothly to #install
  document.addEventListener("keydown", (e) => {
    if (e.code === "Space" && window.scrollY < 120 && document.activeElement === document.body) {
      e.preventDefault();
      document.getElementById("install")?.scrollIntoView({ behavior: "smooth" });
    }
  });

  // ---------------------------------------------------------------------------
  // 3. Platform Install Tabs
  // ---------------------------------------------------------------------------
  const tabs = document.querySelectorAll(".platform-tab");
  const panels = document.querySelectorAll(".tab-panel");

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      const target = tab.dataset.tab;
      tabs.forEach((t) => {
        const active = t === tab;
        t.classList.toggle("is-active", active);
        t.setAttribute("aria-selected", String(active));
      });
      panels.forEach((p) => {
        const active = p.id === `panel-${target}`;
        p.classList.toggle("is-active", active);
        p.hidden = !active;
      });
    });
  });

  // ---------------------------------------------------------------------------
  // 4. Copy-to-Clipboard Buttons
  // ---------------------------------------------------------------------------
  document.querySelectorAll(".copy-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const text = btn.dataset.copy || "";
      try {
        await navigator.clipboard.writeText(text);
        btn.textContent = "Copied";
        btn.classList.add("copied");
        setTimeout(() => {
          btn.textContent = "Copy";
          btn.classList.remove("copied");
        }, 1600);
      } catch {
        btn.textContent = "Select & Copy";
      }
    });
  });

  // ---------------------------------------------------------------------------
  // 5. Controls Device Toggle (Keyboard vs Xbox / ROG Ally X)
  // ---------------------------------------------------------------------------
  const deviceBtns = document.querySelectorAll(".device-btn");
  const kbBinds = document.querySelectorAll(".control-bind.is-kb");
  const padBinds = document.querySelectorAll(".control-bind.is-pad");

  deviceBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const isPad = btn.dataset.device === "controller";
      deviceBtns.forEach((b) => b.classList.toggle("is-active", b === btn));
      kbBinds.forEach((el) => (el.hidden = isPad));
      padBinds.forEach((el) => (el.hidden = !isPad));
    });
  });

  // ---------------------------------------------------------------------------
  // 6. Art Lightbox
  // ---------------------------------------------------------------------------
  const lightbox = document.getElementById("lightbox");
  const lightboxImg = document.getElementById("lightboxImg");
  const lightboxCaption = document.getElementById("lightboxCaption");
  const lightboxClose = document.getElementById("lightboxClose");
  const lightboxBackdrop = document.getElementById("lightboxBackdrop");

  function closeLightbox() {
    if (!lightbox) return;
    lightbox.hidden = true;
    lightboxImg.src = "";
  }

  document.querySelectorAll("[data-lightbox]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (!lightbox) return;
      lightboxImg.src = btn.dataset.lightbox;
      lightboxImg.alt = btn.dataset.caption || "Tunjo artwork";
      lightboxCaption.textContent = btn.dataset.caption || "";
      lightbox.hidden = false;
    });
  });

  lightboxClose?.addEventListener("click", closeLightbox);
  lightboxBackdrop?.addEventListener("click", closeLightbox);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && lightbox && !lightbox.hidden) {
      closeLightbox();
    }
  });
})();
