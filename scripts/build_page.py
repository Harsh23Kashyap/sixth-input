"""Assemble the static document from owned styles, tools and saved evidence."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "website"
METHODS = {
    "original": "Five supplied inputs",
    "uniform": "Three uniform inputs",
    "boundary": "Literal / boundaries",
    "exhaustive": "Model-aware enumeration",
    "random": "Model-aware random",
    "cvc5": "cvc5 search",
}


def main():
    overview = json.loads((SITE / "data/overview.json").read_text())
    cases = json.loads((SITE / "data/cases.json").read_text())
    c = next(row for row in cases["cases"] if row["id"] == "abs--singleton")
    probe = c["methods"]["cvc5"]["extra"][0]
    assert probe["different"] and len(probe["args"]) == 1
    template = (SITE / "template.html").read_text()
    values = {
        "STYLES": (SITE / "styles.css").read_text(),
        "TOOLS": (SITE / "page-tools.html").read_text(),
        "HERO_INPUTS": "".join(
            f'<li class="hole"><i aria-hidden="true"></i><span>{row["args"][0]}</span></li>'
            for row in c["original"]
        ),
        "HERO_X": str(probe["args"][0]),
        "HERO_REF": str(probe["reference"][0]),
        "HERO_CAND": str(probe["candidate"][0]),
        "GAIN": f'{overview["primary"]["gain"]*100:.2f}',
        "LOW": f'{overview["primary"]["interval95"][0]*100:.2f}',
        "HIGH": f'{overview["primary"]["interval95"][1]*100:.2f}',
        "NATIVE_COUNT": f'{overview["execution"]["unique_native_invocations"]:,}',
        "PRIMARY_BARS": "".join(
            f'<li class="{"lead" if key=="cvc5" else ""}"><div class="bar-head"><span>{label}</span><strong>{overview["methods"][key]["stress_family_mean"]*100:.2f}%</strong></div><div class="bar-track" aria-hidden="true"><span style="width:{overview["methods"][key]["stress_family_mean"]*100:.8f}%"></span></div></li>'
            for key, label in METHODS.items()
        ),
        "POLICY_RADIOS": "".join(
            f'<label><input type="radio" id="policy-{key}" name="policy" value="{key}" {"checked" if key=="cvc5" else ""}><span>{label}</span></label>'
            for key, label in METHODS.items()
        ),
        "FAULT_BUTTONS": "".join(
            f'<button type="button" data-fault="{key}" aria-pressed="{"true" if key=="compile_error" else "false"}">{label}</button>'
            for key, label in [
                ("compile_error", "Parse error"),
                ("runtime_error", "Runtime error"),
                ("timeout", "Timeout"),
                ("success", "Positive CLI control"),
                ("valid", "Valid typed receipt"),
                ("stale_id", "Stale ID"),
                ("wrong_arguments", "Wrong arguments"),
                ("wrong_module", "Wrong module"),
                ("truncated", "Missing output"),
                ("wrong_type", "Wrong type"),
            ]
        ),
    }
    for key, value in values.items():
        template = template.replace("@@" + key + "@@", value)
    assert "@@" not in template
    (SITE / "index.html").write_text(template)
    print(f"Built document from actual saved values: {len(template.encode()):,} bytes.")


if __name__ == "__main__":
    main()
