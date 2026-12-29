"""Build a standalone, private Lee County review desk from existing CSV files."""
from pathlib import Path
import argparse
import base64
import csv
import hashlib
import json
import re


def read(folder, filename):
    with (folder / filename).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def build(folder, report, output, campaign=None):
    buyers = {}
    for row in read(folder, 'Individual-name-matches.csv'):
        ref = row['Reference'].strip()
        if not 1 <= int(row['Observed purchases']) <= 2:
            continue
        if not re.fullmatch('I[0-9]+', ref) or ref in buyers:
            raise ValueError(f'Invalid or repeated reference {ref}')
        buyers[ref] = dict(id=ref, name=row['Roll name • confirm deed grantee'],
                           count=int(row['Observed purchases']), sales=[],
                           license=row['FL real estate license candidate'],
                           flag=row['Action'])
    seen = set()
    for row in read(folder, 'Sale-evidence.csv'):
        ref = row['Reference']
        if ref not in buyers:
            continue
        if row['Type'] != 'Individual' or not row['Recorded instrument'] or row['Recorded instrument'] in seen:
            raise ValueError(f'Check instrument at {ref}')
        seen.add(row['Recorded instrument'])
        buyers[ref]['sales'].append(dict(case=row['Sale case'], date=row['Date'],
            site=row['Auction site'], city=row['City'], spelling=row['Record spelling'],
            folio=row['Folio'], instrument=row['Recorded instrument'], strap=row['Roll STRAP'],
            parcel=row['Auction parcel'], auction=row['SaleRolls result'],
            county=row['County record'], layer=row['County sales layer']))
    if not buyers or any(len(b['sales']) != b['count'] for b in buyers.values()):
        raise ValueError('Missing buyers or inconsistent sale counts')
    existing = read(folder, 'Business-emails-and-sends.csv')
    prior = [hashlib.sha256(r['Published business email'].strip().lower().encode()).hexdigest()
             for r in existing if r['Published business email'].strip()]
    pdf = report.read_bytes()
    if not pdf.startswith(b'%PDF-'):
        raise ValueError('Expected a PDF')
    data = dict(buyers=list(buyers.values()), prior=prior, filename=report.name,
                report=base64.b64encode(pdf).decode('ascii'))
    if campaign:
        data['campaign'] = json.loads(campaign.read_text(encoding='utf-8'))
    data['key'] = hashlib.sha256(json.dumps(data['buyers'], sort_keys=True).encode()).hexdigest()[:16]
    template = Path(__file__).with_name('workbench.html').read_text(encoding='utf-8')
    output.write_text(template.replace('/*PRIVATE_DATA*/null',json.dumps(data).replace('<', r'\u003c')),encoding='utf-8')
    print(len(buyers), 'buyers,', len(seen), 'observed sales')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder', type=Path)
    p.add_argument('report', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--campaign', type=Path)
    args = p.parse_args()
    build(args.folder, args.report, args.output, args.campaign)
