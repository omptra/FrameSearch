"""Reproducible fictional eyewear, with a stable ID for every size and color."""
import csv
import random
from pathlib import Path

CSV = Path(__file__).parent / "data" / "studio.csv"
PALETTE = {
    "black": "#191c25", "brown": "#673d2b", "blue": "#245da1", "grey": "#717981",
    "green": "#23624a", "gold": "#b28743", "silver": "#879499", "red": "#a02938",
    "pink": "#d9789b", "purple": "#6a428e", "teal": "#00777a", "amber": "#c67b22",
    "navy": "#1a3058", "white": "#d7d6cb", "olive": "#737537", "burgundy": "#752237",
    "orange": "#db6134", "champagne": "#c6a377", "coral": "#db665c", "bronze": "#996034",
}
SHAPES = "round oval rectangle square rounded_square aviator hexagonal cat_eye octagonal butterfly browline geometric".split()
# Base price, base weight, allowed rim styles.
MATERIALS = {
    "titanium": (2300, 10, ["full_rim", "half_rim", "rimless"]),
    "metal": (1100, 17, ["full_rim", "half_rim", "rimless"]),
    "acetate": (1300, 21, ["full_rim"]),
    "tr90": (850, 13, ["full_rim", "half_rim"]),
    "plastic": (650, 16, ["full_rim"]),
    "steel": (1500, 18, ["full_rim", "half_rim"]),
}
BRANDS = "Aurelio Miravo Veluna Corvia Asterin Orlune Tavera Lumaire Opaline Neroli".split()
STEMS = "Ar Bel Cal Dar El Fen Gal Hal Il Jun Kel Lor Mar Nor Or Pen Quin Ren Sol Tor".split()
ENDS = "a en is io un".split()


def generate():
    rng = random.Random(3817)
    combinations = [(s, m, r, f, t) for s in SHAPES for m, (_, _, rims) in MATERIALS.items()
                    for r in rims for f in ("matte", "satin", "glossy", "brushed")
                    for t in ("slim", "regular", "bold")
                    if (s != "browline" or r == "half_rim") and (r != "rimless" or t == "slim")]
    rng.shuffle(combinations)
    assert len(combinations) >= 1000
    rows = []
    for i, (shape, material, rim, finish, thickness) in enumerate(combinations[:1000]):
        brand = BRANDS[i // 100]
        model = STEMS[(i % 100) // 5] + ENDS[i % 5]
        style = f"{brand[:3].upper()}-{i%100+1:03}"
        price, grams, _ = MATERIALS[material]
        price += rng.randrange(0, 1600, 50) - 1
        bridge = rng.randint(15, 22)
        height = rng.randint(89, 110)
        for color in rng.sample(list(PALETTE), 5):
            accent = rng.choice([c for c in PALETTE if c != color]) if rng.random() < .38 else None
            shade = rng.choice(["light", "dark"]) if color not in ("black","white","gold","silver") else None
            transparency = rng.choice(["opaque","opaque","translucent","transparent"]) if material in ("acetate","tr90","plastic") else "opaque"
            design = f"{style}-{color.upper()}"
            description = f"{finish.title()} {thickness} {shape.replace('_',' ')} frame in {color}"
            if accent:
                description += f" with {accent} temples"
            for size, lens in [("S", 48), ("L", 54)]:
                weight = grams + {"slim":-1, "regular":2, "bold":5}[thickness] + (lens-48)*.3
                rows.append(dict(id=f"{design}-{size}", style_id=style, design_id=design,
                    name=f"{brand} {model} {color.title()}", brand=brand, description=description,
                    price_inr=price, shape=shape, primary_color=color, secondary_color=accent,
                    color_shade=shade, transparency=transparency, material=material, rim_type=rim,
                    finish=finish, thickness=thickness, size=size, lens_width_mm=lens,
                    bridge_mm=bridge, frame_width_mm=2*lens+bridge+14, temple_mm=135 if size=="S" else 145,
                    weight_grams=round(weight+rng.uniform(-.6,.6),1), available=rng.random()>.09,
                    aspect_percent=height, source="synthetic"))
    rng.shuffle(rows)
    return rows


def load():
    with CSV.open(newline="") as stream:
        for p in csv.DictReader(stream):
            for field in ("price_inr","frame_width_mm","bridge_mm","temple_mm","lens_width_mm","aspect_percent"):
                p[field] = int(p[field])
            p["available"] = p["available"] == "True"
            p["weight_grams"] = float(p["weight_grams"])
            for key in ("secondary_color","color_shade"):
                p[key] = p[key] or None
            p["image_path"] = None
            yield p


if __name__ == "__main__":
    products = generate()
    with CSV.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(products[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(products)
    print(len(products), "variants", sum(p["available"] for p in products), "available")
