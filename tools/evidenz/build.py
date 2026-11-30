# -*- coding: utf-8 -*-
"""Erzeugt den Evidenz-Browser (eine HTML-Datei mit eingebetteten Daten) und den Auszug für die Belegansicht des Leitfadens.

Die Evidenzdatenbank wird nur gelesen. In die Ausgabe geht ein schlanker Auszug ohne Herkunfts- und Prüfketten.
Aus der Validierungsevidenz gehen nur die kodierten Befunde in die Ausgabe, keine wörtlichen Belege und keine Gesprächsdaten.
Aufruf siehe LIESMICH.md.
"""
import argparse, collections, csv, datetime, glob, json, os, re

ap = argparse.ArgumentParser()
ap.add_argument('--db', required=True, help='Evidenzdatenbank.json')
ap.add_argument('--vorlage', required=True, help='template.html')
ap.add_argument('--aus', required=True, help='Ausgabe: Evidenz-Browser als HTML')
ap.add_argument('--kodierbuch', help='Kodierbuch als CSV (Kürzel, Name, Bereich, Definition, Ausprägungen)')
ap.add_argument('--leitfaden', help='leitfaden.json, erzeugt mit leitfaden.js aus index.html')
ap.add_argument('--rueckfuehrung', help='rueckfuehrung_lf15.json: Massnahmen mit Prinzip, Fragen und Belegen (Anhang E der Arbeit)')
ap.add_argument('--validierung', help='Validierungsevidenz als JSON')
ap.add_argument('--belege', help='Ausgabe: belege.js für die Belegansicht des Leitfadens')
A = ap.parse_args()

j = json.load(open(A.db, encoding='utf-8'))
E = j['evidenzeinheiten']
M = j['metadaten']
order = {'Etabliert': 0, 'Experte': 1, 'AI-First': 2}
faelle = sorted({(e['fall_id'], e['interview_id'], e['fallgruppe']) for e in E}, key=lambda x: (order[x[2]], x[0]))
codes = sorted({c['code_id'] for e in E for c in e['codes']})
ff = sorted({f for e in E for f in (e['forschungsfragen'] or [])})
fidx = {f[0]: i for i, f in enumerate(faelle)}
rows = []
for e in sorted(E, key=lambda e: (fidx[e['fall_id']], e['evidenz_id'])):
    assert e['datensatzstatus'] == 'aktiv'
    rows.append({
        'id': e['evidenz_id'], 'i': e['interview_id'], 'f': e['fall_id'], 'g': e['fallgruppe'],
        'p': e['aussage_paraphrase'], 't': e['interpretation'],
        'c': [[c['code_id'], c.get('auspraegung') or ''] for c in e['codes']],
        'a': [a for q in e['quellen'] for a in (q.get('absatz_ids') or [])],
        'u': e['unsicherheiten'] or [], 'x': e['gegenbelege'] or [], 'ff': e['forschungsfragen'] or [],
    })
byid = {r['id']: r for r in rows}

# ---------- Aussagen und Massnahmen der Schlussfassung mit ihren Belegen
aus, mas, kb, names, hinweis_zuordnung, fassung = [], [], {}, {}, '', ''
if A.kodierbuch:
    ZC = list(csv.DictReader(open(A.kodierbuch, encoding='utf-8-sig')))
    kb = {r['Kürzel']: {'n': r['Name'], 'b': r['Bereich'], 'd': r['Definition'], 'a': r['Ausprägungen']} for r in ZC}
    assert set(kb) == set(codes), set(kb) ^ set(codes)
    names = {k: v['n'] for k, v in kb.items()}
if A.leitfaden and A.rueckfuehrung:
    L = json.load(open(A.leitfaden, encoding='utf-8')); R = json.load(open(A.rueckfuehrung, encoding='utf-8'))
    fassung = 'Schlussfassung LF15'
    hinweis_zuordnung = ('Die Belege je Massnahme stammen aus der Rückführungstabelle der Arbeit (Anhang E). Je Prinzip stehen die Belege seiner Massnahmen. '
                         'Die Zahl der Gespräche je Zusammenhang und Prinzip stammt aus der Auszählung der Evidenzstärke in der Arbeit. '
                         'Die Listen der Einheiten zu dieser Auszählung sind hier noch nicht hinterlegt, deshalb führt der Kernbefund und führen die Zusammenhänge keine einzelnen Belege.')
    def refs(ids):
        out = []
        for i in ids:
            assert i in byid, i
            if not any(x[2] == [i] for x in out): out.append(['%s %s' % (byid[i]['f'], i), 0, [i], 0])
        return sorted(out, key=lambda x: (fidx[byid[x[2][0]]['f']], x[2][0]))
    rm = {m['id']: m for m in R}
    pm = collections.defaultdict(list)
    for hf, f in sorted(L['HF'].items(), key=lambda x: int(x[0])):
        for n, text in enumerate(f['m'], 1):
            m = rm.pop('%s-%d' % (hf, n))
            assert int(m['prinzip'][1:]) in f['p'], m
            mas.append({'id': m['id'], 't': m['titel'], 'm': text, 'p': [m['prinzip']], 'hf': int(hf), 'fr': m['fragen'], 'r': refs(m['belege']), 'h': ''})
            pm[m['prinzip']] += m['belege']
    assert not rm, rm
    offen = 'Die Liste der Einheiten aus der Auszählung der Evidenzstärke ist noch nicht hinterlegt.'
    aus.append({'k': 'Kernbefund', 't': 'Kernbefund', 'w': L['kern'], 'r': [], 'offen': offen})
    for z in L['ZUS']:
        aus.append({'k': 'Zusammenhang %d' % z['n'], 't': ('Voraussetzung' if z.get('v') else 'Zusammenhang %d' % z['n']), 'kurz': ('V' if z.get('v') else 'Z%d' % z['n']), 'art': 'z',
                    'w': z['t'], 'x': z['a'], 'z': 'Gespräche: %d weit, %d streng' % (z['g'], z['gs']), 'r': [], 'offen': offen})
    for n, text in enumerate(L['P'], 1):
        k = 'P%d' % n; titel, _, rest = text.partition('. ')
        aus.append({'k': k, 't': k, 'kurz': k, 'art': 'p', 'w': titel + '.', 'x': rest, 'b': L['EV'][str(n)]['k'], 'bl': 'Befund aus den Gesprächen',
                    'z': 'Gespräche: %d weit' % L['EV'][str(n)]['g'], 'rl': 'Belege der Massnahmen dieses Prinzips', 'r': refs(pm[k])})
    allr = [x for m in mas for x in m['r']]
    print(len(aus), 'Aussagen,', len(mas), 'Massnahmen (davon', sum(1 for m in mas if not m['r']), 'ohne Beleg),', len(allr), 'Verweise auf', len({x[2][0] for x in allr}), 'Einheiten aus', len({byid[x[2][0]]['i'] for x in allr}), 'Gesprächen')

# ---------- Validierungsevidenz: nur kodierte Befunde, keine wörtlichen Belege, keine Gesprächsdaten
val = None
if A.validierung:
    V = json.load(open(A.validierung, encoding='utf-8'))
    fall = {i: 'V-%02d' % n for n, i in enumerate(sorted({d['interview_id'] for d in V['datensaetze']}), 1)}
    idmap = {}
    def vid(x):
        return re.sub(r'ID\d+', lambda m: fall['ID-' + m.group(0)[2:]].replace('-', ''), x)
    def sauber(t):
        return re.sub(r'ID-?\d{2}', lambda m: fall.get('ID-' + m.group(0)[-2:], 'Gespräch'), t or '')
    vd = []
    for d in V['datensaetze']:
        assert d['pruefstatus'] == 'MENSCHLICH_FREIGEGEBEN'
        vd.append({'id': vid(d['id']), 'typ': d['typ'], 'f': fall[d['interview_id']], 'k': d['kriterium'], 'fr': d['frage'] or '', 'a': sauber(d['aussage']),
                   'u': d['urteil_code'] or '', 'iw': sauber(d['indiz_wert']), 'o': d['ort_typ'] or '', 'od': sauber(d['ort_detail']), 'ae': d['aenderungsart'] or '',
                   'ex': d['explizitheit'] or '', 'aw': d['auswertbarkeit'], 'un': sauber(d['unsicherheit']), 'bz': [vid(x) for x in d['bezugs_ids'] or []]})
    vm = V['metadaten']
    val = {'stand': '%s vom %s' % (vm['datenstand'], datetime.datetime.fromisoformat(vm['erstellt_am'][:19]).strftime('%d.%m.%Y')), 'd': vd, 'faelle': sorted(fall.values())}
    print('Validierung:', len(vd), 'Datensätze aus', len(fall), 'Gesprächen;', dict(collections.Counter(d['typ'] for d in vd)))

erstellt = datetime.datetime.fromisoformat(M['erstellt_am'].replace('Z', '+00:00')).strftime('%d.%m.%Y')
grenzen = [
    'Die Paraphrasen stammen aus geglätteten Kodierfassungen. Es sind keine audioverifizierten Zitate.',
    'Jedes Gespräch wurde in zwei getrennten Läufen mit KI-Unterstützung kodiert und danach konsolidiert. Die beiden Läufe sind zwei Lesarten desselben Gesprächs, keine unabhängigen Quellen.',
    'Die Konsolidierung ist je Gespräch von einem Mitglied des Autorenteams freigegeben. Nicht jede einzelne Einheit ist einzeln von einem Menschen geprüft.',
    'Eine Reliabilitätskennzahl ist nicht berechnet.',
    'Die Zahl der Einheiten je Code ist kein Mass für das Gewicht eines Befunds. Die Arbeit gewichtet nach Relevanz und Kontrast.',
]
data = {
    'stand': f"{M['datenstand']} vom {erstellt}, Schema {M['schema_version']}, Kodierbuch {M['methodenstand']['kodierbuch']}",
    'fassung': fassung, 'hinweis': hinweis_zuordnung,
    'faelle': [{'f': f, 'i': i, 'g': g} for f, i, g in faelle], 'codes': codes, 'codenamen': names, 'ff': ff,
    'grenzen': grenzen, 'e': rows, 'aus': aus, 'mas': mas, 'kb': kb, 'val': val,
}

# ---------- Auszug für die Belegansicht des Leitfadens
if A.belege and aus:
    GNAME = {'Etabliert': 'Etablierte Unternehmen', 'Experte': 'Experten', 'AI-First': 'AI-First Firms'}
    igr = {f[1]: f[2] for f in faelle}
    def pick(rf, n):
        cand = []
        for x in rf:
            if x[1] != 0: continue
            for u in x[2]:
                r = byid[u]
                if r in cand or len(r['p']) > 340 or re.search(r'ungeprüfte Zuordnung|Originalstelle|vorgeschlagen|ß|–|—', r['p']): continue
                cand.append(r)
        out = []
        for key in ('g', 'i', 'id'):          # zuerst je Gruppe eine, dann je Gespräch, dann auffüllen
            for r in cand:
                if len(out) < n and r not in out and all(r[key] != o[key] for o in out): out.append(r)
        return [{'f': r['f'], 'g': GNAME[r['g']], 't': r['p']} for r in out]
    bel = {}
    for a in aus:
        if not a['r']: continue
        st = [x for x in a['r'] if not x[3]]; ein = [x for x in a['r'] if x[3]]
        ids = sorted({byid[u]['i'] for x in st for u in x[2]})
        bel[a['k']] = {'w': a['w'], 'b': a.get('b') or a.get('x') or '', 'n': len(st), 'i': len(ids), 'u': sum(1 for x in st if x[1] == 0),
                       'gr': [GNAME[g] for g in ('Etabliert', 'Experte', 'AI-First') if g in {igr[i] for i in ids}],
                       'e': len(ein), 'p': pick(st, 3), 'x': pick(ein, 1), 'h': a.get('rl', ''), 'z': a.get('z', '')}
    js = 'window.RF_BELEGE=' + json.dumps({'stand': data['stand'], 'fassung': fassung, 'aus': bel}, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + ';\n'
    open(A.belege, 'w', encoding='utf-8').write(js)
    print('Belegansicht:', len(bel), 'Aussagen,', sum(len(v['p']) + len(v['x']) for v in bel.values()), 'Paraphrasen,', len(js), 'Zeichen; ohne Paraphrase:', [k for k, v in bel.items() if not v['p']])

blob = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
html = open(A.vorlage, encoding='utf-8').read()
assert html.count('/*DATA*/null') == 1
open(A.aus, 'w', encoding='utf-8').write(html.replace('/*DATA*/null', blob))
print(len(rows), 'Einheiten,', len(faelle), 'Fälle,', len(codes), 'Codes,', sum(len(r['c']) for r in rows), 'Zuordnungen;', len(html) + len(blob), 'Zeichen')
