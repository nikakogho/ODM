"""Regenerate the A4 tabletop label exercise from the nine-level survey grid."""

from pathlib import Path
from xml.etree import ElementTree as ET
import json

from scripts.adjustment_study import best_path


ROOT = Path(__file__).resolve().parents[1]
INK, BLUE, RUST, GRAY = "#192638", "#1b5377", "#b64013", "#506074"
TARGETS = ("C4", "C6", "F7", "B5", "E6", "D4")


def diagram(data):
    grid = next(g for g in data["comparisons"] if g["levels"] == 9)
    matrix = grid["counts"]
    total, path = best_path(matrix)
    if (len(matrix) != 9 or any(len(r) != 9 for r in matrix)
            or sum(map(sum, matrix)) != data["n"] or total != grid["linked"]
            or [list(p) for p in path] != grid["linked_path"] or len(path) != 17
            or data["axes"] != ["waistcircumference", "waistbacklength"]):
        raise ValueError("Unexpected grid or path")
    letters = "ABCDEFGHI"
    pairs = [letters[x] + str(y + 1) for x, y in path]
    if sum(t in pairs for t in TARGETS) != len(TARGETS) // 2:
        raise ValueError("Select a balanced trial again")

    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg",
                     width="210mm", height="297mm", viewBox="0 0 210 297")
    ET.SubElement(svg, "title").text = "ODM / Two labels, two controls"
    ET.SubElement(svg, "style").text = (
        "@page {size:A4 portrait;margin:0} text {font-family:Arial,sans-serif}"
    )
    ET.SubElement(svg, "rect", width="210", height="297", fill="white")

    def text(x, y, s, size=3.4, color=INK, bold=False, align="start"):
        attrs = {"x": str(x), "y": str(y), "font-size": str(size), "fill": color,
                 "font-weight": "700" if bold else "400", "text-anchor": align}
        ET.SubElement(svg, "text", attrs).text = str(s)

    def rule(x, y, x2, y2, color=GRAY, weight=.24):
        ET.SubElement(svg, "path", d=f"M{x} {y}L{x2} {y2}",
                      stroke=color, **{"stroke-width": str(weight)})

    text(14, 14, "ODM    /    TABLETOP STUDY     01", 3.3, BLUE, True)
    text(196, 14, "PAPER ONLY    •    NO LOAD", 3.3, RUST, True, "end")
    rule(14, 17, 196, 17, INK, .45)
    text(14, 27, "Can you return to the same pair?", 7.6, INK, True)
    text(14, 34, "Cut out the three dashed strips below. Lay each on its matching row and slide it left or right.")
    text(14, 39, "Read the cell between the arrows. Strip ends can extend past the page. Keep the sheet flat.")

    rows = (
        ("A", "Waist label", letters, BLUE),
        ("1", "Back label", "123456789", BLUE),
        ("A1", "Linked pair", pairs, RUST),
    )
    for i, (first, title, codes, color) in enumerate(rows):
        mid = 58 + i * 27
        text(14, mid - 9, f"0{i+1}    {title}", 3.4, color, True)
        if i != 1:
            note = "INDEPENDENT    /    2 STRIPS" if i == 0 else "LINKED    /    1 STRIP"
            text(196, mid - 9, note, 3, color, True, "end")
        for sign in (-1, 1):
            edge = mid + sign * 7.5
            rule(14, edge, 196, edge, "#84919c")
            ET.SubElement(svg, "path", d=f"M105 {edge}l-2.4 {sign*3.5}h4.8Z", fill=color)
        text(105, mid + 1, f"Place strip 0{i+1} here", 3.1, GRAY, False, "middle")

        top = 228 + i * 21
        left = 105 - (len(codes) * 10 + 12) / 2
        ET.SubElement(svg, "rect", x=str(left), y=str(top), width=str(210 - 2*left),
                      height="14", fill="none", stroke=INK,
                      **{"stroke-width": ".35", "stroke-dasharray": "2 1"})
        text(left + 6, top + 8.3, f"0{i+1}", 3.3, color, True, "middle")
        for j, code in enumerate(codes):
            x = left + 12 + 10*j
            rule(x, top + 1, x, top + 13, color, .4 if j == 0 else .2)
            text(x + 5, top + 8.6, code, 4.6, color, True, "middle")
        if codes[0] != first:
            raise ValueError("Reset label mismatch")

    text(14, 132, "Two rounds", 5, INK, True)
    text(196, 132, "6 TARGETS    /    24 ATTEMPTS", 3, GRAY, True, "end")
    text(14, 139, "Work across each row. Reset to A1 before every attempt. For separate strips, read the letter first.")
    text(14, 144, "Write the pair reached, or X if unavailable. Cover round 1 results and start round 2 with the linked strip.")
    text(14, 153, "Target pair", 3.6, INK, True)
    text(14, 158, "Survey records", 3.1, GRAY)
    for j, target in enumerate(TARGETS):
        n = matrix[int(target[1])-1][letters.index(target[0])]
        if n <= 0:
            raise ValueError("Unobserved trial target")
        x = 75 + 22*j
        text(x, 153, target, 4.2, INK, True, "middle")
        text(x, 158, n, 3.1, GRAY, False, "middle")
        rule(x - 11, 150, x - 11, 197, "#a2abb3")
    rule(196, 150, 196, 197, "#a2abb3")
    for i, name in enumerate(("Independent", "Linked", "Linked", "Independent")):
        y = 161 + 9*i
        rule(14, y, 196, y, INK if i % 2 == 0 else "#a2abb3")
        text(14, y + 6, f"{1 + i//2}    {name}", 3.4, BLUE if name == "Independent" else RUST, True)
    rule(14, 197, 196, 197, INK)
    text(14, 204, "For each control, count targets reached exactly in both rounds. Record unavailable pairs separately.")
    text(14, 210, "The six examples balance linked and unlinked pairs. This checks label selection and repeatability only.")
    rule(14, 216, 196, 216, INK, .45)
    text(14, 223, "CUT ALONG DASHES", 3.3, INK, True)
    text(196, 223, f"ANSUR II    /    {data['n']:,} records    /    9 × 9 labels", 3.1, GRAY, False, "end")
    text(105, 291, "Abstract labels only. No body sizing, fit or load capacity is established.", 3, GRAY, False, "middle")
    ET.indent(svg)
    return ET.tostring(svg, encoding="unicode") + "\n"


if __name__ == "__main__":
    data = json.loads((ROOT / "project/adjustment.json").read_bytes())
    (ROOT / "desk/adjustment-sheet.svg").write_text(diagram(data), encoding="utf-8", newline="\n")
