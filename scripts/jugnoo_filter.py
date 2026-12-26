#!/usr/bin/env python3
"""Keep only records relevant to AEC upskilling.

  python3 jugnoo_filter.py records.csv --out relevant.xlsx [--profession architect]

--profession: use when the whole source is one register (architect | civil_engineer).
Group A: architect or civil engineer, with a matching topic in the text.
Group B: architect or civil engineer, no topic seen. Interest is unknown.
Group C: no profession, but the record (course, job, event) is about a matching topic.
"""
import argparse, sys
import re
import pandas as pd

PROFESSION = {
    "architect": r"\b(?<!software )(?<!solution )(?<!solutions )(?<!data )(?<!cloud )(?<!enterprise )(?<!systems )(?<!system )(?<!security )(?<!technical )architects?\b|\bb\.?\s?arch\b|\bm\.?\s?arch\b|council of architecture",
    "civil_engineer": r"\bcivil (?:and structural )?engineer(?:s|ing)?\b|\bstructural engineer(?:s|ing)?\b|\b(?:b\.?\s?tech|b\.?\s?e|m\.?\s?tech|diploma)\.?,?\s*(?:in\s+|\()?civil\b",
}
TOPIC = {
    "BIM": r"\bbim\b|building information model|\brevit\b|\bnavisworks\b|\bdynamo\b|iso 19650|\btekla\b",
    "Construction and project management": r"construction (?:and |& )?(?:project )?management|project management|\bprimavera\b|\bms project\b|\bpmp\b|quantity survey",
    "Infrastructure management": r"(?<!cloud )(?<!it )infrastructure (?:and |& )?(?:project )?(?:management|planning|development|engineering)|\bcivil 3d\b|\bhighways?\b|\bmetro rail\b",
}
IGNORE = {"source_url", "collected_at"}


def classify(text, default):
    prof = [k for k, p in PROFESSION.items() if re.search(p, text, re.I)]
    if not prof and default:
        prof = [default]
    topics = [k for k, p in TOPIC.items() if re.search(p, text, re.I)]
    group = "A" if prof and topics else "B" if prof else "C" if topics else "Out"
    return pd.Series({"group": group, "profession": ", ".join(prof), "topics": ", ".join(topics),
                      "interest": "topic mentioned" if topics else "unknown"})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv"); ap.add_argument("--out", required=True)
    ap.add_argument("--profession", choices=list(PROFESSION))
    a = ap.parse_args()
    df = pd.read_csv(a.csv, dtype=str, keep_default_na=False)
    cols = [c for c in df.columns if c not in IGNORE and not c.startswith("query_")]
    tags = df[cols].agg(" | ".join, axis=1).apply(classify, default=a.profession)
    df = pd.concat([tags, df], axis=1)
    counts = df["group"].value_counts().reindex(["A", "B", "C", "Out"], fill_value=0)
    keep = df[df["group"] != "Out"].sort_values("group", kind="stable")
    if a.out.endswith(".xlsx"):
        with pd.ExcelWriter(a.out, engine="openpyxl") as x:
            counts.rename_axis("group").reset_index(name="records").to_excel(x, sheet_name="Summary", index=False)
            keep.to_excel(x, sheet_name="Relevant", index=False)
            for ws in x.book:
                ws.freeze_panes = "A2"
                for col in ws.columns:
                    ws.column_dimensions[col[0].column_letter].width = min(50, max(len(str(c.value or "")) for c in col) + 2)
    else:
        keep.to_csv(a.out, index=False, encoding="utf-8-sig")
    print(counts.to_string())


if __name__ == "__main__":
    sys.exit(main())
