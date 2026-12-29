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


def scrape_exercise(slug):
    """Alínea b): standards, recordes e exercícios relacionados."""
    soup = consume(f"{slug}/lb")
    name = soup.find("h1").text.strip()
    name = name.split(" Standards")[0].replace(" Strength", "")

    male, female = [], []
    tables = soup.select("[id*='by-weight-and-age-panel-1'] table")
    if len(tables) >= 2:
        male = read_table(tables[0])
        female = read_table(tables[1])

    related = []
    for a in soup.find_all("a", href=True):
        match = re.search(r"/strength-standards/([a-z0-9-]+)(?:/lb|/kg)?$", a["href"])
        if match and match[1] not in (slug, "male", "female", *related) and "-vs-" not in match[1]:
            related.append(match[1])

    return {
        "slug": slug,
        "name": name,
        "standards_male": male,
        "standards_female": female,
        "records": {},  # TODO: extrair os recordes
        "related": related,
    }

def level(table, bodyweight, lift):
    """Nível atingido, na linha de peso corporal mais próxima."""
    if not table:
        return "sem dados"
    row = min(table, key=lambda r: abs(r["bodyweight_lb"] - bodyweight))
    reached = [n for n in LEVELS if lift >= row[n]]
    return reached[-1] if reached else "Abaixo de Beginner"
