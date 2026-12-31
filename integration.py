import re
import unicodedata
from unittest import result

EXERCISE_ALIASES = {
    "bench press narrow grip": (
        "close grip bench press", "barbell"
    ),
    "decline bench press barbell": (
        "decline bench press", "barbell"
    ),
}

### Uniformizar os nomes para comparação
def normalize_name(name):
    name = unicodedata.normalize("NFKD", name)
    name = name.encode("ascii", "ignore").decode("ascii")
    name = name.lower().strip()
    name = re.sub(r"[^a-z0-9]+", " ", name)

    return name.strip()

### Normalizar diferenças comuns de ortografia e ordem das palavras
def name_signature(name):
    name = normalize_name(name)

    replacements = {
        "benchpress": "bench press",
        "dumbbells": "dumbbell",
        "barbells": "barbell",
        "pullovers": "pullover",
    }

    tokens = []

    for word in name.split():
        tokens.extend(replacements.get(word, word).split())

    return tuple(sorted(tokens))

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

    # Verificação especial para o exercício "butterfly" com ID 135 e sem equipamento na WGER
    if (
        exercise.get("id") == 135
        and name == "butterfly"
        and not equipment
    ):
        name = "machine chest fly"
        equipment = {"machine"}

    # Corrigir nomes de exercícios específicos para correspondência
    if name in EXERCISE_ALIASES:
        canonical_name, required_equipment = EXERCISE_ALIASES[name]

        if required_equipment not in equipment:
            return None

        name = canonical_name

    matches = []

    for item in index:
        if normalize_name(item["name"]) != name:
            continue

        item_equipment = item.get("equipment")

        if item_equipment:
            if equipment and normalize_name(item_equipment) not in equipment:
                continue

        elif (
            normalize_name(exercise["name"]) not in EXERCISE_ALIASES
            and not (name == "burpees" and item.get("slug") == "burpees")
        ):
            continue

        matches.append(item)

        if len(matches) == 1:
            return matches[0]

    if len(matches) > 1:
        return None

    signature = name_signature(name)
    candidates = []

    for item in index:
        if name_signature(item["name"]) != signature:
            continue

        item_equipment = item.get("equipment")

        if item_equipment:
            required = {normalize_name(item_equipment)}
        else:
            required = set(
                signature
            ) & {"dumbbell", "barbell", "cable", "machine"}

        if not required or not equipment:
            continue

        if not required.issubset(equipment):
            continue

        candidates.append(item)

    if len(candidates) == 1:
        return candidates[0]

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

### Adicionar padrões de nível de força a um exercício
def enrich_exercise(exercise, index, standards_cache, standards_func):
    
    result = check_coverage(exercise, index)

    result["standards_male"] = []
    result["standards_female"] = []
    result["related"] = []
    result["related_source"] = None
    result["measurement_unit"] = None
    result["measurements"] = {}
    result["measurement_error"] = None
    result["allows_assistance"] = False

    if not result["coverage"]:
        return result

    slug = result["strengthlevel_slug"]

    if slug not in standards_cache:
        standards_cache[slug] = standards_func(slug)

    data = standards_cache[slug]
    result["measurement_unit"] = data.get("measurement_unit")
    result["measurements"] = data.get("measurements") or {}
    result["measurement_error"] = data.get("measurement_error")
    result["allows_assistance"] = data.get("allows_assistance", False)

    result["standards_male"] = data["standards_male"]
    result["standards_female"] = data["standards_female"]

    result["related"] = data.get("related") or []

    if result["related"]:
        result["related_source"] = "manual_group"

    return result

### Determinar o nível do atleta com base no peso corporal e na carga levantada   
def get_strength_level(standards, bodyweight_lb, load_lb):
    
    if not standards:
        print("No data")
        return None

    closest_row = min(
        standards,
        key=lambda row: abs(row["bodyweight_lb"] - bodyweight_lb)
    )

    levels = ["Elite", "Advanced", "Intermediate", "Novice", "Beginner"]

    for level in levels:
        if load_lb >= closest_row[level]:
            return level

    return "Below Beginner"


### Plus - Função para obter a carga de referência para um nível de força selecionado
def get_target_load(standards, bodyweight_lb, target_level):

    levels = ["Beginner", "Novice", "Intermediate", "Advanced", "Elite"]

    if target_level not in levels:
        raise ValueError("Invalid strength level")

    if not standards:
        print("No data")
        return None

    closest_row = min(
        standards,
        key=lambda row: abs(row["bodyweight_lb"] - bodyweight_lb)
    )

    return closest_row.get(target_level)

