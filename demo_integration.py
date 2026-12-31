import main
from measurement_tables import measurement_level
from main_2 import exercise_index, full_index, scrape_exercise
from integration import (
    enrich_exercise,
    get_strength_level,
    get_target_load
)


def main_demo():

    # Criação de treino personalizado para o grupo "Chest" com 5 exercícios
    workout = main.personal_workout(["Chest"], "any", 10)

    '''Descobrir todos os exercícios disponíveis para além da página principal
     de StrengthLevel e criar um índice para referência'''
    index = full_index(exercise_index())

    # Criação de cache para armazenar padrões de nível de força já obtidos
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
                scrape_exercise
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

            if result["coverage"] and result.get("measurements"):
                measures = result["measurements"]
                if len(measures) != 1:
                    print("Choose a measurement:", ", ".join(measures))
                    continue
                unit = next(iter(measures))
                rows = measures[unit].get("male", [])
                values = {"lb": load_lb, "repetitions": 12, "s": 60}
                if unit not in values:
                    print("Unsupported measurement")
                    continue
                level = measurement_level(rows, bodyweight_lb, values[unit])
                print(f"Measurement: {unit}; strength level: {level or 'Indeterminate'}")
                continue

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