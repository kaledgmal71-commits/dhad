"""دمج معيار في نواة — داخل مستودع ضاد فقط."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "merge_config.json"
DATASET_PATH = ROOT / "dataset_ilal.jsonl"
REPORT_PATH = ROOT / "merge_report.md"
REQUIRED_FIELDS = {"hadith", "source", "ruling", "refutation", "illa"}

def load_config():
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    assert config["no_merge_to_main"] is True, "الدمج في main ممنوع"
    assert config["branch"] == "feat/miyar-merged"
    return config

def load_dataset():
    rows = []
    for line_no, line in enumerate(DATASET_PATH.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        missing = REQUIRED_FIELDS - row.keys()
        assert not missing, f"سطر {line_no}: حقول ناقصة {missing}"
        rows.append(row)
    assert rows, "الملف dataset_ilal.jsonl فارغ"
    return rows

def build_text(row):
    return (
        f"الحديث: {row['hadith']}\n"
        f"المصدر: {row['source']}\n"
        f"الحكم: {row['ruling']}\n"
        f"العلة: {row['illa']}\n"
        f"الرد: {row['refutation']}"
    )

def main():
    config = load_config()
    rows = load_dataset()
    texts = [build_text(row) for row in rows]

    # هنا تُربط مكتبة التدريب (transformers + peft) بالنصوص أعلاه،
    # ويُدرَّب LoRA على القاعدة الواردة في merge_config.json،
    # ثم تُجرى اختبارات على 20 حديثاً جديداً قبل تسليم الـ adapter.
    REPORT_PATH.write_text(
        "# تقرير الدمج\n\n"
        f"- القاعدة: {config['base_model']}\n"
        f"- الفرع: {config['branch']}\n"
        f"- عدد أمثلة التدريب: {len(texts)}\n"
        "- الدمج في main: ممنوع\n",
        encoding="utf-8",
    )
    print(f"تم تجهيز {len(texts)} مثالاً. تقرير أولي في {REPORT_PATH}")

if __name__ == "__main__":
    main()
