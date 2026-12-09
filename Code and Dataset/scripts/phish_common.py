"""
phish_common.py  --  shared contract for the phishing-benchmark notebooks.

Written to Drive by N1_freeze. Imported by N2, N3, N4, N5:

    import sys; sys.path.insert(0, '/content/drive/MyDrive/<your folder>')
    from phish_common import *

Everything that must be IDENTICAL across notebooks lives here: metric
definitions, the data loaders, the leakage assertions and the output file
contract. Do not copy these functions into a notebook -- edit them here, once.
"""
MODULE_VERSION = '1.0'

import os, json, hashlib, datetime, warnings
import numpy as np
import pandas as pd

warnings.filterwarnings('ignore')
SEED = 42

# ---------------------------------------------------------------- paths
# Underscore-prefixed on purpose: `from phish_common import *` skips names starting
# with _, so these never shadow the notebook's own DRIVE / OUT variables.
_DRIVE = None
_OUT   = None

def configure(drive, out_subdir='results_v3'):
    """Call once per notebook. Returns (DRIVE, OUT) for the notebook to bind."""
    global _DRIVE, _OUT
    if not drive or not isinstance(drive, str):
        raise ValueError(
            'configure() needs your Drive folder as a string, e.g.\n'
            "    DRIVE, OUT = configure('/content/drive/MyDrive/phishing_v2')")
    _DRIVE = drive.rstrip('/')
    _OUT   = f'{_DRIVE}/{out_subdir}'
    for d in [_OUT, f'{_OUT}/preds', f'{_OUT}/metrics', f'{_OUT}/ckpt']:
        os.makedirs(d, exist_ok=True)
    return _DRIVE, _OUT

def _need_config():
    if _DRIVE is None:
        raise RuntimeError('call configure(DRIVE) before using the loaders')

def P_POOL():     _need_config(); return f'{_DRIVE}/dataset_v3_pool.csv'
def P_FULL():     _need_config(); return f'{_DRIVE}/dataset_v3_full_tagged.csv'
def P_SPLITS():   _need_config(); return f'{_OUT}/splits_v3.json'
def P_MANIFEST(): _need_config(); return f'{_OUT}/freeze_v3_manifest.json'

DIAGNOSTIC_ARM = 'topic_confounded'

# ---------------------------------------------------------------- run identity
def new_run_id():
    return datetime.datetime.now().strftime('%Y%m%d_%H%M%S')

def text_hash(texts):
    h = hashlib.sha256()
    for t in texts:
        h.update(str(t).encode('utf-8', 'replace'))
    return h.hexdigest()[:16]

def file_hash(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()[:16]

# ---------------------------------------------------------------- loaders
def add_text(df):
    df = df.copy()
    df['text'] = df.subject.fillna('').astype(str) + ' \n ' + df.body.fillna('').astype(str)
    return df

def load_manifest():
    with open(P_MANIFEST()) as f:
        return json.load(f)

def load_pool(verify=True):
    """The TRAINABLE pool. The diagnostic arm is absent by construction."""
    d = add_text(pd.read_csv(P_POOL()))
    assert DIAGNOSTIC_ARM not in set(d.arm.unique()), (
        f'{DIAGNOSTIC_ARM} found in the training pool -- you loaded the wrong file. '
        f'Use load_full() for probes.')
    if verify:
        man = load_manifest()
        h = text_hash(d.sort_values('email_id').text)
        if h != man['content_sha256_16']:
            raise RuntimeError(
                f'POOL HASH MISMATCH\n  manifest: {man["content_sha256_16"]}\n'
                f'  on disk : {h}\nThe data changed since the freeze. Re-run N1 or '
                f'restore the frozen file -- do not mix results across hashes.')
        if len(d) != man['n_pool']:
            raise RuntimeError(f'pool is {len(d)} rows, manifest says {man["n_pool"]}')
    return d

def load_full():
    """Everything, diagnostic arm included. For PROBES ONLY -- never for training."""
    return add_text(pd.read_csv(P_FULL()))

def load_splits(verify=True):
    with open(P_SPLITS()) as f:
        s = json.load(f)
    if verify:
        man = load_manifest()
        h = file_hash(P_SPLITS())
        if man.get('splits_sha256_16') and h != man['splits_sha256_16']:
            raise RuntimeError(
                f'SPLITS HASH MISMATCH\n  manifest: {man["splits_sha256_16"]}\n'
                f'  on disk : {h}\nSomething regenerated the splits. Only N1 may create '
                f'them -- every other notebook must read this file unchanged.')
    return s

def subset(pool, email_ids):
    """Rows of pool for a list of email_ids, in pool order."""
    idx = pool.set_index('email_id')
    keep = [i for i in email_ids if i in idx.index]
    return idx.loc[keep].reset_index()

def y_of(d):
    return (d.label == 'phishing').astype(int).values

# ---------------------------------------------------------------- leakage guards
# Arms where pair_id is a REAL twin link, i.e. the two emails share content and
# must never be split across a fold. The unmatched arm is independent draws: its
# pair_id is an artefact of the generation loop, there is no shared content, so
# grouping on it is unnecessary -- and harmful, because an unmatched pair_id links
# two unrelated clusters and enough of those chain the whole pool into one block.
PAIR_LINK_ARMS = ('matched', 'shared_grounding')

def assert_no_twin_leakage(*frames, where='', link_arms_only=True):
    """No pair_id may appear in more than one frame. Twins share everything but
    intent, so one leaking into training invalidates the whole table.

    link_arms_only=True (default) checks only the arms where pair_id is a real
    twin link -- see PAIR_LINK_ARMS. The unmatched arm is independent draws, so
    its pair_id carries no shared content and splitting it leaks nothing.
    Pass link_arms_only=False for the stricter all-arms check.
    """
    if link_arms_only:
        frames = [f[f.arm.isin(PAIR_LINK_ARMS)] if 'arm' in f.columns else f
                  for f in frames]
    sets = [set(f.pair_id.astype(str)) for f in frames]
    for i in range(len(sets)):
        for j in range(i + 1, len(sets)):
            ov = sets[i] & sets[j]
            if ov:
                raise AssertionError(
                    f'TWIN LEAKAGE{" in " + where if where else ""}: {len(ov)} pair_ids '
                    f'shared between frame {i} and frame {j}. e.g. {sorted(ov)[:5]}')
    return True

def assert_split_sane(tr, te, where=''):
    assert_no_twin_leakage(tr, te, where=where)
    assert len(set(y_of(te))) == 2, f'{where}: test set has a single class'
    return True

def build_blocks(d, cluster_col='cluster', pair_col='pair_id',
                 link_arms=PAIR_LINK_ARMS):
    """Connected components over the pair_id <-> cluster graph, using only the
    arms in link_arms as pair links.

    Grouping on cluster alone is not safe when a pair spans two clusters. With
    cluster='company' it does not: matched twins share a company, and
    shared_grounding twins are same-company-different-scenario by definition, so
    every real pair sits inside one company. Blocks then equal companies.

    Returns a Series of block ids aligned to d.index.
    """
    parent = {}
    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    linked = d.arm.isin(link_arms) if 'arm' in d.columns else pd.Series(True, index=d.index)
    for p, c, lk in zip(d[pair_col].astype(str), d[cluster_col].astype(str), linked):
        if lk:
            union('P:' + p, 'C:' + c)
    # a linked row takes its pair's block; an unlinked row takes its cluster's
    out = []
    for p, c, lk in zip(d[pair_col].astype(str), d[cluster_col].astype(str), linked):
        out.append(find('P:' + p) if lk else find('C:' + c))
    return pd.Series(out, index=d.index)

def block_report(blocks, n_rows, n_folds=5, max_frac=0.25):
    """Is a block structure usable for n_fold CV? Returns (ok, sizes)."""
    sizes = blocks.value_counts()
    frac = sizes.iloc[0] / n_rows
    print(f'    blocks {len(sizes)} | largest {sizes.iloc[0]} rows ({frac:.1%} of pool) '
          f'| median {int(sizes.median())}')
    ok = (len(sizes) >= n_folds) and (frac <= max_frac)
    if not ok:
        print(f'    *** unusable for {n_folds}-fold: need >= {n_folds} blocks and a '
              f'largest block <= {max_frac:.0%}')
    return ok, sizes

def assert_logo_sane(tr, te, held_out, where='', quiet=False):
    """The right check for leave-one-generator-out.

    pair_id is shared ACROSS generators: all four models wrote their own version of
    pair 'matched100'. So a LOGO fold necessarily leaves other generators' versions
    of the held-out pairs in training -- the test email and a training email share
    company, scenario, format, se_technique and intent, differing only in who wrote
    them. That is inherent to LOGO, not a bug, but it biases LOGO accuracy upward
    and must be stated when the numbers are reported. Split B (whole clusters held
    out) is the content-generalisation test; LOGO measures generator fingerprint.

    This asserts what LOGO actually requires -- the held-out generator is absent
    from training -- and reports the content overlap.
    """
    tr_gen = set(tr.generator.astype(str)); te_gen = set(te.generator.astype(str))
    assert str(held_out) not in tr_gen, (
        f'LOGO {where}: held-out generator {held_out} is still in the training set')
    assert te_gen == {str(held_out)}, (
        f'LOGO {where}: test set contains {te_gen}, expected only {held_out}')
    assert len(set(y_of(te))) == 2, f'LOGO {where}: test set has a single class'
    ov = set(tr.pair_id.astype(str)) & set(te.pair_id.astype(str))
    if not quiet:
        print(f'    LOGO {held_out}: generator cleanly held out; {len(ov)} of '
              f'{te.pair_id.nunique()} test pair_ids also appear in training under '
              f'other generators (inherent to LOGO - see docstring)')
    return len(ov)

# ---------------------------------------------------------------- metrics
from sklearn.metrics import (accuracy_score, f1_score, roc_auc_score, precision_score,
                             recall_score, confusion_matrix, balanced_accuracy_score)

def metrics(y_true, y_pred, y_score=None):
    """THE metric definition. Every notebook uses this one. 1 = phishing."""
    y_true = np.asarray(y_true); y_pred = np.asarray(y_pred)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    out = dict(
        acc      = accuracy_score(y_true, y_pred),
        bal_acc  = balanced_accuracy_score(y_true, y_pred),
        f1       = f1_score(y_true, y_pred, zero_division=0),
        prec     = precision_score(y_true, y_pred, zero_division=0),
        rec      = recall_score(y_true, y_pred, zero_division=0),
        fpr      = fp / (fp + tn) if (fp + tn) else np.nan,
        tn=int(tn), fp=int(fp), fn=int(fn), tp=int(tp))
    out['auc'] = (roc_auc_score(y_true, y_score)
                  if y_score is not None and len(set(y_true)) > 1 else np.nan)
    return out

def scores_of(clf, X):
    """p(phishing) from any sklearn-like estimator."""
    if hasattr(clf, 'predict_proba'):
        return clf.predict_proba(X)[:, 1]
    d = clf.decision_function(X)
    return 1.0 / (1.0 + np.exp(-d))

def conf_to_score(labels, conf, positive='phishing'):
    """Turn an LLM's (label, confidence 0-100) into p(phishing) so AUC is defined."""
    c = pd.to_numeric(pd.Series(conf), errors='coerce').fillna(50).clip(0, 100).values / 100.0
    yp = (pd.Series(labels).values == positive)
    return np.where(yp, 0.5 + c / 2.0, 0.5 - c / 2.0)

# ---------------------------------------------------------------- output contract
PRED_COLS = ['email_id', 'y_true', 'y_pred', 'y_score',
             'model', 'family', 'split', 'fold', 'tier', 'freeze_hash', 'run_id']

def write_preds(email_ids, y_true, y_pred, y_score, model, family, split,
                fold='-', tier=2, run_id=None, freeze_hash=None):
    """One prediction file per model x split x fold. N5 globs these."""
    run_id = run_id or new_run_id()
    freeze_hash = freeze_hash or load_manifest()['content_sha256_16']
    d = pd.DataFrame({
        'email_id': list(email_ids),
        'y_true':   np.asarray(y_true).astype(int),
        'y_pred':   np.asarray(y_pred).astype(int),
        'y_score':  np.asarray(y_score, dtype=float)})
    d['model'] = model; d['family'] = family; d['split'] = split
    d['fold'] = str(fold); d['tier'] = tier
    d['freeze_hash'] = freeze_hash; d['run_id'] = run_id
    safe = lambda s: str(s).replace('/', '_').replace(' ', '')
    path = f'{_OUT}/preds/preds_{safe(family)}_{safe(model)}_{safe(split)}_{safe(fold)}.csv'
    d[PRED_COLS].to_csv(path, index=False)
    return path

def write_metrics(rows, notebook, tier=2, run_id=None, freeze_hash=None):
    """One metrics file per notebook per run. Never a shared append target --
    two notebooks appending to one Drive file can interleave and corrupt it."""
    run_id = run_id or new_run_id()
    freeze_hash = freeze_hash or load_manifest()['content_sha256_16']
    d = pd.DataFrame(rows)
    d['tier'] = tier; d['freeze_hash'] = freeze_hash; d['run_id'] = run_id
    d['notebook'] = notebook
    path = f'{_OUT}/metrics/metrics_{notebook}_tier{tier}_{run_id}.csv'
    d.to_csv(path, index=False)
    return path

def done_marker(tag):
    _need_config(); return f'{_OUT}/ckpt/DONE_{tag}.json'

def is_done(tag):
    return os.path.exists(done_marker(tag))

def mark_done(tag, info=None):
    with open(done_marker(tag), 'w') as f:
        json.dump(info or {'at': datetime.datetime.now().isoformat()}, f)

def banner(msg):
    print('\n' + '=' * 70); print(msg); print('=' * 70)

print(f'phish_common v{MODULE_VERSION} loaded')
