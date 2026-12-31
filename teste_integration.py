from integration import check_coverage


index = [
    {
        "slug": "bench-press",
        "name": "Bench Press",
        "equipment": "Barbell"
    }
]

exercise_1 = {
    "id": 1,
    "name": "Bench Press",
    "category": "Chest",
    "muscles": ["Pectoralis major"],
    "equipment": ["Barbell"]
}

exercise_2 = {
    "id": 2,
    "name": "Unknown Exercise",
    "category": "Other",
    "muscles": [],
    "equipment": []
}

result_1 = check_coverage(exercise_1, index)
result_2 = check_coverage(exercise_2, index)

print(result_1)
print(result_2)

assert result_1["coverage"] is True
assert result_1["strengthlevel_slug"] == "bench-press"

assert result_2["coverage"] is False
assert result_2["strengthlevel_slug"] is None


from integration import enrich_exercise


def mock_standards(slug):
    return {
        "standards_male": [
            {
                "bodyweight_lb": 180,
                "Beginner": 90,
                "Novice": 135,
                "Intermediate": 180,
                "Advanced": 225,
                "Elite": 275
            }
        ],
        "standards_female": []
    }


cache = {}

result = enrich_exercise(
    exercise_1,
    index,
    cache,
    mock_standards
)

print(result)


from integration import get_strength_level

level = get_strength_level(
    result["standards_male"],
    bodyweight_lb=180,
    load_lb=150
)

print("Strength level:", level)

assert level == "Novice"

level = get_strength_level(
    result["standards_female"],
    bodyweight_lb=180,
    load_lb=150
)

assert level is None


calls = []


def mock_cached_standards(slug):
    calls.append(slug)
    return mock_standards(slug)


cache = {}

first_result = enrich_exercise(
    exercise_1, index, cache, mock_cached_standards
)

second_result = enrich_exercise(
    exercise_1, index, cache, mock_cached_standards
)

assert len(calls) == 1
assert first_result == second_result

print("Cache test passed")

from integration import get_strength_level


standards = result["standards_male"]

assert get_strength_level(standards, 180, 90) == "Beginner"
assert get_strength_level(standards, 180, 135) == "Novice"
assert get_strength_level(standards, 180, 180) == "Intermediate"
assert get_strength_level(standards, 180, 225) == "Advanced"
assert get_strength_level(standards, 180, 275) == "Elite"

assert get_strength_level(standards, 180, 50) == "Below Beginner"

print("Strength level tests passed")


from integration import get_target_load

target_load = get_target_load(
    result["standards_male"],
    bodyweight_lb=180,
    target_level="Advanced"
)

print("Target load:", target_load)

assert target_load == 225

assert get_target_load(
    result["standards_male"], 180, "Elite"
) == 275

assert get_target_load(
    result["standards_female"], 180, "Beginner"
) is None

print("Target load tests passed")

# Chest Press correspondence confirmed from the exercise description and image
chest_press_index = [
    {
        "slug": "chest-press",
        "name": "Chest Press",
        "equipment": "Machine"
    }
]

chest_press = {
    "name": "Chest Press",
    "equipment": []
}

result = check_coverage(chest_press, chest_press_index)

assert result["coverage"] is True
assert result["strengthlevel_slug"] == "chest-press"

print("Chest Press matching test passed")

incline_exercise = {
    "name": "Incline Bench Press - Dumbbell",
    "equipment": ["Dumbbell", "Incline bench"]
}

incline_index = [
    {
        "name": "Incline Dumbbell Bench Press",
        "slug": "incline-dumbbell-bench-press",
        "equipment": "Dumbbell"
    }
]

result = check_coverage(incline_exercise, incline_index)

assert result["coverage"] is True
assert result["strengthlevel_slug"] == "incline-dumbbell-bench-press"

print("Incline Dumbbell Bench Press test passed")


for name, slug in [
    ("Bench Press Narrow Grip", "close-grip-bench-press"),
    ("Decline Bench Press Barbell", "decline-bench-press"),
]:
    exercise = {
        "name": name,
        "equipment": ["Barbell", "Bench"]
    }

    test_index = [
        {
            "name": slug.replace("-", " "),
            "slug": slug,
            "equipment": "Barbell"
        }
    ]

    result = check_coverage(exercise, test_index)

    assert result["coverage"] is True
    assert result["strengthlevel_slug"] == slug

print("Additional matching tests passed")


butterfly = {
    "id": 135,
    "name": "Butterfly",
    "equipment": []
}

butterfly_index = [
    {
        "name": "Machine Chest Fly",
        "slug": "machine-chest-fly",
        "equipment": "Machine"
    }
]

result = check_coverage(butterfly, butterfly_index)

assert result["coverage"] is True
assert result["strengthlevel_slug"] == "machine-chest-fly"

print("Butterfly matching test passed")


# Test a verified alias with missing StrengthLevel equipment
exercise = {
    "name": "Decline Bench Press Dumbbell",
    "equipment": ["Bench", "Dumbbell"]
}

expanded_index = [
    {
        "name": "Decline Dumbbell Bench Press",
        "slug": "decline-dumbbell-bench-press",
        "equipment": None
    }
]

result = check_coverage(exercise, expanded_index)

assert result["coverage"] is True
assert result["strengthlevel_slug"] == "decline-dumbbell-bench-press"

print("Missing equipment test passed")

