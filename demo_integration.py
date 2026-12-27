import main
from main_2 import exercise_index, standards
from integration import (
    enrich_exercise,
    get_strength_level,
    get_target_load
)


def main_demo():

    # Criação de treino personalizado para o grupo "Chest" com 5 exercícios
    workout = main.personal_workout(["Chest"], "any", 10)

    # Obter o índice de exercícios
    index = exercise_index()

    # Adicionar um exercício verificado que está a faltar no índice 
    if not any(
        item["slug"] == "decline-dumbbell-bench-press"
        for item in index
    ):
        index.append({
            "name": "Decline Dumbbell Bench Press",
            "slug": "decline-dumbbell-bench-press",
            "equipment": "Dumbbell"
        })

    found = any(
        item["slug"] == "decline-dumbbell-bench-press"
        for item in index
    )

    print("Found in index:", found)

    print("\nBurpees and Bear exercises in StrengthLevel index:")


    for item in index:
        if "burpee" in item["slug"] or "bear" in item["slug"]:
            print(item["name"], "|", item["equipment"], "|", item["slug"])

    for item in index:
        if item["slug"] == "decline-dumbbell-bench-press":
            print("Found in index:", item)

    # Criação de cache para armazenar os padrões de força e evitar redundância
    cache = {}

    # Definir peso corporal e carga levantada para avaliação do nível de força  
    bodyweight_lb = 180
    load_lb = 100

    # Inicializar contadores para exercícios testados e cobertos    
    total = 0
    covered = 0

    for group, exercises in workout.items():

        print(f"\nGroup: {group}")

        for exercise in exercises:

            result = enrich_exercise(
                exercise,
                index,
                cache,
                standards
            )

            if result["name"] == "Chest Press":
                print("Description:", result.get("description") or "No data")
                print("Equipment:", result.get("equipment") or "No data")

            if result["name"] == "Bear Walk 2":
                print("Description:", result.get("description") or "No data")
                print("Equipment:", result.get("equipment") or "No data")


            # Contar o número total de exercícios testados e cobertos
            total += 1

            if result["coverage"]:
                covered += 1

            print(f"\nExercise: {result['name']}")
            print(f"Coverage: {result['coverage']}")
            print(f"Equipment: {result['equipment']}")
            print(f"StrengthLevel slug: {result['strengthlevel_slug']}")

            if result["name"] == "Benchpress Dumbbells":
                print("Description:", result.get("description", "No data"))

            if result["coverage"]:

                standards_male = result["standards_male"]

                if not standards_male:
                    print("No data")
                    continue

                # Selecionar a linha mais próxima com base no peso corporal
                closest_row = min(
                    standards_male,
                    key=lambda row: abs(
                        row["bodyweight_lb"] - bodyweight_lb
                    )
                )

                print("Selected standards:", closest_row)

                # Calcular o nível de força com base no peso corporal e na carga levantada
                level = get_strength_level(
                    standards_male,
                    bodyweight_lb,
                    load_lb
                )

                print(f"Strength level: {level}")

                # Calcular a carga de referência para o nível "Advanced"
                target_load = get_target_load(
                    standards_male,
                    bodyweight_lb,
                    "Advanced"
                )

                if target_load is not None:
                    print(
                        "Advanced reference load:",
                        target_load,
                        "lb"
                    )

    # Exibir estatísticas de cobertura de exercícios
    print(f"\nExercises tested: {total}")
    print(f"Exercises covered: {covered}")

    if total:
        print(f"Coverage rate: {covered / total:.1%}")


if __name__ == "__main__":
    main_demo()