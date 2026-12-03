"""Synchronize existing speaker-script prose from slide asides; preserve DOCX styling.

Run from the repository root with python-docx installed. This presentation-only
utility never imports analysis code or writes analytical outputs.
"""
from pathlib import Path
import html
import math
import re
from docx import Document

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / 'presentation'
path = P / 'Group14_Presentation_Script.docx'
doc = Document(path)


def set_text(paragraph, text):
    # Retain paragraph properties and all run properties; these edited body
    # paragraphs use a single character style. Never assign paragraph.text.
    if not paragraph.runs:
        raise ValueError('Expected existing formatted text')
    props = {str(r._r.rPr.xml) if r._r.rPr is not None else ''
             for r in paragraph.runs if r.text}
    if len(props) > 1:
        raise ValueError('Mixed formatting requires a span-specific edit: ' + paragraph.text)
    paragraph.runs[0].text = text
    for run in paragraph.runs[1:]:
        run.text = ''


def aside(slug):
    source = (P / 'slides' / (slug + '.html')).read_text()
    return html.unescape(re.sub('<[^>]+>', '', re.search(r'<aside>(.*?)</aside>', source, re.S)[1]))


# Verify the original script's stable structure before replacing its body prose.
assert len(doc.paragraphs) == 56
assert doc.paragraphs[13].text.startswith('Slide 1')
assert doc.paragraphs[54].text.startswith('Slide 14')
original_names = sum(p.text.count('[Name]') for p in doc.paragraphs)
set_text(doc.paragraphs[15], aside('cover').removeprefix('Hello, we are Group 14. '))
for i, slug in {17:'problem', 19:'data', 24:'pipeline', 26:'target', 28:'models',
                33:'checks', 35:'results', 40:'reversion', 42:'watchlist',
                51:'newbrands', 53:'limits', 55:'close'}.items():
    set_text(doc.paragraphs[i], aside(slug))
set_text(doc.paragraphs[36], 'Hand-over: The image comparison showed no demonstrated gain. [Name] will now explain the index result and how to read the watchlist.')
set_text(doc.paragraphs[39], 'Slide 9 · The exploratory index did not validate')
# Keep the existing split around the demo cue and both paragraph formats.
sentences = aside('dashboard').split('. ')
set_text(doc.paragraphs[44], '. '.join(sentences[:2]) + '.')
set_text(doc.paragraphs[46], '. '.join(sentences[2:]))
set_text(doc.paragraphs[45], '[Open the corrected local dashboard. Click Fortnum & Mason, then Aesop to show its caution. Switch back to the slides. Use the public page only after the corrected version is released and checked.]')
set_text(doc.paragraphs[8], 'Speaker 4: open the corrected local dashboard before recording. The existing public Pages site works, but these local changes are not published until reviewed.')
# Timing is an explicit estimate, never a claim that rehearsal occurred.
parts = [([14,15,17,19,20],12,'Slides 1–3 · Opening, problem and data'),
         ([24,26,28,29],22,'Slides 4–6 · Pipeline, target and models'),
         ([33,35,36],31,'Slides 7–8 · Checks and main result'),
         ([40,42,44,46,47],38,'Slides 9–11 · Index results, watchlist and dashboard demo'),
         ([51,53,55],49,'Slides 12–14 · New brands, limits and conclusion')]
seconds = []
for i,(indices,header,label) in enumerate(parts):
    words = sum(len(doc.paragraphs[k].text.split()) for k in indices)
    duration = math.ceil(words / 150 * 60) + (40 if i == 3 else 0)
    seconds.append(duration)
    time = f'{duration//60}:{duration%60:02d}'
    set_text(doc.paragraphs[header], f'{label} · estimated {time} ({words} spoken words' + (', plus 40-second demo)' if i == 3 else ')'))
    cell = doc.tables[0].rows[i+1].cells[3]
    set_text(cell.paragraphs[0], f'about {time}' + (' incl. demo' if i == 3 else ''))
# Existing content-column descriptor also follows the corrected story.
cell = doc.tables[0].rows[4].cells[2]
set_text(cell.paragraphs[0], 'Index results, watchlist and dashboard demo')
total = sum(seconds)
set_text(doc.paragraphs[3], f'Estimated total {total//60}:{total%60:02d} at 150 spoken words/minute, including a 40-second demo. Rehearse within 10 minutes; transitions and actual delivery may take longer.')
assert sum(p.text.count('[Name]') for p in doc.paragraphs) == original_names
# Preserve all named member placeholders and the original layout/styles.
doc.save(path)
print(f'Script synchronized: {total//60}:{total%60:02d} estimated; member placeholders unchanged.')
