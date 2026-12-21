"""نموذج بيانات التخريج (المرحلة ١): سلاسل وعقد وأوسمة. لا يدمج راويين بلا دليل.
قاعدة: هوية الراوي = معرّف nid يُعطيه من بنى البيانات؛ تشابه الاسم وحده لا يوحّد."""
from dataclasses import dataclass, field

TAGS = ("موثقة", "مستنتجة", "محتملة", "لم يتحقق")


def display(nid: str) -> str:
    """الاسم الظاهر: ما قبل # (اللاحقة تفرّق الهويات المتماثلة اسمًا)."""
    return nid.split("#", 1)[0]


@dataclass(frozen=True)
class Chain:
    cid: str
    mukharrij: str
    nodes: tuple            # معرّفات الرواة، الصحابي أولًا ثم نزولًا إلى شيخ المصنِّف
    source: str = ""        # كتاب وباب ورقم كما في المصدر
    url: str = ""           # طريق الوصول للتحقق
    tag: str = "لم يتحقق"   # موثقة/مستنتجة/محتملة/لم يتحقق
    complete: bool = True   # False: سند ناقص لا يدخل في حساب المدار
    note: str = ""

    def __post_init__(self):
        if not self.nodes:
            raise ValueError(f"سلسلة بلا رواة: {self.cid}")
        if self.tag not in TAGS:
            raise ValueError(f"وسم غير معروف: {self.tag}")

    @property
    def companion(self):
        return self.nodes[0]


def load_chains(obj: dict):
    out = []
    for c in obj["chains"]:
        out.append(Chain(cid=c["cid"], mukharrij=c["mukharrij"], nodes=tuple(c["nodes"]),
                         source=c.get("source", ""), url=c.get("url", ""),
                         tag=c.get("tag", "لم يتحقق"), complete=c.get("complete", True),
                         note=c.get("note", "")))
    ids = [c.cid for c in out]
    if len(ids) != len(set(ids)):
        raise ValueError("معرّفات سلاسل مكررة")
    return out
