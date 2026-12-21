# Which gallery pages to render, per style: every page a unit's pictures.toml or
# the Overview (overview.toml) names. Read at evaluation (plain TOML in the
# fragments' folders), so the gallery renders only these.
{
    lib,
    fragments,
}: let
    page = shot: lib.head (lib.splitString "--" shot);
    read = dir: let
        f = dir + "/pictures.toml";
    in
        if builtins.pathExists f
        then builtins.fromTOML (builtins.readFile f)
        else {};
    show = builtins.fromTOML (builtins.readFile ../overview.toml);

    # [ { style; shot; } ] of one pictures.toml (the mode switch's `[modes]` too)
    shotsOf = p:
        lib.optional (p ? showcase) {
            style = "filled";
            shot = p.showcase;
        }
        ++ lib.mapAttrsToList (_: shot: {
            style = "filled";
            inherit shot;
        }) (p.modes or {})
        ++ lib.concatMap (c:
            lib.optional (c ? motion) {
                style = "filled";
                shot = c.motion;
            }
            ++ map (s: {
                style = s.style or "filled";
                inherit (s) shot;
            }) (c.shot or []))
        (p.card or [])
        # The Plugins page's examples.
        ++ map (shot: {
            style = "filled";
            inherit shot;
        }) (lib.concatMap (e: e.shot or []) (p.example or []));

    all =
        lib.concatMap (d: shotsOf (read d)) (lib.attrValues fragments)
        ++ map (shot: {
            style = "filled";
            inherit shot;
        }) [show.hero];
    # Close-ups (pages named *Close: a part of a desktop scene) render at twice
    # the size, so they stay sharp when shown as large as a whole scene.
    scaleOf = p:
        if lib.hasSuffix "Close" p
        then 2
        else 1;
    keys = lib.unique (map (s: {
            inherit (s) style;
            scale = scaleOf (page s.shot);
        })
        all);
in {
    jobs = map (k:
        k
        // {
            pages = lib.unique (lib.filter (p: scaleOf p == k.scale) (map (s: page s.shot) (lib.filter (s: s.style == k.style) all)));
        })
    keys;
}
