// The docs version (147). The page knows only its own version; the root's
// versions.json (written by the Pages workflow) says which exist and which is
// the latest, so a frozen old version still lists the newer ones. Switching
// keeps the page when it exists in the other version, else opens its start.
// The root's 404 sends a removed version's URL to the same page at the latest.
(() => {
    const vp = document.querySelector(".vp");
    if (!vp) return;
    const mine = vp.dataset.version;
    const base = vp.dataset.base.replace(/\/$/, "");
    // The root copy of the latest has the root as its base; /v0.7/ has root/v0.7.
    const root = base.endsWith("/" + mine)
        ? base.slice(0, -mine.length - 1)
        : base;
    const basePath = new URL(base + "/").pathname;
    const here = location.pathname.startsWith(basePath)
        ? location.pathname.slice(basePath.length)
        : "";
    const at = (v, page) => `${root}/${v.path}${page}`;
    const go = async (v) => {
        const url = at(v, here);
        try {
            const r = await fetch(url, { method: "HEAD" });
            if (r.ok) return location.assign(url);
        } catch (e) {}
        location.assign(at(v, ""));
    };

    const pill = vp.querySelector(".vp-pill");
    const menu = vp.querySelector(".vm");
    const items = () => [...menu.querySelectorAll("[role=menuitemradio]")];
    // focus: "on" (the ticked item), "last", or null (a mouse click keeps it).
    const open = (focus) => {
        menu.hidden = false;
        pill.setAttribute("aria-expanded", "true");
        const all = items();
        const on = all.find((a) => a.getAttribute("aria-checked") === "true");
        ({ on: on || all[0], last: all.at(-1) })[focus]?.focus();
    };
    const close = (refocus) => {
        if (menu.hidden) return;
        menu.hidden = true;
        pill.setAttribute("aria-expanded", "false");
        if (refocus) pill.focus();
    };
    // A click from Enter or Space has no detail: then the menu takes the focus.
    pill.addEventListener("click", (e) =>
        menu.hidden ? open(e.detail === 0 ? "on" : null) : close(false),
    );
    pill.addEventListener("keydown", (e) => {
        if (e.key === "ArrowDown" || e.key === "ArrowUp") {
            e.preventDefault();
            open(e.key === "ArrowUp" ? "last" : "on");
        }
    });
    menu.addEventListener("keydown", (e) => {
        const all = items();
        const i = all.indexOf(document.activeElement);
        const to = {
            ArrowDown: (i + 1) % all.length,
            ArrowUp: (i - 1 + all.length) % all.length,
            Home: 0,
            End: all.length - 1,
        }[e.key];
        if (to !== undefined) {
            e.preventDefault();
            all[to].focus();
        } else if (e.key === "Tab") {
            close(false);
        } else if (e.key === " ") {
            e.preventDefault();
            document.activeElement.click();
        }
    });
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") close(vp.contains(document.activeElement));
    });
    document.addEventListener("pointerdown", (e) => {
        if (!vp.contains(e.target)) close(false);
    });
    vp.addEventListener("focusout", (e) => {
        if (e.relatedTarget && !vp.contains(e.relatedTarget)) close(false);
    });

    const show = ({ latest, versions }) => {
        const named = (id) => versions.find((v) => v.id === id);
        const old = here.match(/^(v\d+\.\d+|master)\/(.*)$/);
        if (document.querySelector("[data-404]") && old && !named(old[1])) {
            location.replace(`${root}/${old[2]}`);
            return;
        }
        const tpl = document.getElementById("vitem").content.firstElementChild;
        versions.forEach((v, n) => {
            if (n > 0 && versions[n - 1].id === "master")
                menu.append(document.createElement("hr"));
            const a = tpl.cloneNode(true);
            a.href = at(v, "");
            a.setAttribute("aria-checked", String(v.id === mine));
            const l = a.querySelector(".vl");
            l.textContent = v.id;
            const note =
                v.id === latest
                    ? ["tag", "latest"]
                    : v.id === "master"
                      ? ["small", "unreleased, daily"]
                      : v.note
                        ? ["small", v.note]
                        : null;
            if (note) {
                const s = document.createElement(
                    note[0] === "tag" ? "span" : "small",
                );
                if (note[0] === "tag") s.className = "tag";
                s.textContent = note[1];
                l.append(" ", s);
            }
            a.addEventListener("click", (e) => {
                if (e.ctrlKey || e.metaKey || e.shiftKey || e.button) return;
                e.preventDefault();
                close(false);
                if (v.id !== mine) go(v);
            });
            menu.append(a);
        });
        vp.hidden = false;

        const top = named(latest);
        const banner = document.getElementById("vbanner");
        if (!top || mine === latest || !banner) return;
        banner.textContent =
            mine === "master"
                ? "You're reading the docs for master (unreleased). "
                : `You're reading the docs for an older version (${mine}${
                      named(mine)?.note ? ", " + named(mine).note : ""
                  }). `;
        const a = document.createElement("a");
        a.href = at(top, "");
        a.textContent = `Latest: ${top.id}`;
        a.addEventListener("click", (e) => {
            e.preventDefault();
            go(top);
        });
        banner.append(a);
        banner.hidden = false;
    };
    fetch(`${root}/versions.json`)
        .then((r) => (r.ok ? r.json() : Promise.reject()))
        .then(show)
        .catch(() => {});
})();
