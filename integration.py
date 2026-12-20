import re
import unicodedata

### Uniformizar os nomes para comparação
def normalize_name(name):
    name = unicodedata.normalize("NFKD", name)
    name = name.encode("ascii", "ignore").decode("ascii")
    name = name.lower().strip()
    name = re.sub(r"[^a-z0-9]+", " ", name)

    return name.strip()

### Procurar uma correspondência única pelo nome e equipamento
def find_exercise(exercise, index):
    name = normalize_name(exercise["name"])
    equipment = exercise.get("equipment") or []

    if isinstance(equipment, str):
        equipment = [equipment]

    equipment = {
        normalize_name(item)
        for item in equipment
    }

    matches = []

    for item in index:
        if normalize_name(item["name"]) != name:
            continue

        item_equipment = normalize_name(item["equipment"])

        if equipment and item_equipment not in equipment:
            continue

        matches.append(item)

    if len(matches) == 1:
        return matches[0]

    return None

### Verificar se um exercício está coberto pelo nível de força
def check_coverage(exercise, index):
    result = exercise.copy()
    match = find_exercise(exercise, index)

    result["coverage"] = match is not None
    result["strengthlevel_slug"] = (
        match["slug"] if match else None
    )

    if match is None:
        print("No data")

    return result