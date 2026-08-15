"""
generate_report.py — Generates the CSE 355 project submission PDF.
Run:  python generate_report.py
Output: CSE355_Project_Report.pdf  (same directory)
"""

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, HRFlowable, PageBreak, Table, TableStyle
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY

# ── output path ───────────────────────────────────────────────────────────────
OUTPUT = "CSE355_Project_Report.pdf"

# ── colour palette (matches the app's dark aesthetic, lightened for print) ───
ACCENT   = colors.HexColor("#1a6fa8")   # deep blue
DIM      = colors.HexColor("#555555")
DARK     = colors.HexColor("#1a1a2e")
RULE_CLR = colors.HexColor("#cccccc")

# ── document ──────────────────────────────────────────────────────────────────
doc = SimpleDocTemplate(
    OUTPUT,
    pagesize=letter,
    leftMargin=0.85 * inch,
    rightMargin=0.85 * inch,
    topMargin=0.85 * inch,
    bottomMargin=0.85 * inch,
)

styles = getSampleStyleSheet()

# custom styles
H1 = ParagraphStyle("H1", parent=styles["Normal"],
                    fontSize=20, textColor=ACCENT, spaceAfter=4,
                    fontName="Helvetica-Bold")
H2 = ParagraphStyle("H2", parent=styles["Normal"],
                    fontSize=13, textColor=ACCENT, spaceBefore=14, spaceAfter=4,
                    fontName="Helvetica-Bold")
H3 = ParagraphStyle("H3", parent=styles["Normal"],
                    fontSize=11, textColor=DARK, spaceBefore=8, spaceAfter=2,
                    fontName="Helvetica-Bold")
BODY = ParagraphStyle("BODY", parent=styles["Normal"],
                      fontSize=10, leading=15, spaceAfter=6,
                      alignment=TA_JUSTIFY, fontName="Helvetica")
BODY_SMALL = ParagraphStyle("BODY_SMALL", parent=BODY, fontSize=9, leading=13)
META = ParagraphStyle("META", parent=styles["Normal"],
                      fontSize=9, textColor=DIM, spaceAfter=2,
                      fontName="Helvetica")
VIDEO_BOX = ParagraphStyle("VIDEO_BOX", parent=styles["Normal"],
                            fontSize=10, leading=14, spaceAfter=4,
                            fontName="Helvetica-Bold", textColor=ACCENT)
BULLET = ParagraphStyle("BULLET", parent=BODY,
                         leftIndent=18, bulletIndent=6, spaceAfter=3)

def rule():
    return HRFlowable(width="100%", thickness=0.5, color=RULE_CLR, spaceAfter=8, spaceBefore=4)

def sp(h=6):
    return Spacer(1, h)

def bullet(text):
    return Paragraph(f"•  {text}", BULLET)

# ══════════════════════════════════════════════════════════════════════════════
# PAGE 1
# ══════════════════════════════════════════════════════════════════════════════
story = []

# Header
story.append(Paragraph("CSE 355 — Theoretical Computer Science", META))
story.append(Paragraph("Project Report", META))
story.append(sp(2))
story.append(Paragraph("Conway's Game of Life &amp; SIR Epidemic Simulator", H1))
story.append(rule())

# ── Section 1: What did you try to do ────────────────────────────────────────
story.append(Paragraph("1.  What Did You Try to Do?", H2))
story.append(Paragraph(
    "The goal of this project was to build an interactive, visually rich implementation "
    "of <b>Conway's Game of Life</b> that demonstrates core concepts from CSE 355, and then "
    "extend it with a second simulation mode — a <b>stochastic SIR epidemic model</b> — to "
    "contrast deterministic and probabilistic cellular automata.",
    BODY))

story.append(Paragraph("Conway's Game of Life (GoL) Mode", H3))
story.append(bullet("Implement a synchronous, deterministic CA on a rectangular grid using "
                    "Moore neighbourhood (8 neighbours) with configurable <b>B/S rule notation</b> "
                    "(e.g. B3/S23 for standard Life)."))
story.append(bullet("Support both <b>square</b> and <b>hexagonal</b> (pointy-top odd-r offset) "
                    "topologies with seamless runtime switching."))
story.append(bullet("Provide three colour modes: <i>binary</i>, <i>highlight</i> (born/dying flash), "
                    "and <i>heatmap</i> (cell age gradient)."))
story.append(bullet("Include a <b>pattern library</b> (gliders, oscillators, spaceships, "
                    "Turing machine tape, R-pentomino, and more) with point-and-click insertion."))
story.append(bullet("Add an <b>easter egg</b> activated by typing L-I-F-E, displaying sepia "
                    "portrait overlays rendered cell-by-cell from image files."))

story.append(Paragraph("SIR Epidemic Simulation Mode", H3))
story.append(bullet("Implement a <b>stochastic cellular automaton</b> with three states: "
                    "Susceptible (S), Infected (I), and Recovered (R)."))
story.append(bullet("Use the <b>independent-contact (binomial) infection model</b>: "
                    "P(S&rarr;I) = 1 &minus; (1&minus;&beta;)<super>k</super> where k is the "
                    "number of infected Moore neighbours."))
story.append(bullet("Use <b>geometric recovery</b>: P(I&rarr;R) = &gamma; per generation, "
                    "giving a memoryless mean infectious period of 1/&gamma; generations."))
story.append(bullet("Display a real-time <b>S/I/R population dynamics chart</b> and a "
                    "theory overlay explaining the ODE mean-field limit, Monte Carlo method, "
                    "and the basic reproduction number R<sub>0</sub> = &beta; &middot; (1/&gamma;) &middot; 8."))
story.append(bullet("Support interactive <b>vaccinate mode</b> (click/drag to make cells immune) "
                    "and live adjustment of &beta; and &gamma; via sliders."))

# ── Section 2: What was the result ───────────────────────────────────────────
story.append(Paragraph("2.  What Was the Result?", H2))
story.append(Paragraph(
    "Both simulation modes are fully functional and run in real time at up to 60 "
    "generations per second in a resizable Pygame window.",
    BODY))

story.append(Paragraph("GoL Mode Results", H3))
story.append(bullet("Standard Life (B3/S23) and all preset rules (HighLife, Day &amp; Night, "
                    "Seeds, Maze, etc.) behave correctly on both square and hex grids."))
story.append(bullet("Patterns including Gosper Glider Gun, LWSS, and pulsar insert and evolve "
                    "correctly; the gun produces an infinite glider stream as expected."))
story.append(bullet("Toroidal and finite boundary modes both work; topology switching "
                    "preserves the current cell state across transitions."))
story.append(bullet("Heatmap mode visually distinguishes recently-born cells (blue) from "
                    "long-lived cells (gold), making stable still lifes immediately identifiable."))

story.append(Paragraph("SIR Mode Results", H3))
story.append(bullet("The simulation correctly produces the classic epidemic curve: S decreases "
                    "monotonically, I peaks then falls, R rises to a final plateau."))
story.append(bullet("Setting R<sub>0</sub> &lt; 1 (low &beta; or high &gamma;) causes the "
                    "infection to fade immediately; R<sub>0</sub> &gt;&gt; 1 causes rapid "
                    "explosive spread across the grid."))
story.append(bullet("Vaccinate mode creates visible immune corridors that block wave propagation, "
                    "demonstrating herd-immunity dynamics spatially."))
story.append(bullet("For large grids the aggregate S/I/R fractions visibly converge toward the "
                    "mean-field ODE solution, consistent with the Law of Large Numbers."))

# ══════════════════════════════════════════════════════════════════════════════
# PAGE 2
# ══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())

story.append(Paragraph("CSE 355 — Theoretical Computer Science", META))
story.append(Paragraph("Project Report  (continued)", META))
story.append(sp(2))
story.append(Paragraph("Conway's Game of Life &amp; SIR Epidemic Simulator", H1))
story.append(rule())

# ── Section 3: What did you learn ────────────────────────────────────────────
story.append(Paragraph("3.  What Did You Learn in the Process?", H2))

story.append(Paragraph("Deterministic vs. Stochastic Cellular Automata", H3))
story.append(Paragraph(
    "Conway's Life is a <b>deterministic CA</b>: identical initial configurations produce "
    "identical trajectories with no variability. The SIR model is a <b>stochastic CA</b>: "
    "each cell's transition is a Bernoulli trial, so two runs from the same seed diverge "
    "immediately. Building both side-by-side made the distinction concrete rather than "
    "abstract.",
    BODY))

story.append(Paragraph("Turing Completeness of Conway's Life", H3))
story.append(Paragraph(
    "Studying patterns like the Gosper Glider Gun (which produces an infinite stream of "
    "gliders) gave an intuition for how information can be encoded and propagated in a CA. "
    "Conway's Life has been proven Turing complete — gliders act as signals, collisions "
    "implement logic gates, and counters/memory can be built from stable patterns. This "
    "connects directly to the undecidability results covered in CSE 355: the halting "
    "problem for Life patterns is undecidable.",
    BODY))

story.append(Paragraph("Monte Carlo Simulation and the Law of Large Numbers", H3))
story.append(Paragraph(
    "Each SIR generation is a Monte Carlo sweep of independent Bernoulli trials. For small "
    "grids, individual runs vary wildly; for large grids (100x65 = 6,500 cells), the "
    "aggregate fractions converge reliably to the mean-field ODE. Witnessing this empirically "
    "in the real-time chart illustrated why Monte Carlo methods work: the LLN guarantees "
    "that sample averages converge to expectations as N grows.",
    BODY))

story.append(Paragraph("Epidemic Threshold and R₀", H3))
story.append(Paragraph(
    "The basic reproduction number R<sub>0</sub> = &beta; &middot; (1/&gamma;) &middot; 8 "
    "is a sharp threshold: epidemic grows if R<sub>0</sub> &gt; 1, fades if R<sub>0</sub> &lt; 1. "
    "Experimenting with the sliders made this threshold tangible — a small reduction in "
    "&beta; or increase in &gamma; can flip the simulation from explosive spread to rapid "
    "extinction. Vaccinate mode showed spatially how herd immunity works: even partial "
    "coverage can fragment the susceptible population enough to stop the wave.",
    BODY))

story.append(Paragraph("Software Engineering Lessons", H3))
story.append(bullet("Separating simulation logic (grid.py, sir_grid.py) from rendering "
                    "(renderer.py) and UI (ui_components.py) kept the codebase manageable "
                    "and made it easy to add the SIR mode without touching the GoL code."))
story.append(bullet("NumPy vectorization (fancy indexing, scipy.ndimage.convolve) made the "
                    "SIR step fast enough for real-time simulation at 100x65 cells without "
                    "any Python-level loops."))
story.append(bullet("Event-driven UI in Pygame requires careful attention to the order of "
                    "event consumption — a small bug (MOUSEBUTTONUP not forwarded to buttons) "
                    "caused all SIR buttons to silently ignore clicks, which was subtle to diagnose."))

story.append(sp(10))
story.append(rule())

# ── Video link box ────────────────────────────────────────────────────────────
story.append(Paragraph("Project Demo Video", H2))
story.append(Paragraph(
    "A 2&ndash;5 minute video demonstrating the application — including GoL patterns and rules, "
    "the Turing machine pattern, SIR epidemic simulation, and the easter egg — is available at "
    "the link below:",
    BODY))

# video link table — acts as a highlighted box
video_table = Table(
    [["Video Link: [INSERT YOUR VIDEO URL HERE]"]],
    colWidths=[doc.width],
)
video_table.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#e8f4fd")),
    ("TEXTCOLOR",  (0, 0), (-1, -1), ACCENT),
    ("FONTNAME",   (0, 0), (-1, -1), "Helvetica-Bold"),
    ("FONTSIZE",   (0, 0), (-1, -1), 11),
    ("ALIGN",      (0, 0), (-1, -1), "CENTER"),
    ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
    ("ROWHEIGHT",  (0, 0), (-1, -1), 32),
    ("BOX",        (0, 0), (-1, -1), 1.5, ACCENT),
    ("ROUNDEDCORNERS", [6, 6, 6, 6]),
]))
story.append(sp(4))
story.append(video_table)
story.append(sp(8))

story.append(Paragraph(
    "The video covers: (1) basic GoL simulation with multiple rules and topologies, "
    "(2) inserting patterns from the library (glider gun, LWSS, Turing machine tape), "
    "(3) switching to the SIR epidemic mode and demonstrating the epidemic curve with "
    "different R<sub>0</sub> values, (4) vaccinate mode showing herd immunity corridors, "
    "and (5) the easter egg sequence.",
    BODY_SMALL))

# ── build ──────────────────────────────────────────────────────────────────────
doc.build(story)
print(f"PDF written to: {OUTPUT}")
