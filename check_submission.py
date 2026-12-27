"""Replay the submitted questions and compare exact outputs to the reviewed CSV."""
import csv
from engine import Assistant, BASE


def main():
    path = BASE / 'runs' / 'Pagewise-Harshith-Punna-25-Questions.csv'
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 25 or len({r['Question'] for r in rows}) != 25:
        raise ValueError('Expected 25 distinct questions')
    app = Assistant()
    changed = []
    for mode in ('Dense', 'Hybrid'):
        score = 0
        for r in rows:
            output = app.ask(r['Question'], hybrid=mode == 'Hybrid')
            sources = output.get('sources', [output])
            pages = ' | '.join(str(x['page'] or '') for x in sources)
            excerpts = '\n\n'.join(x['answer'] for x in sources)
            cited = all(not x['page'] or x['answer'] in ' '.join(app.pages[x['page']])
                        for x in sources)
            if pages != r[mode+' page'] or excerpts != r[mode+' answer'] or not cited:
                changed.append((mode, r['Case']))
                continue
            score += int(r[mode+' score'])
        print(mode, 'saved passes reproduced:', score, '/', len(rows))
    if changed:
        raise SystemExit(f'Review changed outputs before rescoring: {changed}')
    print('All 50 responses and citations match the reviewed sheet.')


if __name__ == '__main__':
    main()
