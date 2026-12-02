// A settings page: a part's chips combine and fill "Your changes" with every
// value that differs from its default; the picture follows the last chip that
// has one. The copy buttons, and the search over the other settings.
(() => {
    const NONE = "# Nothing changed: the defaults apply.";

    const show = (part, view) => {
        part.querySelectorAll(".view").forEach((v) => {
            v.classList.toggle("on", v.dataset.view === view);
        });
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
        const out = lines(part);
        part.querySelector('[data-out="toml"]').textContent = out.toml;
        part.querySelector('[data-out="nix"]').textContent = out.nix;
    };
    // "click" too: a chip that is already on still brings its picture back.
    const pick = (e) => {
        const c = e.target.closest(".knob input");
        if (!c || !c.checked) return;
        const part = c.closest("[data-part]");
        if (c.dataset.view !== "-1") show(part, c.dataset.view);
        fill(part);
    };
    // A chip's focus ring is for the keyboard only (_controls.scss).
    const root = document.documentElement;
    addEventListener("pointerdown", () => (root.dataset.pointer = ""), true);
    addEventListener("keydown", () => delete root.dataset.pointer, true);
    document.addEventListener("change", pick);
    document.addEventListener("click", pick);
    // Chips the browser restored (back, reload) are in the block from the start.
    document.querySelectorAll("[data-part]").forEach((p) => {
        if (p.querySelector(".knob")) fill(p);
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
