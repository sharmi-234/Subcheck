import bisect, json, shutil, subprocess, sys

T = 100  # ns per test case
spec_file = sys.argv[1] if len(sys.argv) > 1 else "spec_7485.json"
spec = json.load(open(spec_file))
names, outs = spec["inputs"], spec["outputs"]
V = spec.get("supply", 5.0)
N = len(names)

exe = shutil.which("ngspice_con") or shutil.which("ngspice")
if not exe:
    raise SystemExit("ngspice kidaikkala")

def expected_for(vals):
    env = {"__builtins__": {}, "int": int, "abs": abs}
    env.update(vals)
    for k, e in spec.get("vars", {}).items():
        env[k] = eval(e, env)
    return tuple(int(eval(spec["expected"][o], env)) for o in outs)

cases, expected = [], []
for n in range(2 ** N):
    pins = [(n >> (N - 1 - k)) & 1 for k in range(N)]
    cases.append(pins)
    expected.append(expected_for(dict(zip(names, pins))))

net = [f"SubCheck {spec['ic']}", f".include {spec['file']}"]
for p in range(N):
    net.append(f"V{p} in{p} 0 PWL(0 {V*cases[0][p]}")
    for i in range(1, len(cases)):
        old, new = cases[i-1][p], cases[i][p]
        if old != new:
            net.append(f"+ {i*T}n {V*old} {i*T+1}n {V*new}")
    net.append("+ )")
ins = " ".join(f"in{p}" for p in range(N))
dins = " ".join(f"d{p}" for p in range(N))
qs = " ".join(f"q{j}" for j in range(len(outs)))
os_ = " ".join(f"o{j}" for j in range(len(outs)))
net += [f"ain [{ins}] [{dins}] adc",
        ".model adc adc_bridge(in_low=0.8 in_high=2.0)",
        f"x1 {dins} {qs} {spec['subckt']}",
        f"aout [{qs}] [{os_}] dac",
        f".model dac dac_bridge(out_low=0 out_high={V})",
        ".control", f"tran 10n {len(cases)*T}n",
        "wrdata out.txt " + " ".join(f"v(o{j})" for j in range(len(outs))),
        "quit", ".endc", ".end"]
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
    got = tuple(int(r[2*j + 1] > V / 2) for j in range(len(outs)))
    if got != exp:
        fails += 1
        if fails <= 10:
            print("FAIL", dict(zip(names, cases[i])),
                  "expected", dict(zip(outs, exp)), "got", dict(zip(outs, got)))
print(f"{len(cases)-fails}/{len(cases)} PASS")
