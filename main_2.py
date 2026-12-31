from bs4 import BeautifulSoup
import requests
import re
import time

BASE = "https://strengthlevel.com/strength-standards"
HEADERS = {"User-Agent": "ALPCD-TP2/1.0 (trabalho academico, Universidade do Minho)"}
LEVELS = ["Beginner", "Novice", "Intermediate", "Advanced", "Elite"]
EQUIPMENT = ["Barbell", "Bodyweight", "Dumbbell", "Machine", "Cable"]

def slugify(name):
    """'Bench Press' -> 'bench-press'."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")

def consume(path=""):
    """Pede uma página do site e devolve o BeautifulSoup."""
    time.sleep(1)
    url = f"{BASE}/{path}".rstrip("/")
    response = requests.get(url, headers=HEADERS, timeout=20)
    response.raise_for_status()
    return BeautifulSoup(response.text, "lxml")

def exercise_index():
    """Alínea a): exercícios da lista agrupada por equipamento."""
    result = []
    equipment = None
    for tag in consume().find_all(["h3", "li"]):
        if tag.name == "h3":
            equipment = tag.text.strip()
        elif equipment in EQUIPMENT:
            name = tag.text.strip()
            result.append({"slug": slugify(name), "name": name, "equipment": equipment})
    return result

def full_index(index, path="standards.html"):
    """Todos os exercícios, lidos da página guardada a partir do browser."""
    with open(path, encoding="utf-8") as f:
        html = f.read()
    slugs = set(re.findall(r'/strength-standards/([a-z0-9-]+)"', html)) - {"male", "female"}

    known = {e["slug"]: e for e in index}
    for slug in sorted(slugs):
        if slug not in known:
            # nome aproximado, obtido a partir do slug
            name = slug.replace("-", " ").title()
            known[slug] = {"slug": slug, "name": name, "equipment": None}
    return list(known.values())


def parse_value(text):
    """'1,234' -> 1234.0, '7 s' -> 7.0, '1 min 30 s' -> 90.0, '< 1' -> 0.0."""
    if "<" in text:
        return 0.0
    parts = re.findall(r"(\d+(?:\.\d+)?)\s*(min|m|s)?", text.replace(",", ""))
    if not parts:
        raise ValueError(f"valor inesperado: {text!r}")
    return sum(float(n) * (60 if unit in ("min", "m") else 1) for n, unit in parts)


def read_table(table):
    """Converte as linhas de uma tabela em dicionários."""
    keys = ["bodyweight_lb"] + LEVELS
    rows = []
    for tr in table.find_all("tr"):
        cells = tr.find_all("td")
        if cells:
            rows.append({key: parse_value(cell.text.strip())
                         for key, cell in zip(keys, cells)})
    return rows

# Lista manual: exercícios do mesmo grupo (músculo/movimento) são relacionados
RELATED_GROUPS = {
    "chest_press": "bench-press incline-bench-press decline-bench-press smith-machine-bench-press chest-press dumbbell-bench-press incline-dumbbell-bench-press decline-dumbbell-bench-press paused-bench-press spoto-press bench-pin-press floor-press dumbbell-floor-press wide-grip-bench-press reverse-grip-bench-press",
    "chest_fly": "dumbbell-fly incline-dumbbell-fly decline-dumbbell-fly machine-chest-fly cable-fly dumbbell-pullover barbell-pullover bent-arm-barbell-pullover",
    "push_up_dip": "push-ups one-arm-push-ups diamond-push-ups archer-push-ups close-grip-push-up decline-push-up incline-push-up pike-push-up handstand-push-ups dips ring-dips bench-dips seated-dip-machine",
    "shoulder_press": "shoulder-press military-press seated-shoulder-press dumbbell-shoulder-press seated-dumbbell-shoulder-press machine-shoulder-press arnold-press behind-the-neck-press push-press dumbbell-push-press push-jerk split-jerk log-press viking-press landmine-press one-arm-landmine-press z-press dumbbell-z-press shoulder-pin-press",
    "shoulder_raise": "dumbbell-lateral-raise cable-lateral-raise machine-lateral-raise dumbbell-front-raise barbell-front-raise dumbbell-incline-y-raise upright-row dumbbell-upright-row cable-upright-row",
    "rear_delt_rotator": "face-pull dumbbell-face-pull dumbbell-reverse-fly machine-reverse-fly cable-reverse-fly cable-external-rotation dumbbell-external-rotation",
    "row": "bent-over-row dumbbell-row bent-over-dumbbell-row chest-supported-dumbbell-row t-bar-row pendlay-row yates-row meadows-row seated-cable-row one-arm-seated-cable-row machine-row bench-pull dumbbell-bench-pull inverted-row renegade-row",
    "vertical_pull": "pull-ups chin-ups neutral-grip-pull-ups one-arm-pull-ups clap-pull-up muscle-ups ring-muscle-ups lat-pulldown close-grip-lat-pulldown reverse-grip-lat-pulldown one-arm-lat-pulldown one-arm-pulldown straight-arm-pulldown",
    "shrug": "barbell-shrug dumbbell-shrug cable-shrug machine-shrug smith-machine-shrug hex-bar-shrug behind-the-back-barbell-shrug barbell-power-shrug",
    "biceps": "barbell-curl ez-bar-curl preacher-curl dumbbell-curl seated-dumbbell-curl hammer-curl incline-dumbbell-curl incline-hammer-curl dumbbell-concentration-curl one-arm-dumbbell-preacher-curl spider-curl strict-curl cheat-curl zottman-curl cable-bicep-curl one-arm-cable-bicep-curl cable-hammer-curl overhead-cable-curl incline-cable-curl lying-cable-curl machine-bicep-curl",
    "triceps": "lying-tricep-extension lying-dumbbell-tricep-extension tricep-extension dumbbell-tricep-extension seated-dumbbell-tricep-extension cable-overhead-tricep-extension machine-tricep-extension tricep-pushdown tricep-rope-pushdown reverse-grip-tricep-pushdown dumbbell-tricep-kickback jm-press tate-press close-grip-bench-press close-grip-incline-bench-press close-grip-dumbbell-bench-press",
    "forearm_neck": "wrist-curl dumbbell-wrist-curl reverse-wrist-curl dumbbell-reverse-wrist-curl reverse-barbell-curl dumbbell-reverse-curl neck-curl neck-extension farmers-walk",
    "squat": "squat front-squat box-squat pause-squat pin-squat half-squat safety-bar-squat smith-machine-squat belt-squat hack-squat barbell-hack-squat goblet-squat dumbbell-squat dumbbell-front-squat bodyweight-squat sumo-squat jefferson-squat zercher-squat overhead-squat landmine-squat sissy-squat",
    "single_leg": "lunge barbell-lunge dumbbell-lunge walking-lunge reverse-lunge barbell-reverse-lunge side-lunge split-squat dumbbell-split-squat bulgarian-split-squat dumbbell-bulgarian-split-squat single-leg-squat pistol-squat",
    "leg_machines": "sled-leg-press horizontal-leg-press vertical-leg-press single-leg-press leg-extension cable-leg-extension",
    "deadlift": "deadlift sumo-deadlift hex-bar-deadlift romanian-deadlift dumbbell-romanian-deadlift dumbbell-deadlift stiff-leg-deadlift deficit-deadlift pause-deadlift rack-pull snatch-deadlift behind-the-back-deadlift jefferson-deadlift zercher-deadlift single-leg-deadlift single-leg-dumbbell-deadlift single-leg-romanian-deadlift good-morning back-extension machine-back-extension reverse-hyperextension",
    "hamstrings": "seated-leg-curl lying-leg-curl standing-leg-curl nordic-hamstring-curl glute-ham-raise",
    "glutes_hips": "hip-thrust barbell-glute-bridge glute-bridge glute-kickback cable-kickback cable-pull-through hip-abduction hip-adduction hip-extension floor-hip-abduction floor-hip-extension side-leg-raise",
    "calves": "machine-calf-raise barbell-calf-raise dumbbell-calf-raise bodyweight-calf-raise seated-calf-raise single-leg-seated-calf-raise donkey-calf-raise sled-press-calf-raise dumbbell-walking-calf-raise",
    "olympic": "clean clean-and-jerk clean-and-press dumbbell-clean-and-press power-clean hang-clean hang-power-clean dumbbell-hang-clean clean-pull clean-high-pull dumbbell-high-pull snatch power-snatch hang-snatch muscle-snatch dumbbell-snatch snatch-pull thruster dumbbell-thruster wall-ball",
    "abs": "crunches sit-ups decline-crunch decline-sit-up bicycle-crunch reverse-crunches cable-crunch standing-cable-crunch high-pulley-crunch machine-seated-crunch side-crunch ab-wheel-rollout hanging-knee-raise hanging-leg-raise lying-leg-raise toes-to-bar flutter-kicks scissor-kicks plank side-plank russian-twist cable-woodchopper dumbbell-side-bend roman-chair-side-bend superman",
    "conditioning": "burpees jumping-jack mountain-climbers squat-jump squat-thrust",
}

def related_exercises(slug):
    """Slugs dos outros exercícios do mesmo grupo."""
    for group in RELATED_GROUPS.values():
        slugs = group.split()
        if slug in slugs:
            return [s for s in slugs if s != slug]
    return []

# Identificar a medida na página do exercício
def detect_measurement(soup):
    text = soup.get_text(" ", strip=True).lower()

    if "compare your rep count by bodyweight" in text:
        return "repetitions"

    if "compare your one-rep max lift by bodyweight" in text:
        heading = soup.find("h1")

        if heading:
            title = heading.get_text(" ", strip=True).lower()

            if "(lb)" in title:
                return "lb"

            if "(kg)" in title:
                return "kg"

    return None

def scrape_exercise(slug):
    """Extract each available measure and population from the exercise page."""
    from measurement_tables import extract_measurements, legacy_rows

    soup = consume(f"{slug}/lb")
    heading = soup.find("h1")
    name = heading.get_text(" ", strip=True) if heading else slug
    name = name.split(" Standards")[0].replace(" Strength", "")
    error = None
    try:
        measurements = extract_measurements(soup)
    except ValueError as exc:
        measurements = {}
        error = str(exc)
    single_unit = next(iter(measurements)) if len(measurements) == 1 else None
    single = measurements.get(single_unit, {})
    text = soup.get_text(" ", strip=True).lower()
    return {
        "slug": slug,
        "name": name,
        "measurements": measurements,
        "measurement_error": error,
        "measurement_unit": single_unit,
        "allows_assistance": "if the standard is negative, you have assistance weight" in text,
        "standards_male": legacy_rows(single.get("male", [])),
        "standards_female": legacy_rows(single.get("female", [])),
        "records": {},  # Record extraction remains to be clarified.
        "related": related_exercises(slug),
    }


def level(table, bodyweight, lift):
    """Nível atingido, na linha de peso corporal mais próxima."""
    if not table:
        return "sem dados"
    row = min(table, key=lambda r: abs(r["bodyweight_lb"] - bodyweight))
    reached = [n for n in LEVELS if lift >= row[n]]
    return reached[-1] if reached else "Abaixo de Beginner"
