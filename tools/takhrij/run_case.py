"""تشغيل حالة: python3 -m tools.takhrij.run_case fixtures/niyyat.json [مستوى 1|2|3]
يخرج تقريرًا نصيًا وملف JSON، ويفحص العتبات المسجّلة في thresholds.json قبل أي تشغيل."""
import json, os, sys
from .model import load_chains
from . import engine as E

HERE = os.path.dirname(__file__)


def main(argv):
    path = argv[1] if len(argv) > 1 else os.path.join(HERE, "fixtures", "niyyat.json")
    level = int(argv[2]) if len(argv) > 2 else 2
    fx = json.load(open(path, encoding="utf-8"))
    chains = load_chains(fx)
    th = json.load(open(os.path.join(HERE, "thresholds.json"), encoding="utf-8"))
    rep = E.analyze(chains, theta=th["theta"], base_cid=fx.get("base_cid"), focus=fx.get("focus"))
    print(fx.get("title", ""), "|", fx.get("declared", ""))
    print(E.render(rep, level))
    bad = []
    if len(chains) < th["min_chains_for_report"]:
        bad.append("سلاسل أقل من الحد الأدنى")
    for c in chains:
        if not c.url:
            bad.append(f"سلسلة بلا رابط تحقق: {c.cid}")
    out = os.environ.get("TAKHRIJ_OUT")
    if out:
        json.dump(rep, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=list)
    if bad:
        print("فشل البوابة:", "؛ ".join(bad)); return 1
    print("البوابة: نجحت (عتبات مسجّلة سلفًا)"); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
