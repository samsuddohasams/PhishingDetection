#!/usr/bin/env python3
"""Add `pair_neither_discriminates` to the tagged corpus.

Run this in Colab AFTER 06_freeze.ipynb, in a cell of its own. It adds one
column and changes no email text, so the content hash is unaffected -- the
hash is computed over concatenated email text, not over the metadata columns.

Then re-run cell 7 of 12_statistics.ipynb with STRICT = True.
"""
import json, pandas as pd

DRIVE = '/content/drive/MyDrive/phishing_v2'
FULL  = f'{DRIVE}/dataset_v3_full_tagged.csv'

df = pd.read_csv(FULL)
M  = df[df.arm == 'matched'].copy()

def pair_status(g, col):
    """discriminates / flags_both / clears_both / inverted, per pair."""
    w = g.pivot_table(index='pair_id', columns='label', values=col,
                      aggfunc='first').dropna()
    ph, lg = w['phishing'], w['legitimate']
    out = pd.Series('inverted', index=w.index)
    out[(ph == 'phishing')   & (lg == 'legitimate')] = 'discriminates'
    out[(ph == 'phishing')   & (lg == 'phishing')]   = 'flags_both'
    out[(ph == 'legitimate') & (lg == 'legitimate')] = 'clears_both'
    return out

phi = pair_status(M, 'phi_label')
gpt = pair_status(M, 'gpt_label')
st  = pd.DataFrame({'phi': phi, 'gpt': gpt}).dropna()

both    = (st.phi == 'discriminates') & (st.gpt == 'discriminates')
neither = (st.phi != 'discriminates') & (st.gpt != 'discriminates')

df['pair_neither_discriminates'] = df.pair_id.map(neither)

print(f'matched pairs                  : {len(st)}')
print(f'both discriminate              : {int(both.sum())}  ({both.mean():.3f})')
print(f'at least one fails (current tag): {int((~both).sum())}  ({(~both).mean():.3f})')
print(f'NEITHER discriminates (strict) : {int(neither.sum())}  ({neither.mean():.3f})')
print()
print('cross-tab of per-pair outcomes:')
print(pd.crosstab(st.phi, st.gpt))

df.to_csv(FULL, index=False)
print(f'\nwrote {FULL} with the new column. Email text unchanged, so the')
print('content hash still holds. Re-run cell 7 of 12_statistics with STRICT=True.')
