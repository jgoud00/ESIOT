"""Build the paper draft. Numbers come from results/, so rerun after any new test. Run: python paper/build_paper.py"""
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).resolve().parent
RES = HERE.parent / "results"
T = pd.read_csv(RES / "dynamic_test.csv", index_col="method")
S = pd.read_csv(RES / "dynamic_stress.csv", index_col="method")
H = pd.read_csv(RES / "hypotheses.csv", index_col="id")
D = pd.read_csv(RES / "exact_runs.csv")
F = pd.read_csv(RES / "first_trip_summary.csv", index_col=["case", "method"])
G = pd.read_csv(RES / "first_trip_paired.csv", index_col=["endpoint", "id"])
L = pd.read_csv(RES / "limits.csv", index_col="method").limit  # full precision
dry = D[D.case.isin(["dry", "dry start"])]
healthy = D[D.case == "healthy"]
low = healthy[healthy.set_flow <= 150]
heavy = dry[dry.dry_load > .45]
pct = lambda x: f"{x + 1e-9:.1f}%"  # so an exact half such as 0.55 rounds up
false = lambda m: pct(T.false_trip_pct[m])
missed = lambda m: pct(T.missed_dry_pct[m])
shut = lambda m: pct(T.tripped_valve_shut_pct[m])
mid, starts = F.loc["dry"], F.loc["dry start"]
early = lambda m: pct(mid.early[m] / mid.runs[m] * 100)
diff = lambda endpoint, h: "{:.1f} points (98.3% interval {:.1f} to {:.1f})".format(*-G.loc[(endpoint, h), ["diff_points", "hi", "lo"]])
EARLY = "early stops before water loss"
# The prose states these as facts, so stop if a new run contradicts them
assert (T.missed_dry_pct < 5).all() and T.false_trip_pct["fixed power"] == 0
assert mid.early[["fixed power", "adjusted power"]].sum() == 0
assert H.lo["H1"] > .5 and H.lo["H6"] > .5 and H.lo["H7"] > .5

doc = Document()
base = doc.styles["Normal"]
base.font.name, base.font.size = "Times New Roman", Pt(10)
base.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
base.paragraph_format.space_after = Pt(4)
for level, size in ((1, 10), (2, 10)):
    s = doc.styles[f"Heading {level}"]
    s.font.name, s.font.size, s.font.bold, s.font.italic = "Times New Roman", Pt(size), level == 1, level == 2
    s.font.color.rgb = RGBColor(0, 0, 0)
    for theme in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):  # theme fonts override the name
        s.element.rPr.rFonts.attrib.pop(qn(f"w:{theme}"), None)
    s.paragraph_format.space_before, s.paragraph_format.space_after = Pt(8), Pt(3)
    s.paragraph_format.keep_with_next = True


def layout(section, columns):
    section.page_width, section.page_height = Inches(8.27), Inches(11.69)
    section.left_margin = section.right_margin = Inches(.65)
    section.top_margin, section.bottom_margin = Inches(.75), Inches(.9)
    cols = section._sectPr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols")
        section._sectPr.append(cols)
    cols.set(qn("w:num"), str(columns))
    cols.set(qn("w:space"), "290")


def para(text, size=None, align=WD_ALIGN_PARAGRAPH.JUSTIFY, bold=False, italic=False, keep=False):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold, r.italic = bold, italic
    if size:
        r.font.size = Pt(size)
    p.alignment = align
    p.paragraph_format.keep_with_next = keep
    return p


def figure(name, caption, alt):
    p = doc.add_paragraph()
    p.alignment, p.paragraph_format.keep_with_next = WD_ALIGN_PARAGRAPH.CENTER, True
    p.add_run().add_picture(str(HERE / name), width=Inches(3.35))
    p._p.xpath(".//wp:docPr")[0].set("descr", alt)
    para(caption, 8)


def table(rows, widths, caption):
    para(caption, 8, WD_ALIGN_PARAGRAPH.CENTER, keep=True)
    t = doc.add_table(len(rows), len(rows[0]), style="Table Grid")
    t.autofit = False
    for i, row in enumerate(rows):
        for j, text in enumerate(row):
            c = t.cell(i, j)
            c.width = Inches(widths[j])
            p = c.paragraphs[0]
            p.paragraph_format.space_after, p.paragraph_format.keep_with_next = Pt(0), i < len(rows) - 1
            r = p.add_run(text)
            r.font.size, r.bold = Pt(8), i == 0
            if j:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    head = t.rows[0]._tr.get_or_add_trPr()
    flag = OxmlElement("w:tblHeader")
    flag.set(qn("w:val"), "true")
    head.append(flag)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


layout(doc.sections[0], 1)
C = WD_ALIGN_PARAGRAPH.CENTER
title = "Current, Power Factor or Active Power? Dry-Run Detection in a Farm Pump under Unstable Voltage: A Simulation Study"
doc.core_properties.title, doc.core_properties.author = title, ""
p = para(title, 20, C)
p.paragraph_format.space_after = Pt(8)
para("[Author names]\n[Department, college, city]\n[Email]", 10, C)
layout(doc.add_section(WD_SECTION.CONTINUOUS), 2)

p = para("Abstract—", 9, bold=True)
r = p.add_run(
    "A pump that runs without water can be badly damaged. Low-cost controllers often watch motor current, but current also "
    "changes with supply voltage and water flow. This paper compares three signals from the same current and voltage sensors: current, "
    "power factor and active power, each with a fixed and a voltage-adjusted reference. A time-based model of a 2.2 kW centrifugal farm "
    "pump was built from manufacturer data, with unpublished values varied at random. Limits were fixed on 200 virtual pumps and tested "
    f"on 400 others over 9,600 runs with voltage set from 0.80 to 1.15 per unit. All methods detected more than 95% of dry runs. False trips "
    f"occurred in {false('fixed current')} of healthy runs with fixed current, {false('adjusted current')} with voltage-adjusted current, "
    f"{false('adjusted power factor')} with voltage-adjusted power factor and in none of 4,000 with active power. A later analysis of the first trip only found that "
    f"fixed and voltage-adjusted current stopped the pump before the water was lost in {early('fixed current')} and {early('adjusted current')} of mid-run cases; power never did. "
    "Adjusting power for voltage gave no useful gain. The results are from simulation only, and the power limit depends on the assumed dry-running load.")
r.font.size, r.bold = Pt(9), True
p = para("Keywords—", 9, bold=True, italic=True)
r = p.add_run("centrifugal pump, dry running, induction motor, active power, voltage variation, irrigation")
r.font.size, r.italic = Pt(9), True

doc.add_heading("I. Introduction", 1)
para("Small irrigation pumps often run unattended on weak rural supplies. If the water source fails, the pump runs dry and its seal can "
     "overheat. Flow and level sensors detect this directly [1], [2], but they add plumbing and can foul. Motor current and voltage are easier to "
     "measure, and low-cost pump controllers already use them for protection [3].")
para("Current alone is ambiguous. It falls when the pump runs dry, but also when water flow is low, and it changes with voltage. A fixed current "
     "limit can therefore stop a healthy pump. Two remedies are possible: adjust the expected current for voltage, or use a signal that depends "
     "more directly on load.")
para("Neither remedy is new. Active-power dry-run protection is sold commercially [4], and voltage-compensated power-factor protection was "
     "patented in 1987 [5]. What we did not find in a limited search is a measurement of how these signals compare on one pump "
     "while voltage and water flow both change. This paper provides that comparison in simulation, and shows where each signal fails.")

doc.add_heading("II. Related Work", 1)
para("Reichl and Neumann [4] tested active-power protection on four centrifugal pumps and set the trip level from the power at minimum flow. "
     "They did not report a voltage sweep or a comparison with current. Rahmawan et al. [6] measured a 125 W household pump: when it ran dry, "
     "current fell by 42% and active power by 60%. Every method they tried scored 100% on 12 test samples, and voltage was not recorded.")
para("A 1987 patent [5] tabulates power factor for five motors at three voltages and shows why an uncompensated power-factor limit trips "
     "falsely. A later patent [7] reports power falling from about 750 W to 460 W when a grinder pump ran dry, while current changed by only about 3%. "
     "Tsvetkov [8] used an active-power reference with voting on an irrigation station. Kini et al. [9] studied how voltage variation and unbalance affect "
     "centrifugal pumps. For motors in general, Sinthusonthishat [10] measured a 3.7 kW motor and found that average input power "
     "estimated load best under every voltage condition tested.")

doc.add_heading("III. Method", 1)
doc.add_heading("A. Pump and Motor Model", 2)
para("The reference is the Pedrollo F 32/160B: 2.2 kW, 400 V, 50 Hz, 4.9 A and 2900 rpm [11]. Its published head and shaft-power curves are scaled "
     "with speed by the affinity laws. The motor is a two-axis induction-motor model with stator and rotor flux as states, a saturating "
     "magnetising branch, and iron and friction losses. Shaft speed and pipe flow are the other states. The pipe has static head, friction, water "
     "inertia and a check valve. Equations are solved with a fourth-order Runge–Kutta method at 0.5 ms.")
para("The manufacturer does not publish the motor's internal values or its load when dry. These were drawn at random within assumed ranges: stator "
     "resistance 1.5–4 Ω, leakage reactance 2–6 Ω per side, inertia 0.004–0.012 kg·m², and dry shaft load 10–50% of normal. Rotor resistance and "
     "magnetising reactance were then solved so that every virtual motor meets the nameplate current and output. During water loss, head and "
     "shaft load move from their wet to their dry values over 0.2–3 s. This is a simplification of real loss of prime.")

doc.add_heading("B. Model Checks", 2)
para("The time-based model settled to a separate steady-state solution within 0.4%. Reducing the time step by four changed no window after the first second by more than 0.2% of "
     "rating, and none within it by more than 0.5%. The same motor equations were given the published parameters of a 3.7 kW research motor [12] and compared with its measured no-load test "
     "(Fig. 1). From 0.85 to 1.09 per unit, the largest error was 6.0% in current and 4.1% in power. Those parameters came partly from the same test, so this "
     "checks the equations, not the pump. The measurement also shows the main difficulty: the unloaded motor's current rose by 71% over this range.")
figure("fig1_motor_check.png", "Fig. 1. No-load test of a 3.7 kW motor at 50 Hz: measured data from [12] and this paper's motor equations.",
       "Two charts of current and power against voltage; model lines follow the measured points")

doc.add_heading("C. Detection Methods", 2)
para("Each signal is averaged over 0.2 s and divided by that pump's own healthy value at 300 L/min. A fixed reference uses the value at rated voltage. An "
     "adjusted reference uses a quadratic curve learned at four voltages. A method trips when the ratio stays at or below its limit for 1 s. No method may trip in the "
     "first 2 s after starting. One limit per method serves all pumps.")

doc.add_heading("D. Test Design", 2)
para("Limits were chosen on 200 calibration pumps to catch 97.5% of dry runs. The rules, limits and hypotheses were then saved in version control before 400 "
     "new pumps were simulated. An earlier steady-state test and the calibration pumps had already favoured power, so the test confirms a known trend and is not a blind discovery.")
para("Each test pump had 24 runs of 14 s: ten healthy, five losing water while running, three started dry, three partly blocked and three with the valve almost "
     "shut. Flow varied from 100 to 380 L/min and voltage from 0.80 to 1.15 per unit, with one step change, slow swings and a short dip in half the runs. "
     "Supply frequency, winding temperature, sensor drift (1%), phase error (1°) and noise (0.5%) also varied. Confidence intervals resample whole pumps.")
para("Two scorings are reported. The frozen scoring counts a mid-run dry run as detected if a trip condition is met using only windows after water loss begins. It ignores earlier trips. "
     "A real controller stops at its first trip, so a second scoring was added after the frozen results were known. It takes the first trip in each run without using the time of water loss, and "
     "then labels it as before water loss, using evidence from both sides of it, or after it. Limits and runs are the same.")

doc.add_heading("IV. Results", 1)
rows = [["Method", "Limit", "False trips", "Missed dry runs", "Delay (median)"]]
for m in T.index:
    rows.append([m.capitalize(), f"{L[m]:.3f}", f"{T.false_trip_pct[m]:.1f}%", f"{T.missed_dry_pct[m]:.1f}%", f"{T.delay_median_s[m]:.1f} s"])
table(rows, [1.2, .45, .5, .6, .65], "TABLE I. Frozen scoring on 400 test pumps (4,000 healthy and 3,200 dry runs)")
para(f"Table I gives the main result. All methods missed fewer than 3% of dry runs, so their false trips can be compared. Adjusting current for voltage cut "
     f"false trips by {H.reduction['H1']:.0%} (98.3% interval {H.lo['H1']:.0%}–{H.hi['H1']:.0%}), but {false('adjusted current')} of healthy runs were still "
     f"stopped. In absolute terms the cut was {diff('false trips', 'H1')}. Fixed power had {diff('false trips', 'H6')} fewer false trips than adjusted current and "
     f"{diff('false trips', 'H7')} fewer than adjusted power factor. Active power stopped none of the 400 pumps in ten healthy runs each. The upper 95% limit is therefore about 0.75% of pumps under the simulated conditions, not zero.")
rows = [["Method", "Before loss", "Both sides", "After loss", "No trip"]]
for m in T.index:
    rows.append([m.capitalize()] + [pct(mid[c][m] / mid.runs[m] * 100) for c in ("early", "spanning", "after", "none")])
table(rows, [1.2, .55, .55, .55, .5], "TABLE II. First trip in 2,000 mid-run dry runs (added after the frozen test)")
para(f"Table II shows what the frozen scoring hides. Fixed current stopped the pump while it still had water in {early('fixed current')} of mid-run cases and adjusted current in {early('adjusted current')}. "
     f"The frozen scoring still counted {mid.early_then_credited['adjusted current']} of the {mid.early['adjusted current']} early stops with adjusted current as detections. Adjusted power factor stopped early in {early('adjusted power factor')} and power in none. "
     f"Fixed power had {diff(EARLY, 'H6')} fewer early stops than adjusted current. In the 1,200 dry starts, the methods missed {pct(starts.none.min() / 12)} to {pct(starts.none.max() / 12)}.")
figure("fig2_distributions.png", "Fig. 2. Lowest signal held for 1 s in each healthy and dry run, frozen scoring. Vertical lines are the frozen limits.",
       "Four histograms; healthy and dry runs overlap for current and are separate for active power")
para("Fig. 2 shows why. Healthy and dry values overlap for current, overlap slightly for adjusted power factor and are almost fully apart for power. Fig. 3 shows that this does not depend on "
     "the limit chosen: at every detection level shown, both power methods stay at or near zero.")
figure("fig3_tradeoff.png", "Fig. 3. False trips against missed dry runs as each limit is varied on the test pumps, frozen scoring. Both power lines lie at or very near zero.",
       "Line chart; fixed current has the most false trips, active power has almost none")
flow_rate = lambda m: pct((low[m] <= L[m]).mean() * 100)
high = healthy[healthy[["set_v0", "set_v1"]].max(axis=1) > 1.1]
para(f"The cause differs by signal (Fig. 4). Adjusted current fails at low flow, stopping {flow_rate('adjusted current')} of healthy runs set to 150 L/min or less, because the voltage "
     f"adjustment knows nothing about load. Fixed power factor fails at high voltage, stopping {pct((high['fixed power factor'] <= L['fixed power factor']).mean() * 100)} of healthy runs with "
     "a set voltage above 1.10 per unit. Adjusting it for voltage removes most of these trips.")
figure("fig4_conditions.png", "Fig. 4. False trips in healthy runs by the set water flow and the highest set voltage. Slow swings can raise the actual voltage slightly further.",
       "Two line charts; adjusted current fails at low flow and fixed power factor fails at high voltage")
para(f"Power has two weaknesses. First, it missed {pct((heavy['fixed power'] > L['fixed power']).mean() * 100)} of dry runs when the dry load was above 45% of normal. "
     f"Second, it stopped {shut('fixed power')} of runs with the valve almost shut. Stopping may be right there, but the message “dry run” would be wrong. "
     f"It never tripped on the partial blockage. Under the frozen scoring power was also slower than fixed current, with a median delay of {T.delay_median_s['fixed power']:.1f} s against {T.delay_median_s['fixed current']:.1f} s.")
para(f"With three times the sensor error and the same limits, false trips were {S.false_trip_pct['fixed power']:.2f}% for power, {pct(S.false_trip_pct['adjusted power factor'])} for adjusted power factor and "
     f"{pct(S.false_trip_pct['adjusted current'])} for adjusted current. Missed dry runs were {pct(S.missed_dry_pct['fixed power'])}, {pct(S.missed_dry_pct['adjusted power factor'])} and {pct(S.missed_dry_pct['adjusted current'])}.")

doc.add_heading("V. Discussion", 1)
para("When voltage and current are both already measured, active power is the better dry-run signal in this model, and it needs no voltage curve. The reason is physical: a motor "
     "draws roughly the power its load needs, plus losses, at any voltage in this range. Current also carries magnetising current, which grows quickly at high voltage. "
     "Adjusted power factor came close, but needs commissioning at several voltages.")
para("The single limit should not be copied to other pumps. As a check made after the test, we compared it with published measurements. A pump on a 2.2 kW motor drew 314 W dry and "
     "1095 W at best flow [4], a ratio of 0.29, and the household pump had a ratio of 0.40 [6]. Both would trip at the limit of "
     f"{L['fixed power']:.2f}. The grinder pump had a ratio of 0.61 [7] and would be missed. These pumps differ from ours and their reference flows differ, so this is a "
     "warning rather than validation. A controller should set the limit from the pump's own power at its lowest normal flow, as [4] recommends.")
para("The study has clear limits. No real pump was tested. Motor values and dry load were assumed, and the false-trip rates depend on the chosen mix of flow and voltage. "
     "Voltage unbalance, phase loss, harmonics, wear, cavitation and submersible pumps were not modelled. Nor was the contactor: in a later, fuller model, "
     "deep dips that released it caused 2 false power trips in 200 healthy runs, so a controller must ignore readings while the contactor is open. The literature search was limited. Only a bench test with controlled voltage, flow and "
     "water loss could confirm the result. None is planned in this project.")

doc.add_heading("VI. Conclusion", 1)
para(f"Across 9,600 simulated runs, all methods detected over 95% of dry runs under the frozen scoring, but their false trips ranged from {false('fixed current')} for a fixed current limit to none for "
     "active power. Adjusting current for voltage helped, but could not separate low flow from no water, and it often stopped the pump before the water was lost. For a controller that already measures voltage and current, "
     "the results support using active power with a limit set for each pump. This has not been confirmed on real hardware.")

doc.add_heading("Code and Data", 1)
# Change this sentence once the results are really uploaded
para("The model, frozen rules and results are available from the authors. The repository https://github.com/jgoud00/ESIOT holds an earlier version without them.", align=WD_ALIGN_PARAGRAPH.LEFT)

doc.add_heading("References", 1)
for i, ref in enumerate([
    "D. Rathod et al., “Design and implementation of a smart water pump control system with dry-run protection,” in Proc. IEEE TEMSCON-ASPAC, 2026, doi: 10.1109/temscon-aspac69489.2026.11832938.",
    "K. S. Ranjani, S. Lathika, T. Jaya, and S. S. Nath, “Design and execution of an ATmega328P-based agricultural motor controller with dry-run and overcurrent protection,” in Proc. ICSSS, 2025, doi: 10.1109/icsss66939.2025.11346287.",
    "M. K. Kirar, “IoT based remote monitoring, control, and protection of irrigation water pumping system,” J. Oper. Autom. Power Eng., 2023, doi: 10.22098/joape.2023.9265.1647.",
    "A. Reichl and B. Neumann, “Dry-running protection of centrifugal pumps in Ex-atmospheres: Benefits of active power monitoring with SIMOCODE pro,” Siemens, White Paper, 2020.",
    "T. A. Miller, “Electric motor underload protection system,” U.S. Patent 4 703 387, Oct. 27, 1987.",
    "A. K. Rahmawan, G. Winasis, and B. H. Kunaryo, “Classification of water pump dry-run and short cycling using a decision tree embedded on an IoT-based ESP32,” Bull. Eng. Sci. Technol. Ind., vol. 4, no. 4, 2026.",
    "D. Capano, “Wattmeter circuit for operating a grinder pump assembly to inhibit operating under run dry or blocked conditions,” U.S. Patent 8 678 303, Mar. 25, 2014.",
    "A. N. Tsvetkov, “Adaptive control algorithms for electric drives of irrigation pumping units in the context of agricultural digitalization: bench studies and on-farm verification,” Agrarian Sci., 2026, doi: 10.32634/0869-8155-2026-409-08-175-180.",
    "P. G. Kini, R. C. Bansal, and R. S. Aithal, “Performance analysis of centrifugal pumps subjected to voltage variation and unbalance,” IEEE Trans. Ind. Electron., 2008, doi: 10.1109/tie.2007.911947.",
    "S. Sinthusonthishat, “Load evaluation of three-phase induction motor in case of balanced and unbalanced voltage supplies,” Eng. Trans., vol. 22, no. 2, pp. 79–87, 2019.",
    "Pedrollo S.p.A., “F: Close-coupled centrifugal electric pumps, EN 733, 50 Hz,” data sheet.",
    "K. Heidarikani, P. K. Dhakal, A. Muetze, and R. Seebacher, “CREATOR case: Induction motor data,” TU Graz, 2024, doi: 10.3217/kh3v7-dhn98. Licensed CC BY-NC 4.0.",
], 1):
    p = para(f"[{i}] {ref}", 8, WD_ALIGN_PARAGRAPH.LEFT)
    p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Inches(.22), Inches(-.22)

doc.save(HERE / "dry_run_paper.docx")
print("saved paper/dry_run_paper.docx")
