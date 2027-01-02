"""Extract bodyweight tables by population and measure from StrengthLevel HTML.

Prototype for English /lb pages. Unknown layouts raise an error for review.
Thresholds retain their original text and comparison operator.
"""

import re

LEVELS = ("Beginner", "Novice", "Intermediate", "Advanced", "Elite")
HEADINGS = ["h1", "h2", "h3", "h4", "h5", "h6"]


def parse_threshold(text, unit=None):
    """Preserve signs and bounds; reject unrecognised values."""
    raw = text.strip().replace("−", "-")
    match = re.fullmatch(
        r"\s*([<>]=?)?\s*([+-]?\d+(?:,\d{3})*(?:\.\d+)?)\s*(lb|kg|s|reps?)?\s*",
        raw, re.I,
    )
    if not match:
        raise ValueError(f"Unsupported value: {text!r}")
    operator, number, suffix = match.groups()
    if suffix:
        suffix = suffix.lower()
        if suffix in ("rep", "reps"):
            suffix = "repetitions"
        if suffix != unit:
            raise ValueError(f"Unexpected unit in {text!r}; expected {unit}")
    return {"value": float(number.replace(",", "")), "operator": operator or "=", "raw": text.strip()}


def table_population(table):
    """Use the nearest explicit population heading, never table position."""
    for heading in table.find_all_previous(HEADINGS):
        text = heading.get_text(" ", strip=True)
        match = re.match(r"^(Male|Female)\b.*\bStandards\b", text, re.I)
        if match:
            return match.group(1).lower()
    return None


def table_unit(table, page_heading):
    """Recognise the table's panel or an explicit preceding measure heading."""
    panel = ""
    for parent in table.parents:
        ident = parent.get("id", "") if getattr(parent, "name", None) else ""
        if ident.startswith("tabs-") and "-panel-" in ident:
            panel = ident.lower()
            break
    if "tabs-reps-by-weight-and-age-panel" in panel:
        return "repetitions"
    match = re.fullmatch(r"tabs-1rm-weight-(lb|kg)(?:-by-weight-and-age)?-panel-1", panel)
    if match:
        return match.group(1)
    if panel != "tabs-by-weight-and-age-panel-1":
        return None

    for heading in table.find_all_previous(HEADINGS):
        text = heading.get_text(" ", strip=True).lower()
        if re.match(r"^(male|female)\b.*\bstandards\b", text):
            break
        if text in ("time", "time by weight and age"):
            return "s"
        if text in ("reps", "reps by weight and age"):
            return "repetitions"
        if text in ("weight", "1rm weight", "1rm weight (lb)", "1rm weight (kg)"):
            unit = re.search(r"\((lb|kg)\)\s*$", text + "")
            if not unit:
                unit = re.search(r"\((lb|kg)\)\s*$", page_heading.lower())
            return unit.group(1) if unit else None
    return None


def extract_measurements(soup):
    """Return {unit: {male/female: rows}} for recognised bodyweight tables.

    Bodyweight is in pounds for the /lb pages this prototype targets.
    Fail on ambiguous or unsupported bodyweight tables rather than guessing.
    """
    heading = soup.find("h1")
    title = heading.get_text(" ", strip=True) if heading else ""
    if not re.search(r"\(lb\)\s*$", title, re.I):
        raise ValueError("Expected an English /lb page heading")
    result = {}
    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        if not rows:
            continue
        headers = rows[0].find_all(["th", "td"], recursive=False)
        if not headers or headers[0].get_text(" ", strip=True).lower() != "bw":
            continue
        unit = table_unit(table, title)
        population = table_population(table)
        if not unit or not population:
            raise ValueError("Unrecognised bodyweight table or population")
        group = result.setdefault(unit, {})
        if population in group:
            raise ValueError(f"Duplicate table for {unit}/{population}")
        parsed = []
        for row in rows[1:]:
            cells = row.find_all("td", recursive=False)
            if not cells:
                continue
            if len(cells) != 6:
                raise ValueError("Expected bodyweight and five levels")
            weight = parse_threshold(cells[0].get_text(" ", strip=True))
            if weight["operator"] != "=" or weight["value"] <= 0:
                raise ValueError("Invalid bodyweight")
            values = [parse_threshold(c.get_text(" ", strip=True), unit) for c in cells[1:]]
            parsed.append({"bodyweight_lb": weight["value"], **dict(zip(LEVELS, values))})
        if not parsed:
            raise ValueError("Empty bodyweight table")
        group[population] = parsed
    if not result:
        raise ValueError("No recognised bodyweight tables")
    return result


def nearest_row(rows, bodyweight_lb):
    if not rows or bodyweight_lb <= 0:
        return None
    return min(rows, key=lambda row: (abs(row["bodyweight_lb"] - bodyweight_lb), row["bodyweight_lb"]))


def threshold_reached(performance, threshold):
    """Return True, False or None when a bound cannot decide the comparison."""
    value, operator = threshold["value"], threshold["operator"]
    if operator == "=":
        return performance >= value
    if operator in ("<", "<="):
        return True if performance >= value else None
    if operator == ">":
        return False if performance <= value else None
    if operator == ">=":
        return False if performance < value else None
    raise ValueError(f"Unsupported operator: {operator}")


def measurement_level(rows, bodyweight_lb, performance):
    """Compare values in the same unit. Return None if no reliable level is known."""
    row = nearest_row(rows, bodyweight_lb)
    if row is None:
        return None
    uncertain = False
    for level in reversed(LEVELS):
        reached = threshold_reached(performance, row[level])
        if reached is None:
            uncertain = True
        elif reached:
            return None if uncertain else level
    return None if uncertain else "Below Beginner"


def legacy_rows(rows):
    """Only expose exact values to older numeric-only consumers."""
    if any(row[level]["operator"] != "=" for row in rows for level in LEVELS):
        return []
    return [{"bodyweight_lb": row["bodyweight_lb"], **{
        level: row[level]["value"] for level in LEVELS
    }} for row in rows]
