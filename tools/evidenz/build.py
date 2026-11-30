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
ap.add_argument('--zulieferung', help='Ordner mit den CSV 1 bis 5 des Autorenteams (Zuordnung zu Fassung 14)')
ap.add_argument('--leitfaden', help='leitfaden.json, erzeugt mit leitfaden.js aus index.html')
ap.add_argument('--ueberleitung', help='ueberleitung_lf15.json')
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

# ---------- Zulieferung des Autorenteams und Überleitung auf die Fassung des Leitfadens
aus, mas, kb, names, hinweis_zuordnung, fassung = [], [], {}, {}, '', ''
if A.zulieferung:
    def rd(n):
        return list(csv.DictReader(open(glob.glob(os.path.join(A.zulieferung, '*%d_*.csv' % n))[0], encoding='utf-8-sig')))
    ZA, ZB, ZC, ZM, ZP = (rd(i) for i in range(1, 6))
    units = collections.defaultdict(list)
    for r in rows:
        for a in r['a']:
            units[a].append(r['id'])
    cover = json.dumps(j['fallabdeckung'], ensure_ascii=False)
    def norm(x):
        m = re.match(r'ID (\d{2}) P(\d{4})$', x.strip()); assert m, x
        return 'ID-%s-P%s' % m.groups()
    SN = {'Evidenzeinheit': 0, 'Nachbarabsatz hat Evidenzeinheit': 1, 'nur Indikator oder Abdeckung': 2, 'nicht in der Datenbank': 3}
    geliefert = {norm(r['Belegstelle']): SN[r['Status in Evidenzdatenbank L002']] for r in ZP}
    def nachbarn(k, w):
        i, n = k[:5], int(k[-4:])
        return sorted({u for o in range(-w, w + 1) if o for u in units.get('%s-P%04d' % (i, n + o), [])})
    def status(k):
        """0 Evidenzeinheit, 1 Nachbarabsatz, 2 ohne aktive Evidenzeinheit, 3 nicht in der Datenbank. Massgeblich ist die Prüfung des Autorenteams, wo sie vorliegt."""
        if k in units: return 0, units[k]
        st = geliefert.get(k)
        if st is None:
            st = 1 if nachbarn(k, 1) else (2 if k in cover else 3)
        if st == 1:
            nb = nachbarn(k, 1) or nachbarn(k, 2)
            assert nb, k
            return 1, nb
        return st, []
    abw = [k for k, st in geliefert.items() if (st == 0) != (k in units)]
    print('Status laut Zulieferung gegen diesen Datenstand: Abweichungen', len(abw), abw[:8])
    def refs(stellen, rolle=0):
        out, seen = [], set()
        for k in stellen:
            if k in seen: continue
            seen.add(k); st, ids = status(k)
            out.append([k, st, ids, rolle])
        return sorted(out, key=lambda x: x[0])
    split = lambda cell: [norm(y) for y in cell.split(';') if y.strip()]
    alt = collections.defaultdict(lambda: {0: [], 1: []})          # Aussagen der Fassung 14
    for r in ZA:
        alt[r['Aussage']][{'stützt': 0, 'schränkt ein': 1}[r['Rolle']]] += split(r['Belegstellen'])
    altbeg = {r['Aussage']: r for r in ZB}
    altm = {r['Massnahme']: split(r['Belegstellen']) for r in ZM}
    def am(prefix):
        hit = [k for k in altm if k.startswith(prefix)]
        assert len(hit) == 1, (prefix, hit)
        return altm[hit[0]]
    kb = {r['Kürzel']: {'n': r['Name'], 'b': r['Bereich'], 'd': r['Definition'], 'a': r['Ausprägungen']} for r in ZC}
    assert set(kb) == set(codes), set(kb) ^ set(codes)
    names = {k: v['n'] for k, v in kb.items()}

    if A.leitfaden and A.ueberleitung:
        L = json.load(open(A.leitfaden, encoding='utf-8')); U = json.load(open(A.ueberleitung, encoding='utf-8'))
        fassung = L.get('fassung', '')
        hinweis_zuordnung = ('Die Zuordnung der Belegstellen stammt aus der Zulieferung des Autorenteams zu Fassung 14 und ist nach dem Inhalt der Massnahmen '
                             'auf die Schlussfassung übergeleitet. Der Leitfaden nennt je Prinzip und Zusammenhang die Zahl der Gespräche nach der weiten Zählung der Arbeit. '
                             'Diese Zahl ist höher als die Zahl der hier einzeln aufgeführten Gespräche.')
        # Massnahmen der Schlussfassung
        pm = collections.defaultdict(list)
        for hf, f in sorted(L['HF'].items(), key=lambda x: int(x[0])):
            for n, text in enumerate(f['m'], 1):
                key = '%s-%d' % (hf, n)
                p = U['prinzip_der_massnahme'].get(key) or ('P%d' % f['p'][0] if len(f['p']) == 1 else None)
                assert p, key
                st = [s for pre in U['massnahmen'].get(key, []) for s in am(pre)]
                r = refs(st)
                mas.append({'id': key, 'm': text, 'p': [p], 'hf': int(hf), 'r': r, 'h': '' if r else 'keine Belegstelle zugeordnet'})
                pm[p] += st
        for p, pres in U['prinzip_ohne_massnahme'].items():
            for pre in pres: pm[p] += am(pre)
        for pre in U['nicht_uebergeleitet']: am(pre)
        benutzt = {pre for v in list(U['massnahmen'].values()) + list(U['prinzip_ohne_massnahme'].values()) for pre in v} | set(U['nicht_uebergeleitet'])
        offen = [k for k, v in altm.items() if v and not any(k.startswith(b) for b in benutzt)]
        assert not offen, offen
        # Aussagen der Schlussfassung
        aus.append({'k': 'Kernbefund', 't': 'Kernbefund', 'w': L['kern'], 'b': altbeg['Kernbefund']['Begründung'], 'bl': 'Begründung',
                    'r': refs(alt['Kernbefund'][0]) + refs(alt['Kernbefund'][1], 1)})
        for z in L['ZUS']:
            k = 'Zusammenhang %d' % z['n']; u = U['aussagen'][k]
            if 'wie' in u:
                st, ein = pm[u['wie']], []
            else:
                st = [s for a in u['alt'] for s in alt[a][0]]; ein = [s for a in u['alt'] for s in alt[a][1]]
            aus.append({'k': k, 't': ('Voraussetzung' if z.get('v') else k), 'kurz': ('V' if z.get('v') else 'Z%d' % z['n']), 'art': 'z',
                        'w': z['t'], 'x': z['a'], 'r': refs(st) + refs([s for s in ein if s not in st], 1)})
        for n, text in enumerate(L['P'], 1):
            k = 'P%d' % n; titel, _, rest = text.partition('. ')
            ein = [s for a in U['aussagen'][k]['einschraenkend_aus'] for s in alt[a][1]]
            aus.append({'k': k, 't': k, 'kurz': k, 'art': 'p', 'w': titel + '.', 'x': rest, 'b': L['EV'][str(n)]['k'], 'bl': 'Befund aus den Gesprächen',
                        'r': refs([s for s in pm[k] if s not in ein]) + refs(ein, 1)})
    else:
        # Fassung 14, unverändert nach der Zulieferung
        for r in ZA:
            k = r['Aussage']; rolle = {'stützt': 0, 'schränkt ein': 1}[r['Rolle']]
            cur = next((a for a in aus if a['k'] == k), None)
            if not cur:
                z = k.startswith('Zusammenhang')
                cur = {'k': k, 't': k, 'kurz': k.replace('Zusammenhang ', 'Z'), 'art': 'z' if z else ('p' if k.startswith('P') else ''),
                       'w': altbeg[k]['Wortlaut'], 'b': altbeg[k]['Begründung'], 'bl': 'Begründung', 'r': []}
                aus.append(cur)
            cur['r'] += refs(split(r['Belegstellen']), rolle)
        for r in ZM:
            mas.append({'id': '', 'm': r['Massnahme'], 'p': [x.strip() for x in r['Prinzip'].split(',')], 'r': refs(split(r['Belegstellen'])), 'h': r['Hinweis']})
    allr = [x for a in aus for x in a['r']] + [x for m in mas for x in m['r']]
    print(len(aus), 'Aussagen,', len(mas), 'Massnahmen (davon', sum(1 for m in mas if not m['r']), 'ohne Belegstelle),', len(allr), 'Verweise; Status', dict(collections.Counter(x[1] for x in allr)))
    for a in aus:
        st = [x for x in a['r'] if not x[3]]
        print('  %-15s %2d Stellen, %2d mit Einheit, %2d Gespräche, %d einschränkend' % (a['k'], len(st), sum(1 for x in st if x[1] == 0), len({x[0][:5] for x in st}), len(a['r']) - len(st)))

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
        st = [x for x in a['r'] if not x[3]]; ein = [x for x in a['r'] if x[3]]
        ids = sorted({x[0][:5] for x in st})
        bel[a['k']] = {'w': a['w'], 'b': a.get('b') or a.get('x') or '', 'n': len(st), 'i': len(ids), 'u': sum(1 for x in st if x[1] == 0),
                       'gr': [GNAME[g] for g in ('Etabliert', 'Experte', 'AI-First') if g in {igr[i] for i in ids}],
                       'e': len(ein), 'p': pick(st, 3), 'x': pick(ein, 1)}
    js = 'window.RF_BELEGE=' + json.dumps({'stand': data['stand'], 'fassung': fassung, 'aus': bel}, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + ';\n'
    open(A.belege, 'w', encoding='utf-8').write(js)
    print('Belegansicht:', len(bel), 'Aussagen,', sum(len(v['p']) + len(v['x']) for v in bel.values()), 'Paraphrasen,', len(js), 'Zeichen; ohne Paraphrase:', [k for k, v in bel.items() if not v['p']])

blob = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
html = open(A.vorlage, encoding='utf-8').read()
assert html.count('/*DATA*/null') == 1
open(A.aus, 'w', encoding='utf-8').write(html.replace('/*DATA*/null', blob))
print(len(rows), 'Einheiten,', len(faelle), 'Fälle,', len(codes), 'Codes,', sum(len(r['c']) for r in rows), 'Zuordnungen;', len(html) + len(blob), 'Zeichen')
