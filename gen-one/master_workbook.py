from collections import defaultdict
import json
import os
from pathlib import Path
import sys
import pandas as pd

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib

# Target directory: searches current script directory (Y:\WORKBOOK-POOL) and all subfolders
TARGET_DIR = Path(__file__).resolve().parent
WORKBOOK_PATH = TARGET_DIR / "theme_audit_master.xlsx"

print(f"Scanning for theme files in: {TARGET_DIR}")

tokens_rows = []
checks_rows = []
source_ramp_rows = []


def parse_tokens_json(file_path: Path):
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(f"Skipping JSON {file_path.name}: {e}")
        return

    theme_info = data.get("theme_identity", {})
    prefix = theme_info.get("prefix", "")
    slug = theme_info.get("slug", "")
    theme_id = (
        f"{prefix}-{slug}"
        if (prefix and slug)
        else file_path.name.replace("-tokens.json", "").replace(
            "-siyuan-tokens.json", ""
        )
    )
    target = data.get("target", "siyuan")

    tokens_dict = data.get("tokens", {})
    token_l_lookup = {}

    for token_name, item in tokens_dict.items():
        oklch = item.get("oklch", [None, None, None])
        l_val = oklch[0] if len(oklch) > 0 else None
        c_val = oklch[1] if len(oklch) > 1 else None
        h_val = oklch[2] if len(oklch) > 2 else None
        token_l_lookup[token_name] = l_val

        origin = item.get("origin", {})
        tokens_rows.append(
            {
                "Theme ID": theme_id,
                "Target": target,
                "File Format": "JSON",
                "Source File": file_path.name,
                "Token Name": token_name,
                "Hex": item.get("hex", ""),
                "L": round(l_val, 4) if l_val is not None else None,
                "C": round(c_val, 4) if c_val is not None else None,
                "H": round(h_val, 2) if h_val is not None else None,
                "Gamut Mapped": origin.get(
                    "gamut_mapped", item.get("gamut_mapped", False)
                ),
                "Derived": origin.get("derived", False),
                "Source Swatch": origin.get("source", ""),
                "Purpose": origin.get("purpose", ""),
            }
        )

    for check in data.get("checks", []):
        fg = check.get("foreground", "")
        bg = check.get("background", "")
        fg_l = token_l_lookup.get(fg)
        bg_l = token_l_lookup.get(bg)
        delta_l = (
            round(abs(fg_l - bg_l), 4)
            if (fg_l is not None and bg_l is not None)
            else None
        )

        checks_rows.append(
            {
                "Theme ID": theme_id,
                "Target": target,
                "Source File": file_path.name,
                "Foreground": fg,
                "Background": bg,
                "Selector": check.get("selector", "default"),
                "Delta L": delta_l,
                "Measured Ratio": round(check.get("ratio", 0.0), 2),
                "Required Ratio": check.get("required", 4.5),
                "Status": "PASS" if check.get("pass", False) else "FAIL",
            }
        )


def parse_palette_toml(file_path: Path):
    try:
        with open(file_path, "rb") as f:
            data = tomllib.load(f)
    except Exception as e:
        print(f"Skipping TOML {file_path.name}: {e}")
        return

    theme_block = data.get("theme", {})
    theme_id = theme_block.get(
        "name",
        file_path.name.replace("-palette.toml", "").replace(
            "-siyuan-palette.toml", ""
        ),
    )
    profile = data.get("transformation", {}).get("profile", "siyuan")

    palette_section = data.get("palette", {})
    token_l_lookup = {}

    for group_type in ["canonical", "derived"]:
        group = palette_section.get(group_type, {})
        for token_name, item in group.items():
            oklch = item.get("oklch", {})
            l_val = oklch.get("l")
            c_val = oklch.get("c")
            h_val = oklch.get("h")
            token_l_lookup[token_name] = l_val

            origin = item.get("origin", {})
            tokens_rows.append(
                {
                    "Theme ID": theme_id,
                    "Target": profile,
                    "File Format": "TOML",
                    "Source File": file_path.name,
                    "Token Name": token_name,
                    "Hex": item.get("hex", ""),
                    "L": round(l_val, 4) if l_val is not None else None,
                    "C": round(c_val, 4) if c_val is not None else None,
                    "H": round(h_val, 2) if h_val is not None else None,
                    "Gamut Mapped": origin.get("gamut_mapped", False),
                    "Derived": origin.get("derived", group_type == "derived"),
                    "Source Swatch": origin.get("source", ""),
                    "Purpose": origin.get("purpose", ""),
                }
            )

    source_canonical = data.get("source_palette", {}).get("canonical", {})
    for color_slot, color_item in source_canonical.items():
        oklch = color_item.get("oklch", [None, None, None])
        source_ramp_rows.append(
            {
                "Theme ID": theme_id,
                "Source File": file_path.name,
                "Slot": color_slot,
                "Hex": color_item.get("hex", ""),
                "L": round(oklch[0], 4) if len(oklch) > 0 and oklch[0] else None,
                "C": round(oklch[1], 4) if len(oklch) > 1 and oklch[1] else None,
                "H": round(oklch[2], 2) if len(oklch) > 2 and oklch[2] else None,
                "Weight": color_item.get("weight", 0.0),
            }
        )

    for check in data.get("validation", {}).get("checks", []):
        fg = check.get("foreground", "")
        bg = check.get("background", "")
        fg_l = token_l_lookup.get(fg)
        bg_l = token_l_lookup.get(bg)
        delta_l = (
            round(abs(fg_l - bg_l), 4)
            if (fg_l is not None and bg_l is not None)
            else None
        )

        checks_rows.append(
            {
                "Theme ID": theme_id,
                "Target": profile,
                "Source File": file_path.name,
                "Foreground": fg,
                "Background": bg,
                "Selector": check.get("selector", "default"),
                "Delta L": delta_l,
                "Measured Ratio": round(check.get("ratio", 0.0), 2),
                "Required Ratio": check.get("required", 4.5),
                "Status": "PASS" if check.get("pass", False) else "FAIL",
            }
        )


# Recursive crawl to find files in TARGET_DIR or any subfolders
json_files = [
    p for p in TARGET_DIR.rglob("*.json") if "token" in p.name.lower()
]
toml_files = [
    p
    for p in TARGET_DIR.rglob("*.toml")
    if ("palette" in p.name.lower() or "theme" in p.name.lower())
]

print(f"Found {len(json_files)} token JSONs and {len(toml_files)} palette TOMLs.")

for path in json_files:
    parse_tokens_json(path)
for path in toml_files:
    parse_palette_toml(path)

# Explicit columns guarantee 'Theme ID' exists even if 0 files were found
TOKEN_COLS = [
    "Theme ID",
    "Target",
    "File Format",
    "Source File",
    "Token Name",
    "Hex",
    "L",
    "C",
    "H",
    "Gamut Mapped",
    "Derived",
    "Source Swatch",
    "Purpose",
]
CHECK_COLS = [
    "Theme ID",
    "Target",
    "Source File",
    "Foreground",
    "Background",
    "Selector",
    "Delta L",
    "Measured Ratio",
    "Required Ratio",
    "Status",
]
SOURCE_COLS = [
    "Theme ID",
    "Source File",
    "Slot",
    "Hex",
    "L",
    "C",
    "H",
    "Weight",
]

tokens_df = (
    pd.DataFrame(tokens_rows)
    if tokens_rows
    else pd.DataFrame(columns=TOKEN_COLS)
)
checks_df = (
    pd.DataFrame(checks_rows)
    if checks_rows
    else pd.DataFrame(columns=CHECK_COLS)
)
source_df = (
    pd.DataFrame(source_ramp_rows)
    if source_ramp_rows
    else pd.DataFrame(columns=SOURCE_COLS)
)

# 1. Summary Metrics
summary_rows = []
if not tokens_df.empty:
    for theme_id, group in tokens_df.groupby("Theme ID"):
        total_tokens = len(group)
        gamut_mapped_count = int(group["Gamut Mapped"].sum())
        gamut_map_rate = (
            round((gamut_mapped_count / total_tokens * 100), 1)
            if total_tokens
            else 0.0
        )
        theme_checks = (
            checks_df[checks_df["Theme ID"] == theme_id]
            if not checks_df.empty
            else pd.DataFrame()
        )
        summary_rows.append(
            {
                "Theme ID": theme_id,
                "Total Tokens": total_tokens,
                "Unique Hex Count": group["Hex"].nunique(),
                "Gamut Mapped Tokens": gamut_mapped_count,
                "Gamut Map Rate (%)": gamut_map_rate,
                "Total Contrast Checks": len(theme_checks),
                "Failing Checks": (
                    int((theme_checks["Status"] == "FAIL").sum())
                    if not theme_checks.empty
                    else 0
                ),
                "Min Contrast Ratio": (
                    round(theme_checks["Measured Ratio"].min(), 2)
                    if not theme_checks.empty
                    else None
                ),
                "Razor-Thin Pairs (<=+0.20)": (
                    int(
                        (
                            theme_checks["Measured Ratio"]
                            <= theme_checks["Required Ratio"] + 0.20
                        ).sum()
                    )
                    if not theme_checks.empty
                    else 0
                ),
                "Risk Tier": (
                    "High"
                    if gamut_map_rate >= 25.0
                    else ("Medium" if gamut_map_rate >= 10.0 else "Low")
                ),
            }
        )

summary_cols = [
    "Theme ID",
    "Total Tokens",
    "Unique Hex Count",
    "Gamut Mapped Tokens",
    "Gamut Map Rate (%)",
    "Total Contrast Checks",
    "Failing Checks",
    "Min Contrast Ratio",
    "Razor-Thin Pairs (<=+0.20)",
    "Risk Tier",
]
summary_df = (
    pd.DataFrame(summary_rows).sort_values(
        by="Gamut Map Rate (%)", ascending=False
    )
    if summary_rows
    else pd.DataFrame(columns=summary_cols)
)

# 2. Gamut Audit
if not tokens_df.empty:
    gamut_audit_df = tokens_df[tokens_df["Gamut Mapped"] == True].copy()

    def assign_corridor(h):
        if pd.isna(h):
            return "Unknown"
        if 250 <= h <= 310:
            return "Violet/Blue (250-310°)"
        if 15 <= h <= 60:
            return "Warm Red/Orange (15-60°)"
        if 60 < h <= 120:
            return "Yellow/Amber (60-120°)"
        if 120 < h <= 200:
            return "Green/Teal (120-200°)"
        return "Cyan/Blue (200-250°)"

    gamut_audit_df["Corridor"] = gamut_audit_df["H"].apply(assign_corridor)
else:
    gamut_audit_df = pd.DataFrame(columns=TOKEN_COLS + ["Corridor"])

# 3. Collision Audit
collision_rows = []
if not tokens_df.empty:
    for (theme_id, source_file), t_group in tokens_df.groupby(
        ["Theme ID", "Source File"]
    ):
        hex_map = defaultdict(list)
        for _, row in t_group.iterrows():
            hex_map[str(row["Hex"]).upper()].append(row["Token Name"])

        for hex_val, token_list in hex_map.items():
            if len(token_list) > 1:
                has_error = any("error" in t for t in token_list)
                has_warning = any("warning" in t for t in token_list)
                has_primary = any("primary" in t for t in token_list)
                has_comment = any(
                    "comment" in t or "muted" in t for t in token_list
                )
                has_secondary = any("secondary" in t for t in token_list)

                collision_type = "Alias Cluster"
                if (has_error and has_comment) or (has_error and has_primary):
                    collision_type = "CRITICAL: Alert/Action Collision"
                elif (has_warning and has_secondary) or (
                    has_warning and has_primary
                ):
                    collision_type = "HIGH: Warning/Action Collision"

                collision_rows.append(
                    {
                        "Theme ID": theme_id,
                        "Source File": source_file,
                        "Hex": hex_val,
                        "Aliased Token Count": len(token_list),
                        "Collision Type": collision_type,
                        "Tokens Sharing Hex": ", ".join(token_list),
                    }
                )

collision_cols = [
    "Theme ID",
    "Source File",
    "Hex",
    "Aliased Token Count",
    "Collision Type",
    "Tokens Sharing Hex",
]
collision_df = (
    pd.DataFrame(collision_rows).sort_values(
        by=["Collision Type", "Aliased Token Count"], ascending=[True, False]
    )
    if collision_rows
    else pd.DataFrame(columns=collision_cols)
)

# 4. Rules Log
rules_log_df = pd.DataFrame(
    [
        {
            "Rule Code": "RULE-L-01",
            "Target Scope": "Semantic Text vs Surfaces",
            "Enforced Parameter": "ΔL ≥ 0.385 post-sRGB quantization",
            "Validation Mechanism": (
                "Checked against canvas (L≈0.18), panel (L≈0.23), and elevated"
                " (L≈0.28)"
            ),
            "Observed Impact": (
                "Eliminates contrast failures; keeps tightest pairs above"
                " 4.50:1."
            ),
            "Status": "ACTIVE",
        },
        {
            "Rule Code": "RULE-C-02",
            "Target Scope": "Hover States at High Lightness",
            "Enforced Parameter": (
                "Chroma attenuation factor = 0.70 when L_hover > 0.85"
            ),
            "Validation Mechanism": (
                "Multiplies target chroma by 0.70 before clipping or gamut"
                " projection"
            ),
            "Observed Impact": (
                "Prevents blowout spikes on success_hover and primary_hover."
            ),
            "Status": "ACTIVE",
        },
        {
            "Rule Code": "RULE-H-03",
            "Target Scope": "Violet/Magenta Gamut Corridor",
            "Enforced Parameter": (
                "Max Chroma C ≤ 0.165 for H ∈ [270°, 310°] at L > 0.60"
            ),
            "Validation Mechanism": (
                "Derivation budget clamp prior to hex serialization"
            ),
            "Observed Impact": (
                "Mitigates high gamut mapping rates (dnf-FSharp 32.3%, dnf-PHP"
                " 30.6%)."
            ),
            "Status": "PROPOSED / TUNING",
        },
        {
            "Rule Code": "RULE-SEM-04",
            "Target Scope": "Syntax / State Aliasing",
            "Enforced Parameter": (
                "Disallow identical hex mapping across Alert (error/warning)"
                " and Neutral (comment/muted)"
            ),
            "Validation Mechanism": (
                "Automated collision scan across declared theme tokens"
            ),
            "Observed Impact": (
                "Flags collisions like apt-Racket (error == comment == primary)"
                " for distinct visual styling."
            ),
            "Status": "ACTIVE AUDIT",
        },
    ]
)

with pd.ExcelWriter(WORKBOOK_PATH, engine="openpyxl") as writer:
    summary_df.to_excel(writer, sheet_name="Summary_Metrics", index=False)
    gamut_audit_df.to_excel(writer, sheet_name="Gamut_Audit", index=False)
    collision_df.to_excel(writer, sheet_name="Collision_Audit", index=False)
    rules_log_df.to_excel(writer, sheet_name="Tuning_Rules_Log", index=False)
    tokens_df.to_excel(writer, sheet_name="Tokens_Manifest", index=False)
    checks_df.to_excel(writer, sheet_name="Contrast_Checks", index=False)
    source_df.to_excel(writer, sheet_name="Source_Canonical_32", index=False)

print(
    f"\nDone! Processed {len(tokens_rows)} tokens, {len(checks_rows)} contrast"
    f" checks into '{WORKBOOK_PATH.name}'."
)