// The search box: Zola's elasticlunr index, loaded on first focus; "/" focuses it.
(() => {
    const me = document.currentScript;
    const q = document.getElementById("q");
    const hits = document.getElementById("hits");
    if (!q || !hits) return;
    let index = null;
    const load = (src) =>
        new Promise((ok, fail) => {
            const s = document.createElement("script");
            s.src = src;
            s.onload = ok;
            s.onerror = fail;
            document.head.appendChild(s);
        });
    const ready = async () => {
        if (index) return index;
        await load(me.dataset.lunr);
        await load(me.dataset.index);
        index = elasticlunr.Index.load(window.searchIndex);
        return index;
    };
    const show = async () => {
        const text = q.value.trim();
        if (text.length < 2) {
            hits.hidden = true;
            return;
        }
        const found = (await ready())
            .search(text, { bool: "AND", expand: true })
            .slice(0, 8);
        hits.replaceChildren(
            ...found.map((r) => {
                const a = document.createElement("a");
                const d = r.doc;
                a.href = r.ref;
                a.innerHTML = "<b></b><span></span>";
                a.querySelector("b").textContent = d.title;
                a.querySelector("span").textContent = (d.body || "").slice(
                    0,
                    120,
                );
                return a;
            }),
        );
        if (!found.length) hits.textContent = "Nothing found.";
        hits.hidden = false;
    };
    q.addEventListener("focus", () => ready().catch(() => {}));
    q.addEventListener("input", show);
    q.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
            q.value = "";
            hits.hidden = true;
            q.blur();
        }
    });
    document.addEventListener("keydown", (e) => {
        if (e.key === "/" && document.activeElement !== q) {
            e.preventDefault();
            q.focus();
        }
    });
    document.addEventListener("click", (e) => {
        if (!e.target.closest(".search")) hits.hidden = true;
    });
})();
