// Light · Dark · Auto in the header: Light and Dark set the scheme (and its
// mode, which picks the pictures) and are remembered per browser; Auto forgets
// the choice and the CSS follows the system. base.html applies the stored
// choice before the first paint.
(() => {
    const root = document.documentElement;
    const sw = document.querySelector(".sw");
    if (!sw) return;
    const schemes = { light: sw.dataset.light, dark: sw.dataset.dark };
    const mark = () => {
        sw.querySelectorAll("[data-t]").forEach((b) => {
            b.setAttribute(
                "aria-checked",
                String(b.dataset.t === root.dataset.theme),
            );
        });
    };
    sw.addEventListener("click", (e) => {
        const b = e.target.closest("[data-t]");
        if (!b) return;
        const t = b.dataset.t;
        if (t === "auto") {
            delete root.dataset.scheme;
            delete root.dataset.mode;
        } else {
            root.dataset.scheme = schemes[t];
            root.dataset.mode = t;
        }
        root.dataset.theme = t;
        try {
            if (t === "auto") localStorage.removeItem("spectra-docs-theme");
            else localStorage.setItem("spectra-docs-theme", t);
        } catch (e) {}
        mark();
    });
    mark();
})();
