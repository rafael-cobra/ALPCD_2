from bs4 import BeautifulSoup
import requests
import re
import time

HEADERS = {"User-Agent": "ALPCD-TP2/1.0 (trabalho academico, Universidade do Minho)"}
LEVELS = ["Beginner", "Novice", "Intermediate", "Advanced", "Elite"]

def slugify(name):
    """'Bench Press' -> 'bench-press'."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")

def consume(path=""):
    """Pede uma página do site e devolve o BeautifulSoup."""
    time.sleep(1)
    url = f"https://strengthlevel.com/strength-standards/{path}".rstrip("/")
    response = requests.get(url, headers=HEADERS, timeout=20)
    response.raise_for_status()
    return BeautifulSoup(response.text, "lxml")

def exercise_index():
    """ Faz scraping da página principal de strength standards e devolve  uma lista de dicionários.
    O slug é gerado através do nome"""
    soup = consume()

    result = []
    equipment = None
    for tag in soup.find_all(["h3", "li"]):
        if tag.name == "h3":
            equipment = tag.text.strip()
        elif equipment in ["Barbell", "Bodyweight", "Dumbbell", "Machine", "Cable"]:
            name = tag.text.strip()
            result.append({
                "slug": re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"),
                "name": name, 
                "equipment" : equipment,
            })
    return result

def all_exercises():
    """Descobre exercícios seguindo os links entre páginas."""
    known = {e["slug"]: e for e in exercise_index()}
    queue = list(known)

    # a lista cresce enquanto é percorrida
    for i, slug in enumerate(queue, start=1):
        print(f"{i}/{len(queue)} {slug}")
        try:
            soup = consume(slug)
        except requests.RequestException as error:
            print("  falhou:", error)
            continue

        if slug not in known:
            h1 = soup.find("h1").text.strip()
            name = h1.split(" Standards")[0].replace(" Strength", "")
            known[slug] = {"slug": slug, "name": name, "equipment": None}

        for a in soup.find_all("a", href=True):
            if "/strength-standards/" not in a["href"]:
                continue
            other = a["href"].split("/strength-standards/")[1]
            other = re.split(r"[?#]", other)[0].rstrip("/")
            # ignora "male/lb" e páginas de comparação "x-vs-y"
            if other and "/" not in other and "-vs-" not in other and other not in queue:
                queue.append(other)

    return list(known.values())


if __name__ == "__main__":
    exercises = all_exercises()
    print("Total:", len(exercises))

def read_table(table):
    """Converte as linhas de uma tabela em dicionários ('< 1' passa a 0)."""
    keys = ["bodyweight_lb"] + LEVELS
    rows = []
    for tr in table.find_all("tr"):
        cells = tr.find_all("td")
        if not cells:
            continue
        row = {}
        for key, cell in zip(keys, cells):
            text = cell.text.strip()
            if "<" in text:
                row[key] = 0.0
            else:
                row[key] = float(text.replace(",", ""))
        rows.append(row)
    return rows

def standards(slug):
    """Standards, records e exercícios relacionados de um exercício."""
    soup = consume(f"{slug}/lb")
    name = soup.find("h1").text.strip()
    name = name.split(" Standards")[0].replace(" Strength", "")

    male = []
    female = []
    tables = soup.select("[id*='by-weight-and-age-panel-1'] table")
    if len(tables) >= 2:
        male = read_table(tables[0])
        female = read_table(tables[1])

    related = []
    for a in soup.find_all("a", href=True):
        if "/strength-standards/" in a["href"]:
            other = a["href"].split("/strength-standards/")[1]
            # ignora links como "male/lb" e repetidos
            if other and "/" not in other and other != slug and other not in related:
                related.append(other)

    return {
        "slug": slug,
        "name": name,
        "standards_male": male,
        "standards_female": female,
        "records": {},  # não encontrei recordes na página
        "related": related,
    }


def level(table, bodyweight, lift):
    """Nível atingido, na linha de peso corporal mais próxima."""
    if not table:
        return "sem dados"
    row = min(table, key=lambda r: abs(r["bodyweight_lb"] - bodyweight))
    reached = [n for n in LEVELS if lift >= row[n]]
    return reached[-1] if reached else "Abaixo de Beginner"
