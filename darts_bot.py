import math
import random


# Radien in Millimetern (PDC-Standard)
INNER_BULL = 6.35
OUTER_BULL = 15.9
TRIPLE_INNER = 99.0
TRIPLE_OUTER = 107.0
DOUBLE_INNER = 162.0
DOUBLE_OUTER = 170.0

# Mittlere Radien der Ringe
RADIUS_TRIPLE = (TRIPLE_INNER + TRIPLE_OUTER) / 2
RADIUS_DOUBLE = (DOUBLE_INNER + DOUBLE_OUTER) / 2
RADIUS_SINGLE_OUTER = (TRIPLE_OUTER + DOUBLE_INNER) / 2

# Reihenfolge der Segmente, beginnend bei 0°–18° (gegen den Uhrzeigersinn)
SEGMENT_ORDER = [6, 13, 4, 18, 1, 20, 5, 12, 9, 14, 11, 8, 16, 7, 19, 3, 17, 2, 15, 10]


def segment_center_angle(segment_value):
    """Gibt den Mittelpunktwinkel eines Segments in Grad zurück."""
    idx = SEGMENT_ORDER.index(segment_value)
    return idx * 18.0 + 9.0


def polar_to_cart(r, angle_deg):
    """Wandelt Polar- in Kartesische Koordinaten um."""
    rad = math.radians(angle_deg)
    return (r * math.cos(rad), r * math.sin(rad))


def cart_to_polar(x, y):
    """Wandelt Kartesisch in Polar um (Winkel 0–360)."""
    r = math.hypot(x, y)
    angle = math.degrees(math.atan2(y, x))
    if angle < 0:
        angle += 360.0
    return (r, angle)


def rotate_point(x, y, angle_deg):
    """Rotiert einen Punkt (x, y) um den Ursprung um den Winkel angle_deg (gegen den Urzeigersinn)."""
    rad = math.radians(angle_deg)
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)
    return (x * cos_a - y * sin_a, x * sin_a + y * cos_a)


def determine_segment(angle_deg):
    """Ordnet einen Winkel einem Segmentwert zu."""
    idx = int(angle_deg // 18) % 20
    return SEGMENT_ORDER[idx]


def determine_ring(radius):
    """Bestimmt den getroffenen Ring bzw. "miss" anhand des Radius."""
    if radius <= INNER_BULL:
        return "inner_bull"
    if radius <= OUTER_BULL:
        return "outer_bull"
    if radius <= TRIPLE_INNER:
        return "single_inner"
    if radius <= TRIPLE_OUTER:
        return "triple"
    if radius <= DOUBLE_INNER:
        return "single_outer"
    if radius <= DOUBLE_OUTER:
        return "double"
    return "miss"


def target_to_coordinate(target):
    """Wandelt ein Feld (z. B. T20, D16, S19, BULL, S25) in Koordinaten (x, y) um."""
    target = target.strip().upper()
    if target == "BULL":
        return (0.0, 0.0)
    if target == "S25":
        return (0.0, (INNER_BULL + OUTER_BULL) / 2)

    ring = target[0]
    value = int(target[1:])
    angle = segment_center_angle(value)
    if ring == "D":
        radius = RADIUS_DOUBLE
    elif ring == "T":
        radius = RADIUS_TRIPLE
    elif ring == "S":
        radius = RADIUS_SINGLE_OUTER
    else:
        raise ValueError(f"Unsupported ring for target {target}")
    return polar_to_cart(radius, angle)


def score_from_coordinate(x, y):
    """Berechnet Punkte und Feld-Label für eine Koordinate (x, y)."""
    r, angle = cart_to_polar(x, y)
    ring = determine_ring(r)

    if ring == "miss":
        return 0, "MISS"
    if ring == "inner_bull":
        return 50, "BULL"
    if ring == "outer_bull":
        return 25, "S25"

    segment_value = determine_segment(angle)
    if ring == "triple":
        return 3 * segment_value, f"T{segment_value}"
    if ring == "double":
        return 2 * segment_value, f"D{segment_value}"
    return segment_value, f"S{segment_value}"


def choose_target(remainder, darts_left, blocked, checkout_table):
    """Wählt Ziel basierend auf Rest, Darts, Block-Logik und Checkout-Table aus."""
    block_percent = 0.05    #5% Chance, dass auf das geworfene Ziel vom Dart blockiert wird (beim Scoring)
    if remainder <= 170:
        plan = checkout_table.get(darts_left, {}).get(remainder)
        if plan is None:
            plan = checkout_table.get(darts_left + 3, {}).get(remainder)
        return plan[-1], blocked

    if blocked:
        if random.random() < block_percent:
            return "T18", blocked
        else:
            return "T19", blocked
    if darts_left < 3 and random.random() < block_percent:
        blocked = True
        return "T19", blocked
    return "T20", blocked


def throw_at(target, sigma):
    """Simuliert einen Wurf mit Streuung und liefert Punkte/Label."""
    aim_x, aim_y = target_to_coordinate(target)
    actual_x = aim_x + random.gauss(0, sigma)
    actual_y = aim_y + random.gauss(0, sigma)
    return score_from_coordinate(actual_x, actual_y)


def throw_at_with_coordinate(target, sigma):
    """Simuliert einen Wurf mit Streuung und liefert Punkte/Label und Koordinaten (x, y)."""
    aim_x, aim_y = target_to_coordinate(target)
    actual_x = aim_x + random.gauss(0, sigma)
    actual_y = aim_y + random.gauss(0, sigma)
    points, hit_label = score_from_coordinate(actual_x, actual_y)
    return actual_x, actual_y, points, hit_label


def is_double_label(label):
    """Prüft, ob ein Feld ein Double/BULL ist"""
    return label.startswith("D") or label == "BULL"


def play_visit(remainder, sigma, checkout_table):
    """Simuliert eine Aufnahme (3 Darts) und gibt die Rückgabe: visit_points, darts_thrown, checkout_attempts, darts_score[]."""
    score = remainder
    visit_points = 0
    checkout_attempts = 0
    darts_thrown = 0
    blocked = False
    darts_score = [0, 0, 0]

    for dart_index in range(3):
        darts_left = 3 - dart_index
        target, blocked = choose_target(score, darts_left, blocked, checkout_table)

        if score <= 50 and is_double_label(target):
            checkout_attempts += 1

        points, hit_label = throw_at(target, sigma)
        darts_score[dart_index] = points
        darts_thrown += 1
        new_score = score - points

        if new_score < 0 or new_score == 1:
            visit_points = 0
            break

        if new_score == 0:
            if is_double_label(hit_label):
                visit_points += points
            else:
                visit_points = 0
            break

        score = new_score
        visit_points += points

    return visit_points, darts_thrown, checkout_attempts, darts_score


def play_leg(sigma, checkout_table):
    """Simuliert ein Leg von 501 bis Checkout und gibt die dafür benötigten Darts und Checkout-Versuche zurück"""
    score = 501
    darts_total = 0
    double_total = 0
    while score > 0:
        visit_points, darts_thrown, checkout_attempts, darts_score = play_visit(score, sigma, checkout_table)
        darts_total += darts_thrown
        double_total += checkout_attempts
        score -= visit_points
    return darts_total, double_total


def visualize_leg(sigma, checkout_table, outfile="leg.png", seed=None):
    """Simuliert ein Leg und erstellt ein Dartboard-Plot mit den Treffern der einzelnen Darts."""
    if seed is not None:
        random.seed(seed)

    darts = []
    score = 501
    checkout_attempts = 0
    while score > 0:
        start_score = score
        blocked = False
        for dart_index in range(3):
            darts_left = 3 - dart_index
            target, blocked = choose_target(score, darts_left, blocked, checkout_table)
            if score <= 50 and is_double_label(target):
                checkout_attempts += 1
            x, y, points, hit_label = throw_at_with_coordinate(target, sigma)
            darts.append((x, y, hit_label, points))

            new_score = score - points
            if new_score < 0 or new_score == 1:
                score = start_score
                break
            if new_score == 0:
                if is_double_label(hit_label):
                    score = 0
                else:
                    score = start_score
                break
            score = new_score

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle
    from matplotlib.lines import Line2D

    rotation_deg = 90.0 - segment_center_angle(20)

    fig, ax = plt.subplots(figsize=(6, 6))
    ax.set_aspect("equal", "box")
    ax.axis("off")

    # Bull fills for clarity.
    ax.add_patch(Circle((0, 0), OUTER_BULL, color="#a5d6a7", alpha=0.2, linewidth=0))
    ax.add_patch(Circle((0, 0), INNER_BULL, color="#ef9a9a", alpha=0.4, linewidth=0))

    ring_specs = [
        (DOUBLE_OUTER, 2.0),
        (DOUBLE_INNER, 1.0),
        (TRIPLE_OUTER, 1.0),
        (TRIPLE_INNER, 1.0),
        (OUTER_BULL, 1.0),
        (INNER_BULL, 1.0),
    ]
    for radius, lw in ring_specs:
        ax.add_patch(
            Circle((0, 0), radius, fill=False, edgecolor="black", linewidth=lw)
        )

    for i in range(20):
        angle = rotation_deg + i * 18.0
        x_end, y_end = polar_to_cart(DOUBLE_OUTER, angle)
        ax.plot([0, x_end], [0, y_end], color="black", linewidth=0.6)

    label_radius = DOUBLE_OUTER + 15
    for value in SEGMENT_ORDER:
        angle = rotation_deg + segment_center_angle(value)
        x_label, y_label = polar_to_cart(label_radius, angle)
        ax.text(x_label, y_label, str(value), ha="center", va="center", fontsize=8)

    rotated = []
    for x, y, hit_label, points in darts:
        plot_x, plot_y = rotate_point(x, y, rotation_deg)
        rotated.append((plot_x, plot_y))

    if rotated:
        category_colors = {
            "single": "#1f77b4",
            "double": "#d62728",
            "triple": "#2ca02c",
            "miss": "#7f7f7f",
        }
        xs = [p[0] for p in rotated]
        ys = [p[1] for p in rotated]
        colors = []
        for _, _, hit_label, _ in darts:
            if hit_label.startswith("T"):
                colors.append(category_colors["triple"])
            elif is_double_label(hit_label):
                colors.append(category_colors["double"])
            elif hit_label.startswith("S") or hit_label == "S25":
                colors.append(category_colors["single"])
            else:
                colors.append(category_colors["miss"])
        ax.scatter(
            xs,
            ys,
            c=colors,
            s=28,
            edgecolor="black",
            linewidths=0.3,
            zorder=5,
        )

    legend_handles = [
        Line2D([], [], linestyle="none", label=f"sigma: {sigma:.2f}"),
        Line2D([], [], linestyle="none", label=f"darts: {len(darts)}"),
        Line2D([], [], linestyle="none", label=f"average: {501 * 3 / len(darts):.2f}"),
        Line2D([], [], linestyle="none", label=f"double attempts: {checkout_attempts}"),
    ]
    ax.legend(handles=legend_handles, loc="lower right", frameon=True, fontsize=8)

    max_dart_radius = 0.0
    if rotated:
        max_dart_radius = max(math.hypot(x, y) for x, y in rotated)
    max_radius = max(DOUBLE_OUTER, label_radius, max_dart_radius) + 10
    ax.set_xlim(-max_radius, max_radius)
    ax.set_ylim(-max_radius, max_radius)

    fig.savefig(outfile, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return darts, outfile


def average(sigma, legs, checkout_table):
    """Simuliert mehrere Legs und gibt Average + Doppelquote zurück."""
    darts_total = double_total = 0
    for _ in range(max(1, legs)):
        darts, double = play_leg(sigma, checkout_table)
        darts_total += darts
        double_total += double
    return 501 * legs * 3 / darts_total, legs / double_total



SEGMENT_NEIGHBORS = {}
for index, value in enumerate(SEGMENT_ORDER):
    left_value = SEGMENT_ORDER[index - 1]
    right_value = SEGMENT_ORDER[(index + 1) % len(SEGMENT_ORDER)]
    SEGMENT_NEIGHBORS[value] = (left_value, right_value)


def parse_target(target):
    """Zerlegt ein Ziel-Label in Ring + Wert (inkl. BULL/S25)."""
    target = target.strip().upper()
    if target == "BULL":
        return "BULL", 25
    if target == "S25":
        return "S", 25
    return target[0], int(target[1:])


def outcomes_for_target(target, TRIPLE_HIT_PROBS, DOUBLE_HIT_PROBS, SINGLE_HIT_PROBS, BULL_HIT_PROBS, S25_HIT_PROBS):
    """Listet mögliche Treffer inkl. Score/Label/Probability für ein Ziel, anhand von Trefferwahrscheinlichkeiten, auf."""
    normalized = target.strip().upper()
    if normalized == "BULL":

        return [
            (50, "BULL", BULL_HIT_PROBS["BULL"]),
            (25, "S25", BULL_HIT_PROBS["S25"]),
            (1, "S1", BULL_HIT_PROBS["MISS"]/20),
            (2, "S2", BULL_HIT_PROBS["MISS"]/20),
            (3, "S3", BULL_HIT_PROBS["MISS"]/20),
            (4, "S4", BULL_HIT_PROBS["MISS"]/20),
            (5, "S5", BULL_HIT_PROBS["MISS"]/20),
            (6, "S6", BULL_HIT_PROBS["MISS"]/20),
            (7, "S7", BULL_HIT_PROBS["MISS"]/20),
            (8, "S8", BULL_HIT_PROBS["MISS"]/20),
            (9, "S9", BULL_HIT_PROBS["MISS"]/20),
            (10, "S10", BULL_HIT_PROBS["MISS"]/20),
            (11, "S11", BULL_HIT_PROBS["MISS"]/20),
            (12, "S12", BULL_HIT_PROBS["MISS"]/20),
            (13, "S13", BULL_HIT_PROBS["MISS"]/20),
            (14, "S14", BULL_HIT_PROBS["MISS"]/20),
            (15, "S15", BULL_HIT_PROBS["MISS"]/20),
            (16, "S16", BULL_HIT_PROBS["MISS"]/20),
            (17, "S17", BULL_HIT_PROBS["MISS"]/20),
            (18, "S18", BULL_HIT_PROBS["MISS"]/20),
            (19, "S19", BULL_HIT_PROBS["MISS"]/20),
            (20, "S20", BULL_HIT_PROBS["MISS"]/20),
        ]

    ring, value = parse_target(normalized)
    if ring == "S" and value == 25:
        return [
            (25, "S25", S25_HIT_PROBS["S25"]),
            (50, "BULL", S25_HIT_PROBS["BULL"]),
            (1, "S1", S25_HIT_PROBS["MISS"]/20),
            (2, "S2", S25_HIT_PROBS["MISS"]/20),
            (3, "S3", S25_HIT_PROBS["MISS"]/20),
            (4, "S4", S25_HIT_PROBS["MISS"]/20),
            (5, "S5", S25_HIT_PROBS["MISS"]/20),
            (6, "S6", S25_HIT_PROBS["MISS"]/20),
            (7, "S7", S25_HIT_PROBS["MISS"]/20),
            (8, "S8", S25_HIT_PROBS["MISS"]/20),
            (9, "S9", S25_HIT_PROBS["MISS"]/20),
            (10, "S10", S25_HIT_PROBS["MISS"]/20),
            (11, "S11", S25_HIT_PROBS["MISS"]/20),
            (12, "S12", S25_HIT_PROBS["MISS"]/20),
            (13, "S13", S25_HIT_PROBS["MISS"]/20),
            (14, "S14", S25_HIT_PROBS["MISS"]/20),
            (15, "S15", S25_HIT_PROBS["MISS"]/20),
            (16, "S16", S25_HIT_PROBS["MISS"]/20),
            (17, "S17", S25_HIT_PROBS["MISS"]/20),
            (18, "S18", S25_HIT_PROBS["MISS"]/20),
            (19, "S19", S25_HIT_PROBS["MISS"]/20),
            (20, "S20", S25_HIT_PROBS["MISS"]/20),
        ]

    left_value, right_value = SEGMENT_NEIGHBORS[value]
    if ring == "T":
        return [
            (3 * value, f"T{value}", TRIPLE_HIT_PROBS["T"]),
            (value, f"S{value}", TRIPLE_HIT_PROBS["S"]),
            (3 * left_value, f"T{left_value}", TRIPLE_HIT_PROBS["T_left"]),
            (3 * right_value, f"T{right_value}", TRIPLE_HIT_PROBS["T_right"]),
            (left_value, f"S{left_value}", TRIPLE_HIT_PROBS["S_left"]),
            (right_value, f"S{right_value}", TRIPLE_HIT_PROBS["S_right"]),
        ]
    if ring == "D":
        return [
            (2 * value, f"D{value}", DOUBLE_HIT_PROBS["D"]),
            (value, f"S{value}", DOUBLE_HIT_PROBS["S"]),
            (2 * left_value, f"D{left_value}", DOUBLE_HIT_PROBS["D_left"]),
            (2 * right_value, f"D{right_value}", DOUBLE_HIT_PROBS["D_right"]),
            (left_value, f"S{left_value}", DOUBLE_HIT_PROBS["S_left"]),
            (right_value, f"S{right_value}", DOUBLE_HIT_PROBS["S_right"]),
            (0, "MISS", DOUBLE_HIT_PROBS["0"]),
        ]
    if ring == "S":
        return [
            (value, f"S{value}", SINGLE_HIT_PROBS["S"]),
            (left_value, f"S{left_value}", SINGLE_HIT_PROBS["S_left"]),
            (right_value, f"S{right_value}", SINGLE_HIT_PROBS["S_right"]),
            (3 * value, f"T{value}", SINGLE_HIT_PROBS["T"]),
            (2 * value, f"D{value}", SINGLE_HIT_PROBS["D"]),
        ]
    raise ValueError(f"Unsupported target {target}")


def visit_score_distribution(remainder, checkout_table, TRIPLE_HIT_PROBS, DOUBLE_HIT_PROBS, SINGLE_HIT_PROBS, BULL_HIT_PROBS, S25_HIT_PROBS, darts_left=3):
    if remainder < 2 or remainder > 170:
        raise ValueError("remainder must be between 2 and 170")
    if darts_left not in checkout_table:
        raise ValueError("darts_left must be 1, 2, or 3")

    totals = {}

    def add_total(total, prob):
        if prob <= 0:
            return
        totals[total] = totals.get(total, 0.0) + prob

    def recurse(score, darts_remaining, points_so_far, prob):
        target = checkout_table.get(darts_remaining, {}).get(score)
        if target is None:
            target = checkout_table.get(darts_remaining + 3, {}).get(score)
        if not target:
            raise ValueError(
                f"Missing checkout target for remainder {score} with {darts_remaining} darts left"
            )

        for hit_score, label, hit_prob in outcomes_for_target(target[-1], TRIPLE_HIT_PROBS, DOUBLE_HIT_PROBS, SINGLE_HIT_PROBS, BULL_HIT_PROBS, S25_HIT_PROBS):
            if hit_prob <= 0:
                continue
            next_prob = prob * hit_prob
            new_score = score - hit_score

            if new_score < 0 or new_score == 1:
                add_total(0, next_prob)
                continue

            if new_score == 0:
                if is_double_label(label):
                    add_total(points_so_far + hit_score, next_prob)
                else:
                    add_total(0, next_prob)
                continue

            if darts_remaining == 1:
                add_total(points_so_far + hit_score, next_prob)
                continue

            recurse(new_score, darts_remaining - 1, points_so_far + hit_score, next_prob)

    recurse(remainder, darts_left, 0, 1.0)
    return totals


def top_five_visit_scores(remainder, checkout_table, TRIPLE_HIT_PROBS, DOUBLE_HIT_PROBS, SINGLE_HIT_PROBS, BULL_HIT_PROBS, S25_HIT_PROBS, darts_left=3, limit=5):
    totals = visit_score_distribution(remainder, checkout_table, TRIPLE_HIT_PROBS, DOUBLE_HIT_PROBS, SINGLE_HIT_PROBS, BULL_HIT_PROBS, S25_HIT_PROBS, darts_left=darts_left)
    ranked = [
        {"score": score, "prob": prob} for score, prob in totals.items()
    ]
    ranked.sort(key=lambda item: (-item["prob"], -item["score"]))
    top_five = [i["score"] for i in ranked[:limit]]
    return top_five
    

def get_probs(sigma, n):
    """Ermittelt Trefferwahrscheinlichkeiten für verschiedene Ziele (T/D/S/BULL/S25)."""
    target = "T20"
    treffer = single = single_nachbar = triple_nachbar = fehler = 0
    for _ in range(n):
        score, segment = throw_at(target, sigma)
        if score == 60:
            treffer += 1
        elif score == 20:
            single +=1
        elif score == 1 or score == 5:
            single_nachbar += 1
        elif score == 3 or score == 15:
            triple_nachbar += 1
        else:
            fehler += 1
    
    TRIPLE_HIT_PROBS = {
        "T": treffer / n,
        "S": single / n,
        "T_left": triple_nachbar / n / 2,
        "T_right": triple_nachbar / n / 2,
        "S_left": single_nachbar / n / 2,
        "S_right": single_nachbar / n / 2,
    }

    target = "D20"
    treffer = single = single_nachbar = doppel_nachbar = fehler = miss = 0
    for _ in range(n):
        score, segment = throw_at(target, sigma)
        if score == 40:
            treffer += 1
        elif score == 20:
            single +=1
        elif score == 1 or score == 5:
            single_nachbar += 1
        elif score == 2 or score == 10:
            doppel_nachbar += 1
        elif score == 0:
            miss += 1
        else:
            fehler += 1

    DOUBLE_HIT_PROBS = {
        "D": treffer / n,
        "S": single / n,
        "D_left": doppel_nachbar / n / 2,
        "D_right": doppel_nachbar / n / 2,
        "S_left": single_nachbar / n / 2,
        "S_right": single_nachbar / n / 2,
        "0": miss / n,
    }

    target = "S20"
    treffer = trippel = single_nachbar = doppel = fehler = 0
    for _ in range(n):
        score, segment = throw_at(target, sigma)
        if score == 20:
            treffer += 1
        elif score == 1 or score == 5:
            single_nachbar += 1
        elif score == 60:
            trippel += 1
        elif score == 40:
            doppel += 1
        else:
            fehler += 1

    SINGLE_HIT_PROBS = {
        "S": treffer / n,
        "S_left": single_nachbar / n / 2,
        "S_right": single_nachbar / n / 2,
        "T": trippel / n,
        "D": doppel / n,
    }

    target = "BULL"
    treffer = single = rest = 0
    for _ in range(n):
        score, segment = throw_at(target, sigma)
        if score == 50:
            treffer += 1
        elif score == 25:
            single += 1
        else:
            rest += 1

    BULL_HIT_PROBS = {
        "BULL": treffer / n,
        "S25": single / n,
        "MISS": rest / n,
    }

    target = "S25"
    treffer = doppel = rest = 0
    for _ in range(n):
        score, segment = throw_at(target, sigma)
        if score == 25:
            treffer += 1
        elif score == 50:
            doppel += 1
        else:
            rest += 1

    S25_HIT_PROBS = {
        "S25": treffer / n,
        "BULL": doppel / n,
        "MISS": rest / n,
    }

    return TRIPLE_HIT_PROBS, DOUBLE_HIT_PROBS, SINGLE_HIT_PROBS, BULL_HIT_PROBS, S25_HIT_PROBS


def find_checkout_way(sigma, n, max_darts_left=6, max_score=170, targets=None, tie_tolerance=1e-12):
    """Erstellt eine Checkout-Tabelle mit den wahrscheinlichsten Wegen, das Leg zu beenden"""
    TRIPLE_HIT_PROBS, DOUBLE_HIT_PROBS, SINGLE_HIT_PROBS, BULL_HIT_PROBS, S25_HIT_PROBS = get_probs(sigma, n)
    if targets is None:
        targets = []
        for value in range(1, 21):
            targets.append(f"S{value}")
        for value in range(1, 21):
            targets.append(f"D{value}")
        for value in range(1, 21):
            targets.append(f"T{value}")
        targets.extend(["BULL", "S25"])

    checkout_table = {darts_left: {} for darts_left in range(1, max_darts_left + 1)}
    best_probs = {darts_left: {} for darts_left in range(1, max_darts_left + 1)}

    for darts_left in range(1, max_darts_left + 1):
        for score in range(2, max_score + 1):
            best_prob = 0.0
            best_targets = []
            for target in targets:
                finish_prob = 0.0
                for hit_score, label, hit_prob in outcomes_for_target(target, TRIPLE_HIT_PROBS, DOUBLE_HIT_PROBS, SINGLE_HIT_PROBS, BULL_HIT_PROBS, S25_HIT_PROBS):
                    if hit_prob <= 0:
                        continue
                    new_score = score - hit_score

                    if new_score < 0 or new_score == 1:
                        continue

                    if new_score == 0:
                        if is_double_label(label):
                            finish_prob += hit_prob
                        continue

                    if darts_left == 1:
                        continue

                    finish_prob += hit_prob * best_probs[darts_left - 1].get(new_score, 0.0)

                if finish_prob > best_prob + tie_tolerance:
                    best_prob = finish_prob
                    best_targets = [target]
                elif best_prob > 0 and abs(finish_prob - best_prob) <= tie_tolerance:
                    if target not in best_targets:
                        best_targets.append(target)

            if best_prob > 0:
                checkout_table[darts_left][score] = best_targets
                best_probs[darts_left][score] = best_prob

    return checkout_table
    


def top_eight_labels(remainder, checkout_table, TRIPLE_HIT_PROBS, DOUBLE_HIT_PROBS, SINGLE_HIT_PROBS, BULL_HIT_PROBS, S25_HIT_PROBS, darts_left=3, limit=8):
    """Ermittlelt die wahrscheinlichsten Labels für eine Aufnahme, anhand vom Restscore und Trefferwahrscheinlichkeiten"""
    if remainder < 2 or remainder > 170:
        raise ValueError("remainder must be between 2 and 170")
    if darts_left not in checkout_table:
        raise ValueError("darts_left must be 1, 2, or 3")

    label_probs = {}

    def add_label(label, prob):
        if prob <= 0:# or label == "MISS":
            return
        label_probs[label] = label_probs.get(label, 0.0) + prob

    def label_score(label):
        if label == "BULL":
            return 50
        if label == "S25":
            return 25
        if label == "MISS":
            return 0
        ring = label[0]
        value = int(label[1:])
        if ring == "S":
            return value
        if ring == "D":
            return 2 * value
        if ring == "T":
            return 3 * value
        return 0

    def recurse(score, darts_remaining, prob):
        target = checkout_table.get(darts_remaining, {}).get(score)
        if target is None:
            target = checkout_table.get(darts_remaining + 3, {}).get(score)
        if not target:
            raise ValueError(
                f"Missing checkout target for remainder {score} with {darts_remaining} darts left"
            )

        for hit_score, label, hit_prob in outcomes_for_target(target[-1], TRIPLE_HIT_PROBS, DOUBLE_HIT_PROBS, SINGLE_HIT_PROBS, BULL_HIT_PROBS, S25_HIT_PROBS):
            if hit_prob <= 0:
                continue
            next_prob = prob * hit_prob
            add_label(label, next_prob)
            new_score = score - hit_score

            if new_score < 0 or new_score == 1:
                continue

            if new_score == 0:
                continue

            if darts_remaining == 1:
                continue

            recurse(new_score, darts_remaining - 1, next_prob)

    recurse(remainder, darts_left, 1.0)
    ranked = [
        {"label": label, "prob": prob} for label, prob in label_probs.items()
    ]
    ranked.sort(
        key=lambda item: (-item["prob"], -label_score(item["label"]), item["label"])
    )
    top_eight = [i["label"] for i in ranked[:limit]]
    return top_eight


def find_average(avg, N, tolerance):
    """Ermittelt die Standardabweichung (sigma), um einen bestimmten Average zu erreichen"""
    sigma_max = 60
    sigma_min = 0
    sigma = 30 
    searching = True
    while searching:
        checkout_table = find_checkout_way(sigma, N)
        achieved_avg, double_qoute = average(sigma, N, checkout_table)
        if abs(achieved_avg - avg) <= tolerance:
             searching = False
        if achieved_avg < avg:
            sigma_max = sigma
            sigma = (sigma + sigma_min)/2
        else:
                sigma_min = sigma
                sigma = (sigma + sigma_max)/2
    print(
            f"Ziel-Average {avg} erreicht mit Standardabweichung {sigma} "
            f"~{achieved_avg:.2f} (Toleranz ±{tolerance}) - Doppelqoute: {(double_qoute * 100):.1f}%"
        )
    return sigma


def main():
    average = 60
    tolerance = 0.05
    n = 100000
    sigma = find_average(average, n, tolerance)
    #sigma = 13.37

    checkout_table = find_checkout_way(sigma, n)
    visualize_leg(sigma, checkout_table, seed=1)

    score = 140
    TRIPLE_HIT_PROBS, DOUBLE_HIT_PROBS, SINGLE_HIT_PROBS, BULL_HIT_PROBS, S25_HIT_PROBS = get_probs(sigma, n)
    print(f"Trefferwahrscheinlichkeiten beim Zielen auf ein Tripple-Feld (Average: {average}):")
    print(f"Tripple-Feld: {TRIPLE_HIT_PROBS["T"] * 100:.1f}%")
    print(f"Single-Feld: {TRIPLE_HIT_PROBS["S"] * 100:.1f}%")
    print(f"benachbartes Tripple-Feld (links): {TRIPLE_HIT_PROBS["T_left"] * 100:.1f}%")
    print(f"benachbartes Tripple-Feld (rechts): {TRIPLE_HIT_PROBS["T_right"] * 100:.1f}%")
    print(f"benachbartes Single-Feld (links): {TRIPLE_HIT_PROBS["S_left"] * 100:.1f}%")
    print(f"benachbartes Single-Feld (rechts): {TRIPLE_HIT_PROBS["S_right"] * 100:.1f}%")


    top_five = top_five_visit_scores(score, checkout_table, TRIPLE_HIT_PROBS, DOUBLE_HIT_PROBS, SINGLE_HIT_PROBS, BULL_HIT_PROBS, S25_HIT_PROBS)
    print(f"Top 5 wahrscheinlichsten Scores bei einem Restscore von {score} mit einem Average von {average}: {top_five}")

    top_eight = top_eight_labels(score, checkout_table, TRIPLE_HIT_PROBS, DOUBLE_HIT_PROBS, SINGLE_HIT_PROBS, BULL_HIT_PROBS, S25_HIT_PROBS)
    print(f"Top 8 wahrscheinlichsten Felder bei einem Restscore von {score} mit einem Average von {average}: {top_eight}")
    


if __name__ == "__main__":
    main()
