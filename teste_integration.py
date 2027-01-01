from integration import check_coverage, find_exercise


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

def test_related_exercises():
    exercise = {
        "id": 1,
        "name": "Bench Press",
        "equipment": ["Barbell"]
    }

    index = [{
        "name": "Bench Press",
        "slug": "bench-press",
        "equipment": "Barbell"
    }]

    def mock_related_data(slug):
        return {
            "standards_male": [],
            "standards_female": [],
            "related": ["incline-bench-press"],
        }

    result = enrich_exercise(
        exercise,
        index,
        {},
        mock_related_data
    )

    assert result["related"] == ["incline-bench-press"]
    assert result["related_source"] == "manual_group"

    print("Related exercises test passed")

test_related_exercises()

def test_burpees_matching():
    exercise = {
        "id": 10,
        "name": "Burpees",
        "equipment": []
    }

    index = [{
        "name": "Burpees",
        "slug": "burpees",
        "equipment": None
    }]

    def mock_burpees(slug):
        return {
            "measurement_unit": "repetitions",
            "standards_male": [],
            "standards_female": []
        }

    result = enrich_exercise(
        exercise, index, {}, mock_burpees
    )

    assert result["coverage"] is True
    assert result["strengthlevel_slug"] == "burpees"
    assert result["measurement_unit"] == "repetitions"

    print("Burpees matching test passed")


test_burpees_matching()


def test_global_name_matching():
    exercise = {
        "name": "Bench Press Dumbbells",
        "equipment": ["Dumbbell", "Bench"]
    }

    index = [{
        "name": "Dumbbell Bench Press",
        "slug": "dumbbell-bench-press",
        "equipment": "Dumbbell"
    }]

    match = find_exercise(exercise, index)

    assert match is not None
    assert match["slug"] == "dumbbell-bench-press"

    incline_exercise = {
        "name": "Incline Bench Press Dumbbells",
        "equipment": ["Dumbbell", "Bench"]
    }

    assert find_exercise(incline_exercise, index) is None
    print("Global name matching tests passed")


test_global_name_matching()


def test_global_matching_safety():
    exercise = {
        "name": "Bench Press Dumbbells",
        "equipment": ["Dumbbell", "Bench"]
    }

    # Wrong equipment
    wrong_equipment_index = [{
        "name": "Dumbbell Bench Press",
        "slug": "dumbbell-bench-press",
        "equipment": "Barbell"
    }]

    assert find_exercise(
        exercise, wrong_equipment_index
    ) is None

    # Ambiguous candidates
    ambiguous_index = [
        {
            "name": "Dumbbell Bench Press",
            "slug": "dumbbell-bench-press",
            "equipment": "Dumbbell"
        },
        {
            "name": "Bench Dumbbell Press",
            "slug": "bench-dumbbell-press",
            "equipment": "Dumbbell"
        }
    ]

    assert find_exercise(
        exercise, ambiguous_index
    ) is None

    # Missing equipment information
    unknown_equipment = {
        "name": "Bench Press Dumbbells",
        "equipment": []
    }

    assert find_exercise(
        unknown_equipment, [ambiguous_index[0]]
    ) is None

    print("Global matching safety tests passed")


test_global_matching_safety()


from integration import find_exercise

exercise = {
    "name": "Bench Press",
    "equipment": ["Barbell"]
}

index = [
    {
        "name": "Bench Press",
        "slug": "bench-press",
        "equipment": "Barbell"
    },
    {
        "name": "Bench Press",
        "slug": "another-bench-press",
        "equipment": "Barbell"
    }
]

assert find_exercise(exercise, index) is None

print("Ambiguous matching test passed")


from integration import name_signature

assert name_signature("Barbell Hack Squats") == name_signature("Barbell Hack Squat")

assert name_signature("Barbell Squat") != name_signature("Dumbbell Squat")

assert name_signature("Incline Bench Press") != name_signature("Decline Bench Press")

print("Plural normalization tests passed")