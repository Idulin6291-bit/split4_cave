# -*- coding: utf-8 -*-
"""大作业查重/相似度量化：token k-gram 重合 + 逐行块匹配 + 风格一致性统计"""
import os, re, sys, json, hashlib
from collections import Counter

BASE = r"E:\程序设计基础大作业"
NEW = os.path.join(BASE, "split4_cave")
OLD = os.path.join(BASE, "split4")

FILES = {
    "new": [os.path.join(NEW, f) for f in ["main.c","game.h","game.c","move.c","action.c","extra.c"]],
    "old": [os.path.join(OLD, f) for f in ["main.c","game.h","game.c","move.c","action.c","extra.c"]],
    "orig": [os.path.join(BASE, "game.cpp")],
}

def decode(p):
    raw = open(p, "rb").read()
    for e in ("utf-8","gb18030"):
        try:
            t = raw.decode(e)
            if "\ufffd" not in t: return t
        except Exception: pass
    return raw.decode("gb18030","replace")

def strip_comments(src):
    src = re.sub(r"/\*.*?\*/", lambda m: "\n"*m.group(0).count("\n"), src, flags=re.S)
    src = re.sub(r"//[^\n]*", "", src)
    return src

TOK = re.compile(r'"(?:\\.|[^"\\])*"|[A-Za-z_]\w*|\d+\.?\d*|==|!=|<=|>=|&&|\|\||\+\+|--|->|\S')

def tokens(src, keep_strings=True):
    src = strip_comments(src)
    t = TOK.findall(src)
    if not keep_strings:
        t = ["STR" if x.startswith('"') else x for x in t]
    return t

def kgrams(toks, k=6):
    return set(hashlib.md5((" ".join(toks[i:i+k])).encode()).hexdigest() for i in range(max(0,len(toks)-k+1)))

def load(group):
    return {os.path.basename(p): decode(p) for p in FILES[group]}

def norm_lines(src):
    """归一化：去注释、压缩空白、去空行，保留行号"""
    src = strip_comments(src)
    out = []
    for i, ln in enumerate(src.splitlines(), 1):
        s = re.sub(r"\s+", " ", ln).strip()
        if not s or s in ("{", "}", "};"): continue
        out.append((i, s))
    return out

def blocks(la, lb, minlen=4):
    """最长公共连续行块（>=minlen）"""
    res = []
    ia = {s: [] for _, s in la}
    for idx, (_, s) in enumerate(la): ia[s].append(idx)
    used = set()
    for j, (_, s) in enumerate(lb):
        for i in ia.get(s, []):
            if i in used: continue
            n = 0
            while i+n < len(la) and j+n < len(lb) and la[i+n][1] == lb[j+n][1]:
                n += 1
            if n >= minlen:
                res.append((la[i][0], la[i+n-1][0], lb[j][0], lb[j+n-1][0], n))
                for x in range(n): used.add(i+x)
                break
    return res

def style(src, name):
    lines = src.splitlines()
    code = [l for l in lines if l.strip()]
    tabs = sum(1 for l in code if l.startswith("\t"))
    spaces = sum(1 for l in code if l.startswith(" ") and not l.startswith("\t"))
    widths = Counter(len(re.match(r"[ \t]*", l).group(0).replace("\t","    ")) for l in code)
    comment = sum(1 for l in lines if re.match(r"\s*(//|/\*|\*)", l))
    multi = sum(1 for l in code if re.search(r";\s*\S", l.rstrip()) and not l.strip().startswith("*"))
    extra = sum(1 for l in code if len(re.findall(r"[;{}]\s*[;{}]", l)))
    return dict(file=name, code=len(code), tabs=tabs, spaces=spaces,
                indent_top=[w for w,_ in widths.most_common(3)],
                comment=comment, multi_stmt=multi,
                maxlen=max((len(l) for l in code), default=0))

def main():
    G = {g: load(g) for g in ("new","old","orig")}
    txt = {g: "\n".join(v.values()) for g, v in G.items()}
    print("=" * 72)
    print("【1】与老师给的 game.cpp 的重合度")
    print("=" * 72)
    o = kgrams(tokens(txt["orig"]))
    for g in ("new","old"):
        t = tokens(txt[g]); s = kgrams(t)
        inter = o & s
        print(f"{g:4} token数={len(t):5}  6-gram Jaccard={len(inter)/len(o|s):.3f}  "
              f"命中原文件={len(inter)/len(o):.3f}  新代码中命中率={len(inter)/len(s):.3f}")
    print()
    for g in ("new","old"):
        for name, src in G[g].items():
            s = kgrams(tokens(src)); inter = o & s
            if not s: continue
            print(f"  {g}/{name:9} 命中原文件 6-gram 占本文件 {len(inter)/len(s):6.1%}")
    print()
    print("=" * 72)
    print("【2】game.cpp → 新代码的连续行块复制（>=4 行）")
    print("=" * 72)
    for g in ("new","old"):
        allb = []
        for name, src in G[g].items():
            allb += [(name,) + b for b in blocks(norm_lines(G["orig"]["game.cpp"]), norm_lines(src), 4)]
        allb.sort(key=lambda x: -x[5])
        tot = sum(b[5] for b in allb)
        print(f"--- {g}: 共 {len(allb)} 块，{tot} 行与 game.cpp 连续相同")
        for b in allb[:12]:
            print(f"    orig {b[1]:>3}-{b[2]:<3} → {b[0]:9} {b[3]:>3}-{b[4]:<3}  ({b[5]} 行)")
    print()
    print("=" * 72)
    print("【3】新旧版本之间的差异（split4 → split4_cave）")
    print("=" * 72)
    tot_new = sum(len(norm_lines(s)) for s in G["new"].values())
    tot_old = sum(len(norm_lines(s)) for s in G["old"].values())
    print(f"  有效代码行：旧 {tot_old} → 新 {tot_new}  (+{tot_new-tot_old})")
    for name in G["new"]:
        on = norm_lines(G["old"].get(name, ""))
        nn = norm_lines(G["new"][name])
        if not nn: continue
        bl = blocks(on, nn, 3)
        covered = sum(b[4] for b in bl)
        print(f"  {name:9} 旧{len(on):4}行 新{len(nn):4}行  重复块覆盖新文件 {covered/max(1,len(nn)):6.1%}")
    print()
    print("=" * 72)
    print("【4】风格一致性指标")
    print("=" * 72)
    rows = [style(G["orig"]["game.cpp"], "orig/game.cpp")]
    rows += [style(v, f"new/{k}") for k, v in G["new"].items()]
    rows += [style(v, f"old/{k}") for k, v in G["old"].items()]
    print(f"{'file':16}{'有效行':>6}{'Tab缩进':>7}{'空格缩进':>8}{'注释行':>7}{'同行多语句':>9}{'最长行':>7}  常见缩进")
    for r in rows:
        print(f"{r['file']:16}{r['code']:>6}{r['tabs']:>7}{r['spaces']:>8}{r['comment']:>7}"
              f"{r['multi_stmt']:>9}{r['maxlen']:>7}  {r['indent_top']}")

    print()
    print("=" * 72)
    print("【5】去空白/去注释后的字符级重合（普通查重工具的口径）")
    print("=" * 72)
    def flat(src, norm_str=True):
        s = strip_comments(src)
        s = re.sub(r"\s+", "", s)
        if norm_str:
            s = re.sub(r'"[^"]*"', '""', s)
        return s
    def shingles(s, n=40):
        return set(s[i:i+n] for i in range(max(0, len(s)-n+1)))
    O = shingles(flat(txt["orig"]))
    for g in ("new","old"):
        S = shingles(flat(txt[g]))
        inter = O & S
        print(f"{g:4} 字符数={len(flat(txt[g])):6}  新代码中与原文重合的片段占 {len(inter)/len(S):6.1%}  "
              f"（原文被覆盖 {len(inter)/len(O):6.1%}）")
    for g in ("new","old"):
        for name, src in G[g].items():
            S = shingles(flat(src))
            if not S: continue
            print(f"  {g}/{name:9} 占本文件 {len(O & S)/len(S):6.1%}")
    print()
    print("=" * 72)
    print("【6】“像不像 AI 写的”可量化特征")
    print("=" * 72)
    def features(src, name):
        code = [l for l in src.splitlines() if l.strip() and not re.match(r"\s*(//|/\*|\*)", l)]
        body = "\n".join(code)
        eq_tight = len(re.findall(r"[^\s=!<>]=[^\s=]", body))     # a=b 无空格
        eq_loose = len(re.findall(r"\s==?\s", body))              # a = b 有空格
        braces_same = len(re.findall(r"\)\s*\{", body))            # ) { 同行
        braces_next = len(re.findall(r"\)\s*\n\s*\{", body))       # 换行 {
        one_liner = len(re.findall(r"\{\s*[^{}\n]+;\s*\}", body))  # 单行函数体/块
        trailing_ws = sum(1 for l in code if l != l.rstrip())
        varname_long = len(re.findall(r"\b[a-z]+[A-Z][A-Za-z]*\b", body))
        decl_top = len(re.findall(r"^\s*(int|char|FILE|DWORD|COORD|HANDLE)\b", body, re.M))
        return dict(name=name, eq_tight=eq_tight, eq_loose=eq_loose,
                    brace_same=braces_same, brace_next=braces_next,
                    one_liner=one_liner, trailing_ws=trailing_ws,
                    camel=varname_long, decls=decl_top)
    print(f"{'file':16}{'a=b紧':>7}{'a = b松':>8}{'){同行':>7}{')换行{':>8}{'单行块':>7}{'行尾空白':>8}{'驼峰名':>7}")
    for name, src in [("orig/game.cpp", G["orig"]["game.cpp"])] + \
                     [(f"new/{k}", v) for k, v in G["new"].items()] + \
                     [(f"old/{k}", v) for k, v in G["old"].items()]:
        f = features(src, name)
        print(f"{f['name']:16}{f['eq_tight']:>7}{f['eq_loose']:>8}{f['brace_same']:>7}"
              f"{f['brace_next']:>8}{f['one_liner']:>7}{f['trailing_ws']:>8}{f['camel']:>7}")

    print()
    print("=" * 72)
    print("【7】标识符归一化后的结构重合（MOSS 类工具的口径）")
    print("=" * 72)
    KEYWORDS = set("""int char void return if else while for break continue static const
        unsigned long short struct enum typedef sizeof FILE NULL true false""".split())
    def canon(src):
        toks = tokens(src, keep_strings=True)
        mapping = {}
        out = []
        for t in toks:
            if re.match(r"[A-Za-z_]\w*$", t) and t not in KEYWORDS:
                if t not in mapping:
                    mapping[t] = "V%d" % (len(mapping) + 1)
                out.append(mapping[t])
            elif t.startswith('"'):
                out.append('STR')
            else:
                out.append(t)
        return out
    C0 = kgrams(canon(txt["orig"]))
    for g in ("new","old"):
        Cg = kgrams(canon(txt[g]))
        inter = C0 & Cg
        print(f"{g:4} 结构 Jaccard={len(inter)/len(C0|Cg):.3f}  "
              f"新代码中可在原文找到对应结构 {len(inter)/len(Cg):6.1%}")
    for g in ("new","old"):
        for name, src in G[g].items():
            Cs = kgrams(canon(src))
            if not Cs: continue
            print(f"  {g}/{name:9} {len(C0 & Cs)/len(Cs):6.1%}")
    # 新旧互比
    Cn = kgrams(canon(txt["new"])); Co = kgrams(canon(txt["old"]))
    print(f"\n新旧两版之间 结构 Jaccard={len(Cn & Co)/len(Cn | Co):.3f}")

main()
