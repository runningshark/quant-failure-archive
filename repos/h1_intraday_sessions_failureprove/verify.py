"""复现：用仓库里的数据重新跑一遍，和 results/expected.json 逐个数字比。py verify.py"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
def flat(o, pre=""):
    if isinstance(o, dict):
        for k, v in o.items(): yield from flat(v, pre + "/" + str(k))
    elif isinstance(o, (list, tuple)):
        for i, v in enumerate(o): yield from flat(v, pre + "/" + str(i))
    else: yield pre, o
def main():
    exp = json.load(open(os.path.join(HERE, "results", "expected.json"), encoding="utf-8"))
    r = subprocess.run([sys.executable, os.path.join(HERE, "run37.py")], capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    if r.returncode: print(r.stdout[-2000:], r.stderr[-2000:]); sys.exit(1)
    got = dict(flat(json.load(open(os.path.join(HERE, "results", "results37.json"), encoding="utf-8")))); bad = []; n = 0
    for k, v in flat(exp):
        n += 1; g = got.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            if g is None or not (abs(g - v) <= 1e-9 * max(1.0, abs(v)) or (v != v and g != g)): bad.append((k, v, g))
        elif g != v: bad.append((k, v, g))
    verdicts = [(k, v) for k, v in got.items() if k.endswith("/verdict")]
    lines = [f"判定：{', '.join(k.strip('/').replace('/verdict', '') + ' ' + v for k, v in verdicts)}", f"和归档时的 {n} 个数字比：不一致 {len(bad)} 个"] + [f"   {b}" for b in bad[:10]] + ["复现结果：" + ("和归档一致" if not bad else "和归档不一致")]
    open(os.path.join(HERE, "results", "output.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n"); print("\n".join(lines)); sys.exit(0 if not bad else 1)
if __name__ == "__main__": main()
