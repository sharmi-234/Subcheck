import bisect, shutil, subprocess

T = 100  # ns per test case
exe = shutil.which("ngspice_con") or shutil.which("ngspice")
if not exe:
    raise SystemExit("ngspice kidaikkala")

cases, expected = [], []
for n in range(2048):
    a, b, c = n >> 7, (n >> 3) & 15, n & 7
    lt, eq, gt = c >> 2 & 1, c >> 1 & 1, c & 1
    pins = [lt, eq, gt]
    for i in (3, 2, 1, 0):
        pins += [a >> i & 1, b >> i & 1]
    if a != b:  out = (int(a > b), 0, int(a < b))
    elif eq:    out = (0, 1, 0)
    else:       out = (int(not lt), 0, int(not gt))
    cases.append(pins)
    expected.append(out)

net = ["SubCheck 7485", ".include 7485.sub"]
for p in range(11):
    net.append(f"V{p} in{p} 0 PWL(0 {5*cases[0][p]}")
    for i in range(1, len(cases)):
        old, new = cases[i-1][p], cases[i][p]
        if old != new:
            net.append(f"+ {i*T}n {5*old} {i*T+1}n {5*new}")
    net.append("+ )")
ins = " ".join(f"in{p}" for p in range(11))
dins = " ".join(f"d{p}" for p in range(11))
net += [f"ain [{ins}] [{dins}] adc",
        ".model adc adc_bridge(in_low=0.8 in_high=2.0)",
        f"x1 {dins} q0 q1 q2 7485",
        "aout [q0 q1 q2] [o0 o1 o2] dac",
        ".model dac dac_bridge(out_low=0 out_high=5)",
        ".control", f"tran 10n {len(cases)*T}n",
        "wrdata out.txt v(o0) v(o1) v(o2)", "quit", ".endc", ".end"]
open("test.cir", "w").write("\n".join(net))

open("out.txt", "w").close()
subprocess.run([exe, "-b", "test.cir"])
rows = [list(map(float, l.split())) for l in open("out.txt") if l.strip()]
if not rows or rows[-1][0] < (len(cases) - 1) * T * 1e-9:
    raise SystemExit("Simulation fail aachu, mela irukka error paarunga")

times = [r[0] for r in rows]
fails = 0
for i, exp in enumerate(expected):
    r = rows[bisect.bisect_left(times, (i*T + 90) * 1e-9)]
    got = tuple(int(r[k] > 2.5) for k in (1, 3, 5))
    if got != exp:
        fails += 1
        if fails <= 10:
            print("FAIL", cases[i], "expected", exp, "got", got)
print(f"{len(cases)-fails}/{len(cases)} PASS")