from bs4 import BeautifulSoup
import requests
import re

slug = None
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

def consume(slug):
    url = f"https://strengthlevel.com/strength-standards/{slug}"
    response = requests.get(url, headers=HEADERS, timeout=20)
    response.raise_for_status()
    return response

# Pegar esses nomes, fazer slugs (re para fazer Bench Press para bench-press e assim em diante.
#   Adicionar o nome do equipamento do exercicio a cruzar com os dados que temos) (alinea A)
def exercises(response):
    counter = 1
    soup = BeautifulSoup(response.text, "lxml")
    names = soup.find_all("span", class_="title is-size-6 is-size-7-mobile mb-1")
    for n in names:
        exercise = n.text
        print(f"{counter}: {exercise}")
        counter += 1

def exercise_index():
    """ Faz scarping da página principal de strength standards e devolve  uma lista de dicionários.
    O slug é gerado através do nome"""
    response = requests.get("https://strengthlevel.com/strength-standards", headers = HEADERS, timeout = 20)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'lxml')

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

index = exercise_index()
print(len(index)) #suposto dar 64
print(index[0])
        
def standards(slug):
    result = {}
    std_male = []
    std_female = []
    classes = ["bodyweight_lb", "Beginner", "Novice", "Intermediate", "Advanced", "Elite"]
    ex = consume(f"{slug}/lb")
    soup = BeautifulSoup(ex.text, "lxml")

    result["slug"] = slug
    name = soup.find("h1").text
    result["name"] = re.sub(r"\s*(Strength\s+)?Standards.*$", "", name)

    tables = soup.select("[id*='by-weight-and-age-panel-1'] table")
    for table, target in zip(tables, [std_male, std_female]):
        for t in table.find_all("tr"):
            td = t.find_all("td")
            if not td:
                continue
            values = [int(std.text) for std in td]
            target.append(dict(zip(classes, values)))

    result["standards_male"] = std_male
    result["standards_female"] = std_female
    return result

print(standards("bench-press"))

# falta na minha parte related - lista de slugs de exercícios relacionados.

# Falta a alinea C