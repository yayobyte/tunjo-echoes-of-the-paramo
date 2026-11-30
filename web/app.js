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
  let currentLang = "en";

  document.querySelectorAll(".copy-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const text = btn.dataset.copy || "";
      try {
        await navigator.clipboard.writeText(text);
        btn.textContent = currentLang === "es" ? "Copiado" : "Copied";
        btn.classList.add("copied");
        setTimeout(() => {
          btn.textContent = currentLang === "es" ? "Copiar" : "Copy";
          btn.classList.remove("copied");
        }, 1600);
      } catch {
        btn.textContent = currentLang === "es" ? "Seleccionar" : "Select & Copy";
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
      const cap = currentLang === "es" && btn.dataset.captionEs ? btn.dataset.captionEs : btn.dataset.caption || "Tunjo artwork";
      lightboxImg.alt = cap;
      lightboxCaption.textContent = cap;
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

  // ---------------------------------------------------------------------------
  // 7. Language Switcher (EN / ES)
  // ---------------------------------------------------------------------------
  const ES = {
    text: {
      "hero.subtitle": "Un Metroidvania 2D (vertical slice) en el alto páramo andino",
      "nav.install": "Instalar",
      "nav.controls": "Controles",
      "nav.gallery": "Galería",
      "credit.made": "Hecho con amor por Cristian (Yayo) Gutierrez",
      "about.title": "Echoes of the Páramo",
      "about.cta": "Última versión (GitHub)",
      "about.slice": "Vertical slice de 15–25 min",
      "install.title": "Guía de Instalación",
      "install.subtitle": "Elige tu plataforma. Las partidas se guardan por usuario y se conservan al actualizar.",
      "win.a.badge": "Opción A · Recomendada",
      "win.a.title": "Descargar y jugar (sin instalar Python)",
      "win.b.badge": "Opción B · Auto-actualizable",
      "win.b.title": "Comando en PowerShell (desde código fuente)",
      "steam.a.badge": "Pasos 1 y 2 · Lanzador",
      "steam.b.badge": "Pasos 3 y 4 · Primer inicio y mando",
      "steam.b.title": "Instalación automática, arte y control",
      "mac.a.badge": "Desde código fuente · Desarrollo",
      "mac.a.desc": "Funciona en Mac con Apple Silicon e Intel. Compatible con controles Xbox y PlayStation por Bluetooth/USB o teclado.",
      "mac.b.badge": "Aplicación empaquetada",
      "mac.b.desc": "Empaqueta una aplicación independiente para macOS (~40 MB) usando PyInstaller:",
      "btn.copy": "Copiar",
      "controls.title": "Controles",
      "controls.kb": "Teclado",
      "ctrl.move": "Moverse",
      "ctrl.or": "o",
      "ctrl.stick": "Stick izquierdo / Cruceta",
      "ctrl.drop": "Bajar por plataforma",
      "ctrl.rest": "Descansar en altar encendido",
      "ctrl.up": "Arriba",
      "ctrl.map": "Mapa",
      "ctrl.pause": "Pausa / Atrás",
      "gallery.title": "Galería de Arte y Biblioteca",
      "gallery.subtitle": "Haz clic en cualquier pieza para verla en tamaño completo. Tonos fríos de páramo con dorado como único acento cálido.",
      "gallery.hero": "Banner Hero de Steam · 1920 × 620",
      "gallery.titlebg": "Pintura de Pantalla de Título",
      "gallery.wide": "Cápsula Ancha · 920 × 430",
      "gallery.icon": "Ícono del Juego · 512 × 512",
      "footer.credits": "Fuentes: Fira Sans Condensed & Alegreya Sans (SIL OFL 1.1) · SFX: Kenney (CC0) y pla1554alaska (CC-BY 3.0) · Música y Arte: Artlist AI · Sprite 3D: Tripo AI + Blender",
    },
    html: {
      "hero.prompt": '<span>Pulsa</span> <span class="keycap">SPACE</span> <span>o</span> <span class="xbox-a" aria-label="Botón A">A</span> <span>para comenzar</span>',
      "about.p1": "Despertado al borde de una laguna sagrada seca, <strong>Tunjo</strong> —una pequeña figura votiva dorada— asciende por ocho salas interconectadas del alto páramo andino hacia un templo hundido donde nace la <strong>Niebla Hueca</strong>.",
      "about.p2": "Desarrollado en Python y <code>pygame-ce</code> para el curso de Computación Gráfica de la <em>Universidad Tecnológica de Pereira</em>; cada montaña, musgo, frailejón y adorno de interfaz se dibuja con algoritmos de rasterización escritos a mano.",
      "win.a.steps":
        '<li>Abre <a href="https://github.com/yayobyte/tunjo-echoes-of-the-paramo/releases/latest" target="_blank" rel="noopener noreferrer">GitHub Releases</a> y descarga <code>Tunjo-windows-….zip</code>.</li>' +
        "<li>Clic derecho en el archivo zip &rarr; <strong>Extraer todo…</strong></li>" +
        "<li>Abre la carpeta <code>Tunjo</code> extraída y haz doble clic en <strong>Tunjo.exe</strong>.</li>" +
        "<li>Si Windows SmartScreen muestra <em>&ldquo;Windows protegió su PC&rdquo;</em>, haz clic en <strong>Más información &rarr; Ejecutar de todas formas</strong> (el ejecutable no tiene firma digital).</li>",
      "win.a.note": "Las partidas se guardan en <code>%APPDATA%\\Tunjo</code>. Descarga una nueva versión cuando esté disponible para actualizar.",
      "win.b.desc": "Instala Git y Python 3.13 con <code>winget</code> si faltan, clona en <code>%LOCALAPPDATA%\\Programs\\Tunjo</code>, crea <code>.venv</code> y añade accesos directos en el Menú Inicio y Escritorio que se actualizan solos desde GitHub.",
      "win.b.steps":
        '<li>Pulsa <span class="keycap sm">Win</span>, escribe <code>PowerShell</code> y pulsa <span class="keycap sm">Enter</span> (no requiere administrador).</li>' +
        "<li>Pega y ejecuta:</li>",
      "win.b.note": "Registro de inicio: <code>%LOCALAPPDATA%\\Tunjo\\launch.log</code>. Opcional: añade el acceso directo a Steam como juego que no es de Steam.",
      "steam.a.title": "Añadir <code>tunjo.sh</code> como juego que no es de Steam",
      "steam.a.desc": "Requiere <code>git</code> y <code>python3</code> (3.12+), ya incluidos en Bazzite y SteamOS. <code>tunjo.sh</code> debe estar solo en su propia carpeta vacía.",
      "steam.a.steps1": "<li>En Modo Escritorio, abre una terminal (Konsole) y descarga el lanzador:</li>",
      "steam.a.steps2":
        "<li>En Steam: <strong>Juegos &rarr; Añadir un producto que no es de Steam a mi biblioteca… &rarr; Buscar…</strong></li>" +
        "<li>Cambia el filtro a <strong>Todos los archivos</strong>, elige <code>~/Games/Tunjo/tunjo.sh</code> y haz clic en <strong>Añadir programas seleccionados</strong>.</li>" +
        "<li>Clic derecho en la entrada &rarr; <strong>Propiedades</strong>: cámbiale el nombre a <strong>Tunjo: Echoes of the Páramo</strong>.</li>",
      "steam.b.steps":
        "<li><strong>Configurar el control:</strong> Abre Configuración del mando en Steam &rarr; <strong>Explorar configuraciones &rarr; Plantillas &rarr; Mando (Gamepad)</strong> &rarr; Aplicar. (Sin esta plantilla el juego solo verá teclas).</li>" +
        "<li><strong>Primer inicio:</strong> Pulsa <strong>Jugar</strong>. Clona el repositorio, crea <code>.venv</code>, instala <code>pygame-ce</code> y copia el arte de Steam GridDB automáticamente. (La pantalla queda en negro en la primera instalación; luego mostrará <em>&ldquo;Updating…&rdquo;</em>).</li>" +
        "<li><strong>Reinicia Steam</strong> (o cambia entre Modo Juego y Escritorio) para ver la carátula, el banner y el logo. Pon el ícono desde <code>~/Games/Tunjo/art_src/steamgriddb/icon_256x256.png</code>.</li>",
      "steam.b.note": "Opciones de lanzamiento: <code>TUNJO_NO_UPDATE=1 %command%</code> omite actualizaciones · <code>%command% --windowed</code> inicia en ventana · Log: <code>~/.local/state/tunjo/launch.log</code>.",
      "mac.a.title": "Ejecutar con Python 3.12+ y <code>pygame-ce</code>",
      "mac.a.note": "Omite <code>--windowed</code> para pantalla completa. Las partidas se guardan en <code>~/Library/Application Support/Tunjo/</code>.",
      "mac.b.title": "Compilar <code>dist/Tunjo.app</code>",
      "mac.b.note": "Como la app no está firmada con cuenta de desarrollador Apple, la primera vez haz <strong>clic derecho en Tunjo.app &rarr; Abrir &rarr; Abrir</strong> (o permítela en Ajustes del Sistema &rarr; Privacidad y seguridad).",
      "controls.subtitle": "Teclado y control funcionan al mismo tiempo. Reasignables en <code>data/bindings.json</code>.",
      "ctrl.jump": "Saltar <small>(mantén para saltar más alto)</small>",
      "ctrl.attack": "Atacar <small>(&uarr; arriba · &darr; en el aire para pogo)</small>",
      "ctrl.heal": "Curar <small>(mantén quieto)</small>",
    },
  };

  // Capture English defaults from the initial DOM
  const EN = { text: {}, html: {} };
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    EN.text[el.dataset.i18n] = el.textContent;
  });
  document.querySelectorAll("[data-i18n-html]").forEach((el) => {
    EN.html[el.dataset.i18nHtml] = el.innerHTML;
  });

  const langBtns = document.querySelectorAll(".lang-btn");

  function setLanguage(lang) {
    currentLang = lang === "es" ? "es" : "en";
    const dict = currentLang === "es" ? ES : EN;
    document.documentElement.lang = currentLang;

    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const val = dict.text[el.dataset.i18n];
      if (val !== undefined) el.textContent = val;
    });
    document.querySelectorAll("[data-i18n-html]").forEach((el) => {
      const val = dict.html[el.dataset.i18nHtml];
      if (val !== undefined) el.innerHTML = val;
    });

    langBtns.forEach((b) => {
      const active = b.dataset.lang === currentLang;
      b.classList.toggle("is-active", active);
      b.setAttribute("aria-pressed", String(active));
    });

    try {
      localStorage.setItem("tunjo_lang", currentLang);
    } catch {
      // ignore storage errors
    }
  }

  langBtns.forEach((btn) => {
    btn.addEventListener("click", () => setLanguage(btn.dataset.lang));
  });

  try {
    const saved = localStorage.getItem("tunjo_lang");
    if (saved === "es") setLanguage("es");
  } catch {
    // ignore storage errors
  }
})();
