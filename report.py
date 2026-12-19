import csv, glob, re, runpy, shutil, subprocess, sys, tempfile, bisect

g = runpy.run_path("subcheck.py")
table = []
for i, (p, exp) in enumerate(zip(g["cases"], g["expected"])):
    r = g["rows"][bisect.bisect_left(g["times"], (i*g["T"] + 90) * 1e-9)]
    got = tuple(int(r[k] > 2.5) for k in (1, 3, 5))
    A = p[3]*8 + p[5]*4 + p[7]*2 + p[9]
    B = p[4]*8 + p[6]*4 + p[8]*2 + p[10]
    table.append([A, B, *p[:3], "".join(map(str, exp)), "".join(map(str, got)),
                  "PASS" if got == exp else "FAIL"])

swap = {"d_and": "d_or", "d_nand": "d_and", "d_nor": "d_or", "d_inverter": "d_buffer"}
faults = []
for name in ["7485.sub", "c_gate.sub"]:
    lines = open(name).read().split("\n")
    for i, line in enumerate(lines):
        m = re.match(r"\.model (\S+) (d_\w+)\(", line)
        if not m:
            continue
        gate, old = m.groups()
        with tempfile.TemporaryDirectory() as d:
            for f in glob.glob("*.sub") + glob.glob("*.json") + ["subcheck.py"]:
                shutil.copy(f, d)
            bad = lines.copy()
            bad[i] = line.replace(old + "(", swap[old] + "(")
            open(f"{d}/{name}", "w").write("\n".join(bad))
            out = subprocess.run([sys.executable, "subcheck.py"], cwd=d,
                                 capture_output=True, text=True).stdout
        s = re.search(r"(\d+)/(\d+) PASS", out)
        status = "SIM ERROR" if not s else "CAUGHT" if s[1] != s[2] else "MISSED"
        faults.append([name, gate, f"{old} -> {swap[old]}", status])
        print(faults[-1])

def save(file, head, data):
    with open(file, "w", newline="") as f:
        csv.writer(f).writerows([head] + data)

def html_table(head, data):
    rows = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in [head] + data)
    return f"<table border=1 cellpadding=4>{rows}</table>"

h1 = ["A", "B", "IA<B", "IA=B", "IA>B", "Expected (>,=,<)", "Got", "Result"]
h2 = ["File", "Gate", "Fault", "Status"]
passed = sum(r[-1] == "PASS" for r in table)
caught = sum(r[-1] == "CAUGHT" for r in faults)
summary = f"Test cases: {passed}/{len(table)} PASS | Faults caught: {caught}/{len(faults)}"
save("results.csv", h1, table)
save("faults.csv", h2, faults)
open("report.html", "w").write(
    "<meta charset='utf-8'><h1>SubCheck: 7485</h1><h3>" + summary + "</h3>"
    "<h2>Fault injection</h2>" + html_table(h2, faults) +
    "<h2>All test cases</h2>" + html_table([x.replace("<", "&lt;") for x in h1], table))
print(summary)
