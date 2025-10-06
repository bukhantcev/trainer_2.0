def adjust_weight_for_equipment(weight, equipment_type):
    """
    Корректировка веса в зависимости от типа оборудования

    Для гантелей - делим на 2 и округляем (вес одной гантели)
    Для остального - просто округляем до целого
    """
    if equipment_type == 'гантели':
        # Для гантелей делим на 2 (вес одной гантели) и округляем
        return int(round(weight / 2))
    else:
        # Для штанги, тренажеров и своего веса - просто округляем
        return int(round(weight))


def format_weight_display(weight, equipment_type):
    if weight == 0:
        return "собственный вес"

    if equipment_type == 'гантели':
        # weight - это ОБЩИЙ вес, делим на 2 для веса одной гантели
        weight_per_db = int(weight / 2)
        return f"2 × {weight_per_db} кг"
    else:
        return f"{weight} кг"