"""
Question bank.  OOP layout:

    Grade (8 / 9 / 10)
      ├── algebra  : Topic subclass   (easy / medium / hard)
      └── geometry : Topic subclass   (easy / medium / hard)

Every Topic generates fresh randomised MCQs modelled on the uploaded chapters:
  Class 8  : Algebraic Expressions & Identities | Understanding Quadrilaterals
  Class 9  : Exploring Algebraic Identities     | Circles (Ganita Manjari)
  Class 10 : Pair of Linear Equations           | Coordinate Geometry
"""
import math
import random
from abc import ABC, abstractmethod
from enum import Enum


class Difficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


# ───────────────────────── helpers ─────────────────────────
_SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def pw(v, n):
    return v if n == 1 else v + str(n).translate(_SUP)


def sg(n):
    return f"+ {n}" if n > 0 else f"- {abs(n)}"


def num(v):
    return str(int(v)) if float(v).is_integer() else str(v)


def pt(x, y):
    return f"({num(x)}, {num(y)})"


def poly(terms):
    """[(coef, 'x²'), (3, 'x'), (-2, '')] -> '3x - 2'"""
    s = ""
    for c, v in terms:
        if c == 0:
            continue
        a = abs(c)
        t = ("" if (a == 1 and v) else str(a)) + v
        s += (("-" if c < 0 else "") + t) if not s else ((" - " if c < 0 else " + ") + t)
    return s or "0"


def mcq(prompt, correct, wrong, hint, explanation, source):
    correct = str(correct)
    opts = [correct]
    for w in wrong:
        if str(w) not in opts:
            opts.append(str(w))
    for f in ("None of these", "Cannot be determined", "Not enough data"):
        if len(opts) >= 4:
            break
        if f not in opts:
            opts.append(f)
    opts = opts[:4]
    random.shuffle(opts)
    return {"prompt": prompt, "options": opts, "answer": opts.index(correct),
            "hint": hint, "explanation": explanation, "source": source}


TRIPLES = [(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17), (9, 12, 15), (7, 24, 25)]


# ───────────────────────── base classes ─────────────────────────
class Topic(ABC):
    grade = 0
    key = ""
    title = ""
    context = ""  # summary of the textbook chapter (also fed to the AI generator)

    def generate(self, difficulty):
        return {"easy": self.easy, "medium": self.medium, "hard": self.hard}[Difficulty(difficulty).value]()

    def batch(self, difficulty, n):
        out, seen = [], set()
        for _ in range(n * 20):
            q = self.generate(difficulty)
            if q["prompt"] not in seen:
                seen.add(q["prompt"])
                out.append(q)
            if len(out) == n:
                break
        return out

    @abstractmethod
    def easy(self): ...

    @abstractmethod
    def medium(self): ...

    @abstractmethod
    def hard(self): ...


class Grade:
    def __init__(self, number, algebra: Topic, geometry: Topic):
        self.number = number
        self.topics = {"algebra": algebra, "geometry": geometry}

    def topic(self, key) -> Topic:
        return self.topics[key]

    def meta(self):
        return {"grade": self.number, "topics": {k: t.title for k, t in self.topics.items()}}


# ───────────────────────── GRADE 8 ─────────────────────────
class Grade8Algebra(Topic):
    grade, key = 8, "algebra"
    title = "Algebraic Expressions & Identities"
    context = ("Adding/subtracting polynomials, multiplying monomials (coefficients multiply, powers add), "
               "monomial x polynomial and binomial x binomial using the distributive law, combining like terms.")
    SRC = "Class 8 · Algebraic Expressions and Identities"

    def easy(self):
        a, b = random.randint(2, 9), random.choice([-1, 1]) * random.randint(2, 9)
        m, n, v = random.randint(1, 3), random.randint(1, 3), random.choice("xyp")
        ans = poly([(a * b, pw(v, m + n))])
        wrong = [poly([(a * b, pw(v, m * n))]), poly([(a + b, pw(v, m + n))]),
                 poly([(a * b, pw(v, m + n - 1))]), poly([(-a * b, pw(v, m + n))]), poly([(a * b, pw(v, m + n + 1))])]
        return mcq(f"Multiply: ({poly([(a, pw(v, m))])}) × ({poly([(b, pw(v, n))])})", ans, wrong,
                   "Multiply the coefficients, then ADD the powers of the same variable.",
                   f"({a} × {b}) and {v}^{m} × {v}^{n} = {v}^{m + n}, so the product is {ans}.", self.SRC)

    def medium(self):
        a, b = random.choice([i for i in range(-9, 10) if i]), random.choice([i for i in range(-9, 10) if i])
        x2 = "x²"
        ans = poly([(1, x2), (a + b, "x"), (a * b, "")])
        wrong = [poly([(1, x2), (a + b, "x"), (-a * b, "")]), poly([(1, x2), (a * b, "x"), (a + b, "")]),
                 poly([(1, x2), (a - b, "x"), (a * b, "")]), poly([(1, x2), (a + b, "x")]),
                 poly([(1, x2), (-(a + b), "x"), (a * b, "")])]
        return mcq(f"Expand: (x {sg(a)})(x {sg(b)})", ans, wrong,
                   "Every term of one bracket multiplies every term of the other. Then combine like terms.",
                   f"x·x + ({a}+{b})x + ({a})({b}) = {ans}.", self.SRC)

    def hard(self):
        a, b, c, d, e = random.randint(2, 4), random.randint(2, 4), random.randint(1, 6), random.randint(2, 5), random.randint(1, 6)
        t = random.choice([-3, -2, -1, 1, 2, 3])
        val = a * b * t * t - (a * c + d) * t + d * e
        wrong = [a * b * t * t - (a * c - d) * t + d * e, a * b * t * t - (a * c + d) * t - d * e,
                 val + 2 * d * e, val - 2 * d * e, a * b * t * t - a * c * t]
        return mcq(f"Simplify {a}x({b}x − {c}) − {d}(x − {e}) and evaluate it at x = {t}.", val, wrong,
                   "Expand both products first (watch the minus sign before the second bracket), combine like terms, THEN substitute.",
                   f"= {a * b}x² − {a * c + d}x + {d * e}; at x = {t} this is {val}.", self.SRC)


class Grade8Geometry(Topic):
    grade, key = 8, "geometry"
    title = "Understanding Quadrilaterals"
    context = ("Exterior angles of a polygon sum to 360°; regular polygons; properties of parallelogram "
               "(opposite sides/angles equal, adjacent angles supplementary, diagonals bisect), rhombus "
               "(perpendicular diagonals), rectangle (equal diagonals), square, kite, trapezium.")
    SRC = "Class 8 · Understanding Quadrilaterals"

    def easy(self):
        if random.random() < .5:
            n = random.choice([3, 4, 5, 6, 8, 9, 10, 12, 15, 18, 20, 24])
            e = 360 // n
            return mcq(f"What is the measure of each exterior angle of a regular polygon with {n} sides?", f"{e}°",
                       [f"{180 - e}°", f"{180 // n}°", f"{e * 2}°", f"{e + 10}°"],
                       "The exterior angles of any polygon add up to 360°. A regular polygon has equal ones.",
                       f"360° ÷ {n} = {e}°.", self.SRC)
        t = random.choice([x for x in range(40, 141, 5) if x != 90])
        return mcq(f"One angle of a parallelogram measures {t}°. What is the measure of an adjacent angle?", f"{180 - t}°",
                   [f"{t}°", f"{360 - t}°", f"{abs(90 - t)}°", f"{180 + t}°"],
                   "Adjacent angles of a parallelogram are supplementary.", f"180° − {t}° = {180 - t}°.", self.SRC)

    def medium(self):
        if random.random() < .5:
            e = random.choice([10, 12, 15, 18, 20, 24, 30, 36, 40, 45, 60, 72])
            n = 360 // e
            return mcq(f"How many sides does a regular polygon have if each interior angle is {180 - e}°?", n,
                       [n + 2, n - 2, n * 2, 180 // e + 1],
                       "Exterior angle = 180° − interior angle. Then number of sides = 360° ÷ exterior angle.",
                       f"Exterior = {e}°, so n = 360 ÷ {e} = {n}.", self.SRC)
        m, n = random.choice([(2, 1), (3, 1), (3, 2), (4, 1), (5, 1), (7, 5), (7, 2), (5, 4)])
        big = 180 * m // (m + n)
        return mcq(f"Two adjacent angles of a parallelogram are in the ratio {m} : {n}. Find the larger angle.", f"{big}°",
                   [f"{180 - big}°", f"{big + 10}°", f"{360 * m // (m + n)}°", "90°"],
                   "Adjacent angles are supplementary, so the two parts of the ratio share 180°.",
                   f"{m}k + {n}k = 180°, so k = {180 // (m + n)}° and the larger angle is {big}°.", self.SRC)

    def hard(self):
        if random.random() < .5:
            x0 = random.randint(2, 9)
            while True:
                a, c = random.sample(range(1, 6), 2)
                b = random.randint(1, 9)
                d = b + (a - c) * x0
                if d >= 1:
                    break
            diag = 2 * (a * x0 + b)
            return mcq(f"RENT is a rectangle whose diagonals meet at O. OR = {poly([(a, 'x'), (b, '')])} and "
                       f"OT = {poly([(c, 'x'), (d, '')])} (cm). Find the length of diagonal RN.", f"{diag} cm",
                       [f"{diag // 2} cm", f"{x0 * 2} cm", f"{diag + 2} cm", f"{x0} cm"],
                       "Diagonals of a rectangle are equal and bisect each other, so OR = OT. Solve for x first.",
                       f"x = {x0}, OR = {a * x0 + b}, diagonal = 2 × OR = {diag} cm.", self.SRC)
        p, q, h = random.choice([(3, 4, 5), (5, 12, 13), (8, 15, 17), (6, 8, 10)])
        k = random.randint(1, 2)
        return mcq(f"The diagonals of a rhombus are {2 * p * k} cm and {2 * q * k} cm. Find its perimeter.", f"{4 * h * k} cm",
                   [f"{2 * h * k} cm", f"{2 * (p + q) * k} cm", f"{4 * (p + q) * k} cm", f"{h * k} cm"],
                   "Diagonals of a rhombus bisect each other at 90°. Use Pythagoras on one small triangle to get a side.",
                   f"Half-diagonals {p * k} and {q * k} give side {h * k} cm; perimeter = 4 × {h * k}.", self.SRC)


# ───────────────────────── GRADE 9 ─────────────────────────
class Grade9Algebra(Topic):
    grade, key = 9, "algebra"
    title = "Exploring Algebraic Identities"
    context = ("(a+b)², (a−b)², (a+b+c)², a²−b², (x+a)(x+b), (a±b)³, x³±y³, x³+y³+z³−3xyz identities; factorising "
               "quadratics by splitting the middle term; using identities for quick calculation; simplifying rational expressions.")
    SRC = "Class 9 · Exploring Algebraic Identities"

    def easy(self):
        n = random.choice([i for i in range(21, 100) if i % 10])
        t, u = n // 10, n % 10
        if u <= 4:
            a, b, sign = t * 10, u, "+"
            wrong0 = a * a + b * b
        else:
            a, b, sign = (t + 1) * 10, 10 - u, "−"
            wrong0 = a * a + b * b
        return mcq(f"Using an identity, find {n}².", n * n,
                   [wrong0, n * n + 10, n * n - 10, n * n + 20, n * n - 20],
                   f"Write {n} = {a} {sign} {b} and use (a {sign} b)² = a² {sign} 2ab + b².",
                   f"{a}² {sign} 2·{a}·{b} + {b}² = {n * n}.", self.SRC)

    def medium(self):
        if random.random() < .5:
            p, q = random.randint(2, 6), random.choice([-1, 1]) * random.randint(1, 5)
            ans = poly([(p * p, "x²"), (2 * p * q, "xy"), (q * q, "y²")])
            wrong = [poly([(p * p, "x²"), (p * q, "xy"), (q * q, "y²")]), poly([(p * p, "x²"), (-2 * p * q, "xy"), (q * q, "y²")]),
                     poly([(p * p, "x²"), (q * q, "y²")]), poly([(p, "x²"), (2 * p * q, "xy"), (q, "y²")])]
            return mcq(f"Expand ({poly([(p, 'x'), (q, 'y')])})².", ans, wrong,
                       "Use (a ± b)² = a² ± 2ab + b² with a = " + f"{p}x and b = {abs(q)}y.",
                       f"a² = {p * p}x², 2ab = {2 * p * q}xy, b² = {q * q}y².", self.SRC)
        a, b = random.choice([i for i in range(-8, 9) if i]), random.choice([i for i in range(-8, 9) if i])
        ans = f"(x {sg(a)})(x {sg(b)})"
        wrong = [f"(x {sg(-a)})(x {sg(-b)})", f"(x {sg(a)})(x {sg(-b)})", f"(x {sg(-a)})(x {sg(b)})", f"(x {sg(a + b)})(x {sg(a * b)})"]
        return mcq(f"Factorise: {poly([(1, 'x²'), (a + b, 'x'), (a * b, '')])}", ans, wrong,
                   "Find two numbers whose SUM is the coefficient of x and whose PRODUCT is the constant term.",
                   f"Sum = {a + b}, product = {a * b}: numbers are {a} and {b}.", self.SRC)

    def hard(self):
        r = random.random()
        if r < .34:
            x, y, z = random.sample(range(1, 7), 3)
            S, Q, P = x + y + z, x * x + y * y + z * z, x * y * z
            e2 = (S * S - Q) // 2
            return mcq(f"If x + y + z = {S}, x² + y² + z² = {Q} and xyz = {P}, find x³ + y³ + z³.", x ** 3 + y ** 3 + z ** 3,
                       [S * (Q - e2) - 3 * P, S * (Q + e2) + 3 * P, S * Q + 3 * P, S * (Q - e2)],
                       "x³+y³+z³ − 3xyz = (x+y+z)(x²+y²+z² − xy − yz − zx). Find xy+yz+zx from (x+y+z)² first.",
                       f"xy+yz+zx = {e2}; so sum of cubes = {S}({Q} − {e2}) + 3·{P} = {x ** 3 + y ** 3 + z ** 3}.", self.SRC)
        if r < .67:
            s = random.randint(3, 8)
            p = random.randint(1, s * s // 4)
            return mcq(f"If x + y = {s} and xy = {p}, find x³ + y³.", s ** 3 - 3 * p * s,
                       [s ** 3 + 3 * p * s, s ** 3 - 3 * p, s ** 3 - p * s, s ** 3],
                       "Cube (x + y) using (a+b)³ = a³ + 3a²b + 3ab² + b³ and rearrange.",
                       f"x³+y³ = (x+y)³ − 3xy(x+y) = {s ** 3} − {3 * p * s}.", self.SRC)
        k = random.randint(3, 9)
        return mcq(f"If x + 1/x = {k}, find x² + 1/x².", k * k - 2, [k * k, k * k + 2, 2 * k, k * k - 1],
                   "Square both sides of x + 1/x = k using (a+b)².", f"x² + 2 + 1/x² = {k * k}, so the answer is {k * k - 2}.", self.SRC)


class Grade9Geometry(Topic):
    grade, key = 9, "geometry"
    title = "Circles"
    context = ("Circle, radius, chord, diameter, symmetries; unique circle through 3 non-collinear points; equal chords subtend "
               "equal angles at the centre; perpendicular from centre bisects a chord; equal chords are equidistant from the "
               "centre; angle at centre = 2 × angle at the circumference; cyclic quadrilateral opposite angles sum to 180°.")
    SRC = "Class 9 · Circles"

    def easy(self):
        if random.random() < .5:
            r = random.randint(2, 15)
            return mcq(f"What is the length of the longest chord of a circle of radius {r} units?", 2 * r,
                       [r, 4 * r, r / 2, 2 * r + 1], "The longest chord passes through the centre.",
                       f"It is a diameter: 2 × {r} = {2 * r}.", self.SRC)
        t = random.choice(range(50, 131, 5))
        return mcq(f"ABCD is a cyclic quadrilateral with ∠A = {t}°. Find ∠C.", f"{180 - t}°",
                   [f"{t}°", f"{360 - t}°", f"{90 - t if t < 90 else t - 90}°", f"{180 + t}°"],
                   "Opposite angles of a cyclic quadrilateral are supplementary.", f"∠C = 180° − {t}° = {180 - t}°.", self.SRC)

    def medium(self):
        if random.random() < .5:
            t = random.choice([20, 25, 30, 35, 40, 45, 50, 55, 60, 70, 80])
            return mcq(f"An arc subtends an angle of {t}° at a point on the remaining part of the circle. "
                       f"What angle does it subtend at the centre?", f"{2 * t}°",
                       [f"{t}°", f"{t / 2:g}°", f"{180 - t}°", f"{90 - t}°"],
                       "The angle at the centre is a multiple of the angle at the circumference.", f"2 × {t}° = {2 * t}°.", self.SRC)
        a, b, r = random.choice(TRIPLES)
        h, d = random.choice([(a, b), (b, a)])
        return mcq(f"A chord of length {2 * h} cm is in a circle of radius {r} cm. How far is the chord from the centre?",
                   f"{d} cm", [f"{h} cm", f"{r - h} cm", f"{2 * d} cm", f"{r} cm"],
                   "The perpendicular from the centre bisects the chord. Then use the Baudhāyana–Pythagoras theorem.",
                   f"Half-chord {h}, radius {r}: distance = √({r}² − {h}²) = {d} cm.", self.SRC)

    def hard(self):
        r, h1, h2 = random.choice([(5, 3, 4), (13, 5, 12), (10, 6, 8), (25, 7, 24), (17, 8, 15), (13, 12, 5)])
        d1, d2 = math.isqrt(r * r - h1 * h1), math.isqrt(r * r - h2 * h2)
        same = random.random() < .5
        ans = abs(d1 - d2) if same else d1 + d2
        side = "on the same side of the centre" if same else "on opposite sides of the centre"
        return mcq(f"Two parallel chords of lengths {2 * h1} cm and {2 * h2} cm lie {side} of a circle of radius {r} cm. "
                   f"Find the distance between them.", f"{ans} cm",
                   [f"{d1 + d2 if same else abs(d1 - d2)} cm", f"{h1 + h2} cm", f"{ans + 1} cm", f"{2 * r - ans} cm"],
                   "Find each chord's distance from the centre separately, then ADD (opposite sides) or SUBTRACT (same side).",
                   f"Distances from centre: {d1} and {d2} → {ans} cm.", self.SRC)


# ───────────────────────── GRADE 10 ─────────────────────────
class Grade10Algebra(Topic):
    grade, key = 10, "algebra"
    title = "Pair of Linear Equations in Two Variables"
    context = ("Graphical method; consistent/inconsistent/dependent pairs via a1/a2, b1/b2, c1/c2; substitution and elimination "
               "methods; word problems (ages, digits, prices, fractions) reduced to two linear equations.")
    SRC = "Class 10 · Pair of Linear Equations in Two Variables"

    def easy(self):
        a1, b1, c1, k = random.randint(1, 6), random.randint(1, 6), random.randint(1, 9), random.randint(2, 4)
        kind = random.choice(["one", "none", "inf"])
        if kind == "one":
            while True:
                a2, b2 = random.randint(1, 6), random.randint(1, 6)
                if a1 * b2 != a2 * b1:
                    break
            c2 = random.randint(1, 9)
        elif kind == "none":
            a2, b2, c2 = k * a1, k * b1, k * c1 + random.randint(1, 5)
        else:
            a2, b2, c2 = k * a1, k * b1, k * c1
        ans = {"one": "Exactly one solution", "none": "No solution", "inf": "Infinitely many solutions"}[kind]
        return mcq(f"How many solutions does this pair have?\n{a1}x + {b1}y = {c1}\n{a2}x + {b2}y = {c2}", ans,
                   [v for v in ("Exactly one solution", "No solution", "Infinitely many solutions", "Exactly two solutions") if v != ans],
                   "Compare the ratios a₁/a₂, b₁/b₂ and c₁/c₂.",
                   f"a₁/a₂ = {a1}/{a2}, b₁/b₂ = {b1}/{b2}, c₁/c₂ = {c1}/{c2}.", self.SRC)

    def medium(self):
        if random.random() < .5:
            a, b = random.sample(range(2, 9), 2)
            p, q = random.sample(range(2, 10), 2)
            i1, i2 = random.choice([("pencil", "pen"), ("notebook", "pen"), ("eraser", "pencil")])
            t1, t2 = a * p + b * q, b * p + a * q
            return mcq(f"{a} {i1}s and {b} {i2}s cost ₹{t1}, whereas {b} {i1}s and {a} {i2}s cost ₹{t2}. "
                       f"What is the cost of one {i2}?", f"₹{q}", [f"₹{p}", f"₹{p + q}", f"₹{q + 1}", f"₹{max(q - 1, 1)}"],
                       "Add the two equations, then subtract them, to get x + y and x − y.",
                       f"One {i1} costs ₹{p} and one {i2} costs ₹{q}.", self.SRC)
        x, y = random.randint(2, 15), random.randint(1, 10)
        return mcq(f"The sum of two numbers is {x + y} and their difference is {x - y}. Find the larger number.", x,
                   [y, x + 1, x - 1, x + y], "Add the two equations to eliminate the second number.",
                   f"2x = {x + y} + {x - y} = {2 * x}, so x = {x}.", self.SRC)

    def hard(self):
        if random.random() < .6:
            while True:
                x0, y0 = random.randint(-4, 8), random.randint(-4, 8)
                a1, b1, a2, b2 = (random.choice([i for i in range(-5, 6) if i]) for _ in range(4))
                if a1 * b2 - a2 * b1 != 0:
                    break
            c1, c2 = a1 * x0 + b1 * y0, a2 * x0 + b2 * y0
            var, val, other = random.choice([("x", x0, y0), ("y", y0, x0)])
            return mcq(f"Solve by elimination:\n{poly([(a1, 'x'), (b1, 'y')])} = {c1}\n{poly([(a2, 'x'), (b2, 'y')])} = {c2}\nFind the value of {var}.",
                       val, [other, -val, val + 1, val - 1],
                       "Multiply the equations by suitable numbers so one variable has equal coefficients, then subtract/add.",
                       f"The solution is x = {x0}, y = {y0}.", self.SRC)
        while True:
            x, y = random.randint(1, 9), random.randint(0, 8)
            if x > y:
                break
        s, k = x + y, x - y
        return mcq(f"The sum of the digits of a two-digit number is {s}. The number exceeds the number obtained by reversing its digits by {9 * k}. Find the number.",
                   10 * x + y, [10 * y + x, s, 10 * x, 10 * x + y + 9],
                   "Let the digits be x and y. Then (10x + y) − (10y + x) = 9(x − y).",
                   f"x + y = {s} and x − y = {k} give x = {x}, y = {y}.", self.SRC)


class Grade10Geometry(Topic):
    grade, key = 10, "geometry"
    title = "Coordinate Geometry"
    context = ("Distance formula √((x2−x1)²+(y2−y1)²); collinearity and types of triangles/quadrilaterals via distances; "
               "section formula ((m1x2+m2x1)/(m1+m2), (m1y2+m2y1)/(m1+m2)); mid-point formula; points of trisection; "
               "ratio in which an axis divides a segment.")
    SRC = "Class 10 · Coordinate Geometry"

    def easy(self):
        a, b, h = random.choice(TRIPLES)
        k = 1
        dx, dy = random.choice([-1, 1]) * a, random.choice([-1, 1]) * b
        if random.random() < .5:
            dx, dy = dy, dx
        x1, y1 = random.randint(-5, 5), random.randint(-5, 5)
        return mcq(f"Find the distance between P{pt(x1, y1)} and Q{pt(x1 + dx, y1 + dy)}.", f"{h} units",
                   [f"{abs(dx) + abs(dy)} units", f"{h + 1} units", f"{h - 1} units", f"{abs(dx * dy)} units"],
                   "Use the distance formula: √((x₂ − x₁)² + (y₂ − y₁)²).",
                   f"√({dx}² + {dy}²) = √{dx * dx + dy * dy} = {h}.", self.SRC)

    def medium(self):
        x1, y1 = random.randint(-8, 8), random.randint(-8, 8)
        x2, y2 = x1 + 2 * random.randint(-5, 5), y1 + 2 * random.randint(-5, 5)
        if random.random() < .5:
            mx, my = (x1 + x2) // 2, (y1 + y2) // 2
            return mcq(f"Find the mid-point of the segment joining A{pt(x1, y1)} and B{pt(x2, y2)}.", pt(mx, my),
                       [pt(x2 - x1, y2 - y1), pt(mx, -my), pt(-mx, my), pt(mx + 1, my - 1)],
                       "Mid-point = ((x₁ + x₂)/2, (y₁ + y₂)/2).", f"(({x1}+{x2})/2, ({y1}+{y2})/2) = {pt(mx, my)}.", self.SRC)
        cx, cy = random.randint(-4, 4), random.randint(-4, 4)
        ex, ey = 2 * cx - x1, 2 * cy - y1
        return mcq(f"AB is a diameter of a circle with centre {pt(cx, cy)}. If A is {pt(x1, y1)}, find B.", pt(ex, ey),
                   [pt(cx + x1, cy + y1), pt(cx - x1, cy - y1), pt(-x1, -y1), pt(ex + 1, ey)],
                   "The centre is the mid-point of the diameter AB.", f"B = (2·{cx} − {x1}, 2·{cy} − {y1}) = {pt(ex, ey)}.", self.SRC)

    def hard(self):
        if random.random() < .6:
            m, n = random.choice([(1, 2), (2, 1), (1, 3), (3, 1), (2, 3), (3, 2)])
            x1, y1 = random.randint(-6, 6), random.randint(-6, 6)
            dx, dy = random.choice([-3, -2, -1, 1, 2, 3]), random.choice([-3, -2, -1, 1, 2, 3])
            B = (x1 + (m + n) * dx, y1 + (m + n) * dy)
            P = (x1 + m * dx, y1 + m * dy)
            wrong = [pt(x1 + n * dx, y1 + n * dy), pt((x1 + B[0]) / 2, (y1 + B[1]) / 2), pt(*B), pt(P[0] + 1, P[1] - 1)]
            return mcq(f"Find the point P that divides the line segment joining A{pt(x1, y1)} and B{pt(*B)} internally in the ratio {m} : {n}.",
                       pt(*P), wrong, "Section formula: ((m₁x₂ + m₂x₁)/(m₁+m₂), (m₁y₂ + m₂y₁)/(m₁+m₂)). Be careful which ratio part goes with which point.",
                       f"x = ({m}·{B[0]} + {n}·{x1})/{m + n}, y = ({m}·{B[1]} + {n}·{y1})/{m + n} → {pt(*P)}.", self.SRC)
        y1, y2 = random.randint(1, 8), random.randint(-8, -1)
        x1, x2 = random.randint(-6, 6), random.randint(-6, 6)
        a, b = y1, -y2
        g = math.gcd(a, b)
        a, b = a // g, b // g
        return mcq(f"In what ratio does the x-axis divide the line segment joining A{pt(x1, y1)} and B{pt(x2, y2)}?", f"{a} : {b}",
                   [f"{b} : {a}", f"{a} : {a + b}", f"{a + b} : {b}", f"{a + 1} : {b}"],
                   "On the x-axis, y = 0. Put k : 1 in the section formula for y and solve.",
                   f"0 = (k·{y2} + {y1})/(k + 1) gives k = {y1}/{-y2} = {a}/{b}.", self.SRC)


# ───────────────────────── registry ─────────────────────────
GRADES = {
    8: Grade(8, Grade8Algebra(), Grade8Geometry()),
    9: Grade(9, Grade9Algebra(), Grade9Geometry()),
    10: Grade(10, Grade10Algebra(), Grade10Geometry()),
}
