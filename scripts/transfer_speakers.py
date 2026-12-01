#!/usr/bin/env python3
"""Carry speaker names from a published (labelled) transcript onto a revised DOCX of the same session.
Words are aligned with difflib; each new word inherits the speaker of the old word it matches.
Gaps inherit a speaker only when the words on both sides agree; otherwise they stay open ("").
Optional overrides label new, unmatched passages from an anchor sentence onward.
Used from build scripts: transfer(new_segments, old_segments, overrides) -> segments."""
import re, difflib

def norm(w): return re.sub(r"[^\w']", '', w.lower())

def transfer(new_segs, old_segs, overrides=(), min_piece=4):
    ow, ol = [], []
    for s in old_segs:
        for w in s['text'].split(): ow.append(norm(w)); ol.append(s['_tag'] if '_tag' in s else s['speaker'])
    nw_raw, owner = [], []
    for i, s in enumerate(new_segs):
        for w in s['text'].split(): nw_raw.append(w); owner.append(i)
    nw = [norm(w) for w in nw_raw]
    lab = [None] * len(nw)
    sm = difflib.SequenceMatcher(None, ow, nw, autojunk=False)
    for a, b, n in sm.get_matching_blocks():
        if n >= 3:
            for k in range(n): lab[b + k] = ol[a + k]
    # fill gaps where both sides agree
    i = 0
    while i < len(lab):
        if lab[i] is None:
            j = i
            while j < len(lab) and lab[j] is None: j += 1
            left = lab[i - 1] if i > 0 else None
            right = lab[j] if j < len(lab) else None
            if left is not None and left == right:
                for k in range(i, j): lab[k] = left
            i = j
        else: i += 1
    # overrides: anchor text in the new transcript, label unmatched words from there on
    text = ' '.join(nw_raw)
    starts = [0]
    for w in nw_raw[:-1]: starts.append(starts[-1] + len(w) + 1)
    for anchor, who in overrides:
        k = text.find(anchor)
        if k < 0: raise SystemExit(f'override anchor not found: {anchor!r}')
        wi = max(x for x in range(len(starts)) if starts[x] <= k)
        while wi < len(lab) and lab[wi] is None:
            lab[wi] = who; wi += 1
    # rebuild segments, splitting where the speaker changes
    out, wi = [], 0
    for i, s in enumerate(new_segs):
        words = s['text'].split()
        labs = lab[wi:wi + len(words)]; wi += len(words)
        runs = []
        for w, l in zip(words, labs):
            l = l or ''
            if runs and runs[-1][0] == l: runs[-1][1].append(w)
            else: runs.append([l, [w]])
        merged = []
        for r in runs:  # absorb tiny runs into the previous one
            if merged and (len(r[1]) < min_piece or r[0] == merged[-1][0]): merged[-1][1] += r[1]
            else: merged.append(r)
        if len(merged) > 1 and len(merged[0][1]) < min_piece:
            merged[1][1] = merged[0][1] + merged[1][1]; merged.pop(0)
        for j, (l, ws) in enumerate(merged):
            out.append({'time': s['time'] if j == 0 else '', 'speaker': l, 'text': ' '.join(ws)})
    return out
