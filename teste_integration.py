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