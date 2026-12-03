// A settings page: a part's chips combine and fill "Your changes" with every
// value that differs from its default; the picture follows the last clicked
// chip (each has one). On an app's page a stepper walks through the values of
// the setting last touched. The mode switch is a part without "Your changes".
// The copy buttons, and the search over the other settings.
(() => {
    const NONE = "# Nothing changed: the defaults apply.";

    // The mode switch's list is as tall as the picked one: its height eases
    // from the old list's to the new one's (the CSS transition), then lets go.
    const show = (part, view) => {
        const box = part.querySelector(".delta");
        const from = box ? box.offsetHeight : 0;
        part.querySelectorAll(".view").forEach((v) => {
            v.classList.toggle("on", v.dataset.view === view);
        });
        if (!box) return;
        box.style.height = "";
        const to = box.offsetHeight;
        if (from === to) return;
        box.style.height = `${from}px`;
        box.offsetHeight; // apply the start before the end
        box.style.height = `${to}px`;
        const done = (e) => {
            if (e && e.target !== box) return;
            box.style.height = "";
            box.removeEventListener("transitionend", done);
        };
        box.addEventListener("transitionend", done);
        if (getComputedStyle(box).transitionDuration === "0s") done();
    };

    // The changed values as config.toml (grouped by table) and as Nix lines.
    const lines = (part) => {
        const tables = new Map();
        const nix = [];
        part.querySelectorAll(".knob").forEach((k) => {
            const c = k.querySelector("input:checked");
            if (!c || c.hasAttribute("data-default")) return;
            const h = k.dataset.header;
            if (!tables.has(h)) tables.set(h, []);
            tables.get(h).push(`${k.dataset.name} = ${c.value}`);
            nix.push(`${k.dataset.nix} = ${c.dataset.nixv};`);
        });
        const toml = [...tables]
            .map(([h, ls]) => (h ? [h, ...ls] : ls).join("\n"))
            .join("\n\n");
        return { toml: toml || NONE, nix: nix.join("\n") || NONE };
    };

    const fill = (part) => {
        if (!part.querySelector("[data-out]")) return;
        const out = lines(part);
        part.querySelector('[data-out="toml"]').textContent = out.toml;
        part.querySelector('[data-out="nix"]').textContent = out.nix;
    };
    // The stepper's line: the setting last touched, its value, "n of N".
    const step = (part, knob) => {
        const now = part.querySelector("[data-now]");
        if (!now) return;
        const all = [...knob.querySelectorAll("input")];
        const i = all.findIndex((x) => x.checked);
        now.textContent = `${knob.dataset.title}: ${all[i].dataset.label}`;
        part.querySelector("[data-of]").textContent =
            `${i + 1} of ${all.length}`;
    };
    const choose = (c) => {
        const part = c.closest("[data-part]");
        const knob = c.closest(".knob");
        part.querySelectorAll(".knob").forEach((k) => {
            k.toggleAttribute("data-active", k === knob);
        });
        show(part, c.dataset.view);
        fill(part);
        step(part, knob);
    };
    // "click" too: a chip that is already on still brings its picture back.
    const pick = (e) => {
        const c = e.target.closest(".knob input");
        if (c && c.checked) choose(c);
    };
    document.addEventListener("click", (e) => {
        const b = e.target.closest("[data-step]");
        if (!b) return;
        const part = b.closest("[data-part]");
        const knob =
            part.querySelector(".knob[data-active]") ||
            part.querySelector(".knob");
        const all = [...knob.querySelectorAll("input")];
        const i = all.findIndex((x) => x.checked);
        const next =
            all[(i + Number(b.dataset.step) + all.length) % all.length];
        next.checked = true;
        choose(next);
    });
    // A chip's focus ring is for the keyboard only (_controls.scss).
    const root = document.documentElement;
    addEventListener("pointerdown", () => (root.dataset.pointer = ""), true);
    addEventListener("keydown", () => delete root.dataset.pointer, true);
    document.addEventListener("change", pick);
    document.addEventListener("click", pick);
    // Chips the browser restored (back, reload) are in the block from the start.
    document.querySelectorAll("[data-part]").forEach((p) => {
        const k = p.querySelector(".knob");
        if (!k) return;
        fill(p);
        step(p, k);
    });

    document.addEventListener("click", (e) => {
        const b = e.target.closest("button.copy");
        if (!b) return;
        const box = b.closest(".changes, .copyline");
        const pre = [...box.querySelectorAll("pre")].find(
            (p) => p.offsetParent !== null,
        );
        if (!pre || !navigator.clipboard) return;
        navigator.clipboard.writeText(pre.textContent).then(
            () => {
                b.classList.add("done");
                setTimeout(() => b.classList.remove("done"), 1200);
            },
            () => {},
        );
    });

    // The search: matching lines stay, their groups open; cleared, every
    // group goes back to how it started.
    document.addEventListener("input", (e) => {
        if (!e.target.matches("[data-find]")) return;
        const box = e.target.closest("[data-others]");
        const q = e.target.value.trim().toLowerCase();
        let any = false;
        box.querySelectorAll(".grp").forEach((g) => {
            let hits = 0;
            g.querySelectorAll(".k").forEach((k) => {
                const on = !q || k.dataset.q.includes(q);
                k.hidden = !on;
                if (on) hits++;
            });
            g.hidden = q !== "" && hits === 0;
            g.open = q ? hits > 0 : g.hasAttribute("data-open");
            any = any || hits > 0;
        });
        box.querySelector(".none").hidden = any;
    });
})();
