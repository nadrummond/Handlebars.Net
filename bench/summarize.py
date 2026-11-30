"""Summarizes the A/B passes as a Markdown table.

Usage: python3 summarize.py <results-dir>

<results-dir> holds one folder per pass, named "<n>-<variant>", each with BenchmarkDotNet's joined
full JSON report. Each variant's mean is the average of its two passes; "noise" is master's second
pass over its first, which bounds what can be told apart from run-to-run variation.
"""
import glob
import json
import os
import statistics
import sys

root = sys.argv[1]
passes = {}
for folder in sorted(glob.glob(os.path.join(root, "*-*"))):
    number, variant = os.path.basename(folder).split("-", 1)
    report = glob.glob(os.path.join(folder, "results", "*-report-full-compressed.json"))[0]
    means = {b["FullName"]: b["Statistics"]["Mean"] for b in json.load(open(report))["Benchmarks"] if b.get("Statistics")}
    passes.setdefault(variant, []).append((int(number), means))

for variant in passes:
    passes[variant].sort()


def average(variant, name):
    return statistics.mean(means[name] for _, means in passes[variant])


names = list(passes["master"][0][1])
rows = []
for name in names:
    master = average("master", name)
    noise = passes["master"][1][1][name] / passes["master"][0][1][name]
    rows.append((name, master, average("pr", name) / master, average("noinline", name) / master, noise))

short = lambda name: name.replace("HandlebarsNet.Benchmark.", "")
print("| Benchmark | master mean (ns) | #704 / master | no-inline / master | master pass 6 / pass 1 |")
print("|---|---:|---:|---:|---:|")
for name, master, pr, noinline, noise in rows:
    print(f"| {short(name)} | {master:,.1f} | {pr:.3f} | {noinline:.3f} | {noise:.3f} |")

geomean = statistics.geometric_mean
print()
print(f"Geometric mean, #704 / master: **{geomean([r[2] for r in rows]):.3f}**")
print(f"Geometric mean, no-inline / master: **{geomean([r[3] for r in rows]):.3f}**")
print(f"Geometric mean, master pass 6 / pass 1 (noise): **{geomean([r[4] for r in rows]):.3f}**")
