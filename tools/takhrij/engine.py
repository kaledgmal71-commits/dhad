"""محرك التخريج الحتمي (المرحلة ١): مجموعات الصحابة، الطبقات، المدار، المتابعات، الشواهد، التقديم بمستويات.
لا يقرر مدارًا بغير دليل إسنادي محسوب؛ كل ناتج موسوم بأنه «بحسب المحصور» ما دام الحصر غير مستوفى."""
from collections import defaultdict
from .model import Chain, display

SCOPE_NOTE = "بحسب المحصور فقط؛ الحصر غير مستوفى حتى يُثبَت استيفاؤه"


def split_complete(chains):
    ok = [c for c in chains if c.complete]
    partial = [c for c in chains if not c.complete]
    return ok, partial


def by_companion(chains):
    g = defaultdict(list)
    for c in chains:
        g[c.companion].append(c)
    return dict(g)


def routes(group):
    """الطرق المستقلة بالمعنى الإسنادي: سلسلة رواة واحدة قد يخرّجها عدة مصنفين (اتحاد الأصل)."""
    r = defaultdict(list)
    for c in group:
        r[c.nodes].append(c)
    return dict(r)


def width_profile(group):
    """لكل طبقة (عمق) عدد الرواة المختلفين فيها وأسماؤهم؛ التصنيف لكل طبقة لا للحديث كله."""
    depth = max(len(c.nodes) for c in group)
    prof = []
    for d in range(depth):
        ids = sorted({c.nodes[d] for c in group if len(c.nodes) > d})
        n = len(ids)
        label = "فرد" if n == 1 else ("عزيز" if n == 2 else "مشهور")
        prof.append({"depth": d, "width": n, "narrators": ids, "label": label})
    return prof


def solitary_points(profile):
    return [p for p in profile if p["width"] == 1]


def _prefix_counts(group):
    cnt = defaultdict(set)
    kids = defaultdict(set)
    for c in group:
        for d in range(1, len(c.nodes) + 1):
            p = c.nodes[:d]
            cnt[p].add(c.cid)
            if d < len(c.nodes):
                kids[p].add(c.nodes[d])
    return cnt, kids


def common_prefix_pivot(group):
    """الأساس القديم: نهاية البادئة المشتركة بين كل السلاسل (هشّ أمام سلسلة شاذة)."""
    first = group[0].nodes
    n = 0
    for i in range(min(len(c.nodes) for c in group)):
        if all(c.nodes[i] == first[i] for c in group):
            n = i + 1
        else:
            break
    return first[:n]


def find_pivots(group, theta=0.8, min_chains=4):
    """المدار: أعمق بادئة يمرّ بها ≥ theta من السلاسل ويتفرع تحتها ≥ 2.
    قليل الطرق (< min_chains) أو بلا تفرع كافٍ: الصحابي هو المدار بحكم القاعدة، لا ادعاء مدار آخر."""
    n = len({c.cid for c in group})
    cnt, kids = _prefix_counts(group)
    comp = group[0].nodes[0]
    ev = {"النوع": "حسابي", "السلاسل": n, "العتبة": theta, "حد_الاكتمال": SCOPE_NOTE}
    if n < min_chains:
        return {"kind": "الصحابي بحكم القاعدة (طرق قليلة)", "pivots": [(comp,)], "evidence": ev,
                "outside": []}
    cands = [p for p, ids in cnt.items()
             if len(ids) / n >= theta and len(kids.get(p, ())) >= 2]
    if not cands:
        return {"kind": "لا مدار بحسب المحصور", "pivots": [], "evidence": ev, "outside": []}
    maximal = [p for p in cands if not any(q != p and q[:len(p)] == p for q in cands)]
    maximal.sort(key=lambda p: (-len(p), p))
    kind = "مدار" if len(maximal) == 1 else "مدارات متعددة"
    pivot = maximal[0]
    outside = sorted(cid for cid in {c.cid for c in group}
                     if not any(c.cid == cid and c.nodes[:len(pivot)] == pivot for c in group))
    out_detail = []
    for p in maximal:
        out_detail.append({"prefix": p, "coverage": round(len(cnt[p]) / n, 3), "chains": len(cnt[p]),
                           "children": sorted(kids[p])})
    ev["المدارات"] = out_detail
    return {"kind": kind, "pivots": maximal, "evidence": ev, "outside": outside}


def mutabaat(base: Chain, group, focus: int):
    """المتابعات للراوي المحور base.nodes[focus]. تامة: يفترق التابع عند موضع المحور نفسه (عن الشيخ نفسه)؛
    قاصرة: يفترق قبله (يجتمع مع الأصل عند من فوق شيخ المحور). من يشارك المحور نفسه ليس متابعًا له."""
    if not (1 <= focus < len(base.nodes)):
        raise ValueError("موضع المحور خارج السند")
    res = defaultdict(lambda: {"chains": [], "mukharrijin": set()})
    for c in group:
        if c.cid == base.cid or c.companion != base.companion:
            continue
        j = 0
        m = min(len(c.nodes), len(base.nodes))
        while j < m and c.nodes[j] == base.nodes[j]:
            j += 1
        if j > focus or j >= len(c.nodes):
            continue                      # يشارك المحور نفسه أو سلسلة ناقصة عند الافتراق
        kind = "تامة" if j == focus else "قاصرة"
        key = (kind, base.nodes[j - 1], j, c.nodes[j])
        res[key]["chains"].append(c.cid)
        res[key]["mukharrijin"].add(c.mukharrij)
    out = []
    for (kind, agree, j, follower), v in sorted(res.items(), key=lambda kv: (kv[0][0], kv[0][2], kv[0][3])):
        out.append({"النوع": kind, "المتابَع": base.nodes[focus], "المتابِع": follower,
                    "موضع_الاتفاق": agree, "موضع_الافتراق": j,
                    "المخرِّجون": sorted(v["mukharrijin"]), "السلاسل": sorted(v["chains"]),
                    "الوسم": "مستنتجة", "حد": SCOPE_NOTE})
    return out


def shawahid(base: Chain, chains):
    """الشواهد: مجموعات صحابة آخرين للحديث نفسه (يُقرَّر اتحاد الحديث خارج المحرك لا بالتشابه اللفظي).
    درجة تشابه المتن وصلاحيته للاعتبار لا تُحسبان هنا: تبقيان None حتى يُقاس المتن ويُنسب الحكم لقائله."""
    out = []
    for comp, grp in sorted(by_companion(chains).items()):
        if comp == base.companion:
            continue
        done, partial = split_complete(grp)
        out.append({"الصحابي": comp, "التابعون": sorted({c.nodes[1] for c in done if len(c.nodes) > 1}),
                    "السلاسل": sorted(c.cid for c in grp), "المصادر": sorted({c.mukharrij for c in grp}),
                    "ناقصة": sorted(c.cid for c in partial),
                    "تشابه_المتن": None, "صلاحية_الاعتبار": None, "ملاحظات_النقاد": []})
    return out


def homonyms(chains):
    """أسماء متماثلة بمعرّفات مختلفة: تُنبَّه ولا تُدمج."""
    seen = defaultdict(set)
    for c in chains:
        for nid in c.nodes:
            seen[display(nid)].add(nid)
    return {k: sorted(v) for k, v in seen.items() if len(v) > 1}


def possible_same(chains):
    """اسم مختصر هو بداية اسم أطول (سفيان / سفيان بن عيينة): احتمال هوية واحدة يُنبَّه إليه ولا يُدمَج."""
    names = {display(n) for c in chains for n in c.nodes}
    out = []
    for a in sorted(names):
        for b in sorted(names):
            if a != b and b.startswith(a + " "):
                out.append([a, b])
    return out


def analyze(chains, theta=0.8, base_cid=None, focus=None):
    done, partial = split_complete(chains)
    groups = by_companion(done)
    rep = {"companions": {}, "homonyms": homonyms(chains), "possible_same": possible_same(chains),
           "partial": sorted(c.cid for c in partial), "total_chains": len(chains)}
    for comp, grp in sorted(groups.items()):
        rts = routes(grp)
        prof = width_profile(grp)
        rep["companions"][comp] = {
            "chains": len(grp),
            "routes": len(rts),
            "route_list": [{"nodes": list(k), "mukharrijin": sorted(c.mukharrij for c in v),
                            "chains": sorted(c.cid for c in v)} for k, v in sorted(rts.items())],
            "width": prof,
            "solitary": [{"depth": p["depth"], "narrator": p["narrators"][0]} for p in solitary_points(prof)],
            "pivot": find_pivots(grp, theta),
            "baseline_common_prefix": list(common_prefix_pivot(grp)),
        }
    if base_cid and focus is not None:
        base = next(c for c in chains if c.cid == base_cid)
        rep["mutabaat"] = mutabaat(base, groups[base.companion], focus)
        rep["shawahid"] = shawahid(base, chains)
    return rep


def render(rep, level=1):
    """تقديم بمستويات (١ مختصر، ٢ متوسط، ٣ تفصيلي). القاعدة: لا يسقط طريق في أي مستوى."""
    lines = []
    for comp, d in rep["companions"].items():
        lines.append(f"الصحابي: {display(comp)} — {d['routes']} طريقًا، {d['chains']} سلسلة (بحسب المحصور)")
        piv = d["pivot"]
        lines.append("المدار: " + (" ← ".join(display(x) for x in piv["pivots"][0]) if piv["pivots"] else "لا شيء")
                     + f" [{piv['kind']}]")
        for r in d["route_list"]:
            tail = " ← ".join(display(x) for x in r["nodes"])
            lines.append(f"• {tail}: " + "، ".join(r["mukharrijin"]))
            if level >= 3:
                lines.append("   سلاسل: " + "، ".join(r["chains"]))
        if level >= 2:
            lines.append("الطبقات: " + "، ".join(f"{p['depth']}:{p['label']}({p['width']})" for p in d["width"]))
    if level >= 2 and "mutabaat" in rep:
        for m in rep["mutabaat"]:
            lines.append(f"متابعة {m['النوع']}: {display(m['المتابِع'])} للمتابَع {display(m['المتابَع'])} "
                         f"(اتفاق عند {display(m['موضع_الاتفاق'])})")
    if level >= 2 and rep.get("homonyms"):
        lines.append("تنبيه أسماء متماثلة لم تُدمج: " + "؛ ".join(rep["homonyms"]))
    if level >= 3 and rep.get("partial"):
        lines.append("سلاسل ناقصة خارج الحساب: " + "، ".join(rep["partial"]))
    return "\n".join(lines)


def route_set(rep):
    return {tuple(r["nodes"]) for d in rep["companions"].values() for r in d["route_list"]}
