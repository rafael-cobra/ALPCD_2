from unittest import result
from typing import Optional
from measurement_tables import measurement_level, nearest_row

import typer
import json
import main
import main_2 as tp2
from main_2 import exercise_index, full_index, scrape_exercise
from integration import enrich_exercise

app = typer.Typer(no_args_is_help=True)

def show(data):
    print(json.dumps(data, ensure_ascii=False, indent=2))

@app.command()
def search(term: str, n: int = typer.Argument(..., min=1)):
    """Pesquisa exercícios por músculo ou categoria e limita os resultados."""
    show(main.search_exercises(term, n))

@app.command()
def top(n: int = typer.Argument(..., min=1)):
    """Lista os N exercícios mais recentes."""
    show(main.list_last_n(n))

@app.command("type")
def type_(exercise_id: int):
    """Mostra o tipo de esforço de um exercício pelo seu ID."""
    result = main.extract_type_id(exercise_id)
    if result is None:
        typer.echo(f"Exercise {exercise_id} not found", err=True)
        raise typer.Exit(1)
    print(result)

@app.command()
def info(exercise_id: int):
    """Mostra os detalhes de um exercício."""
    result = main.exercise_info(exercise_id)
    if result is None:
        typer.echo(f"Exercise {exercise_id} not found", err=True)
        raise typer.Exit(1)
    show(result)

@app.command()
def equipment(category: str):
    """Conta menções a equipamento nas descrições de uma categoria."""
    show(main.count_equipment(category))

@app.command()
def workout(
    muscles: str,
    effort: str,
    n: int = typer.Argument(..., min=1),
    csv: str = None,
    equipment: str = None,
):
    """Cria um plano de treino, opcionalmente filtrado por equipamento."""
    if effort not in ("compound", "isolated", "any"):
        raise typer.BadParameter("effort must be compound, isolated or any")

    plan = main.personal_workout(
        muscles.split(","),
        effort,
        n,
        equipment=equipment,
    )

    if not csv:
        show(plan)
        return

    try:
        count = main.export_csv(plan, csv)
    except OSError as error:
        typer.echo(f"Could not write {csv}: {error}", err=True)
        raise typer.Exit(1)

    print(f"File exported: {csv} ({count} records)")

@app.command()
def routines(exercise_id: int):
    """Lista rotinas públicas modelo que incluem o exercício indicado."""
    result = main.routines_for_exercise(exercise_id)
    if not result:
        typer.echo(f"No routines use exercise {exercise_id}", err=True)
        raise typer.Exit(1)
    show(result)

@app.command()
def routine(routine_id: int):
    """Mostra uma rotina e os exercícios de cada dia."""
    result = main.get_routine(routine_id)
    if result is None:
        typer.echo(f"Routine {routine_id} not found", err=True)
        raise typer.Exit(1)
    show(result)

@app.command()
def available():
    """Lista categorias, músculos, equipamentos e tipos disponíveis."""
    show(main.available())


@app.command("strength-workout")
def strength_workout(
    muscles: str,
    n: int = typer.Argument(..., min=1),
    bodyweight_lb: float = typer.Argument(..., min=1),
    load_lb: float = typer.Argument(...),
    reps: Optional[int] = typer.Option(None, "--reps", min=0),
    seconds: Optional[float] = typer.Option(None, "--seconds", min=0),
    measurement: Optional[str] = typer.Option(None, "--measurement", help="Choose a unit for exercises with multiple measures."),
    population: str = typer.Option("male", "--population", help="male or female"),
):
    """Create a workout enriched with StrengthLevel data."""

    if population not in ("male", "female"):
        raise typer.BadParameter("population must be male or female")
    if measurement is not None and measurement not in ("lb", "repetitions", "s"):
        raise typer.BadParameter("measurement must be lb, repetitions or s")

    workout = main.personal_workout(
        muscles.split(","),
        "any",
        n
    )

    index = full_index(exercise_index())
    cache = {}

    total = 0
    covered = 0

    for group, exercises in workout.items():
        print(f"\nGroup: {group}")

        for exercise in exercises:
            total += 1

            result = enrich_exercise(
                exercise,
                index,
                cache,
                scrape_exercise
            )

            print(f"\nExercise: {result['name']}")
            print(f"Coverage: {result['coverage']}")

            if not result["coverage"]:
                print("No data")
                continue

            covered += 1

            related = result.get("related", [])

            if related:
                print("Related exercises (manual group):")

                for slug in related:
                    print(f"  - {slug}")

            measurements = result.get("measurements", {})
            if not measurements:
                print("Measurement data unavailable:", result.get("measurement_error") or "Unknown layout")
                continue

            if measurement is not None:
                unit = measurement
                if unit not in measurements:
                    print(f"Measurement {unit} unavailable; available: {', '.join(measurements)}")
                    continue
            elif len(measurements) == 1:
                unit = next(iter(measurements))
            else:
                print(f"Choose --measurement from: {', '.join(measurements)}")
                continue

            print(f"Measurement: {unit}")
            rows = measurements[unit].get(population, [])
            if not rows:
                print("No data for selected population")
                continue

            if unit == "lb":
                if load_lb < 0 and not result.get("allows_assistance"):
                    print("Negative load is not supported for this exercise")
                    continue
                performance = load_lb
            elif unit == "repetitions":
                if reps is None:
                    print("Repetitions required. Use --reps.")
                    continue
                performance = reps
            elif unit == "s":
                if seconds is None:
                    print("Duration required. Use --seconds.")
                    continue
                performance = seconds
            else:
                print("Unsupported measurement")
                continue

            level = measurement_level(rows, bodyweight_lb, performance)
            print(f"StrengthLevel slug: {result['strengthlevel_slug']}")
            print(f"Strength level: {level or 'Indeterminate'}")
            row = nearest_row(rows, bodyweight_lb)
            if row:
                print(f"Advanced reference: {row['Advanced']['raw']} ({unit})")

    print(f"\nExercises tested: {total}")
    print(f"Exercises covered: {covered}")

    if total:
        print(f"Coverage rate: {covered / total:.1%}")

@app.command()
def index():
    """TP2 a): lista os exercícios do índice do strengthlevel."""
    show(tp2.exercise_index())

@app.command()
def scrape(slug: str):
    """TP2 b): standards de um exercício, ex.: scrape bench-press."""
    try:
        show(tp2.scrape_exercise(slug))
    except tp2.requests.RequestException as error:
        typer.echo(f"Could not scrape {slug}: {error}", err=True)
        raise typer.Exit(1)


if __name__ == "__main__":
    app()