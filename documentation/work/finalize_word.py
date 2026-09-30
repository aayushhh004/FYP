"""Update Word fields, export a review PDF and inspect pagination using Word."""
from pathlib import Path
import json
import win32com.client

ROOT=Path(__file__).resolve().parents[2]
FILE=ROOT/'documentation/WorkBloom_FYP_Report_Aayush_Bajagain.docx'
word=win32com.client.DispatchEx('Word.Application')
word.Visible=False
word.DisplayAlerts=0
doc=None
try:
    doc=word.Documents.Open(str(FILE),ConfirmConversions=False,ReadOnly=False,AddToRecentFiles=False)
    doc.Repaginate()
    print('Opened. Pages before fields:',doc.ComputeStatistics(2),flush=True)
    # Document-specific typography for APA reference titles and journal metadata.
    terms=[
        'Are your employees burning out?',
        'Journal of Applied Psychology, 86',
        'Journal of Machine Learning Research, 12',
        'Cross-validation: Evaluating estimator performance.',
        'Ensembles: Gradient boosting, random forests, bagging, voting, stacking.',
        'Metrics and scoring: Quantifying the quality of predictions.',
        'Burn-out an “occupational phenomenon”: International Classification of Diseases.',
        'Write-ahead logging.',
        'Quick start.',
    ]
    for para in doc.Paragraphs:
        if str(para.Style)=='Reference':
            for term in terms:
                r=para.Range.Duplicate
                if r.Find.Execute(FindText=term,Forward=True,Wrap=0): r.Font.Italic=True
            if para.Range.Text.startswith('FastAPI contributors.'):
                r=para.Range.Duplicate
                if r.Find.Execute(FindText='FastAPI.',Forward=True,Wrap=0): r.Font.Italic=True
    doc.Fields.Update()
    doc.Repaginate()
    for toc in doc.TablesOfContents: toc.Update()
    doc.Repaginate()
    for toc in doc.TablesOfContents: toc.UpdatePageNumbers()
    for section in doc.Sections:
        for footer in section.Footers: footer.Range.Fields.Update()
    doc.Save()
    doc.ExportAsFixedFormat(str(FILE.with_suffix('.pdf')),17,OpenAfterExport=False)
    page_count=doc.ComputeStatistics(2)
    pages=[]
    for n in range(1,page_count+1):
        start=doc.GoTo(What=1,Which=1,Count=n).Start
        end=doc.GoTo(What=1,Which=1,Count=n+1).Start if n<page_count else doc.Content.End
        r=doc.Range(start,end)
        text=r.Text.replace('\r','\n').replace('\x07',' | ')
        pages.append({'physical_page':n,'text':text,'images':r.InlineShapes.Count})
    (FILE.parent/'work/page_audit.json').write_text(json.dumps(pages,indent=2,ensure_ascii=False),encoding='utf-8')
    (FILE.parent/'work/word_validation.json').write_text(json.dumps({'pages':page_count,'words_word':doc.ComputeStatistics(0),'sections':doc.Sections.Count,'toc_fields':doc.TablesOfContents.Count,'tables':doc.Tables.Count,'inline_images':doc.InlineShapes.Count},indent=2),encoding='utf-8')
    print('FINAL',page_count,'pages;',doc.TablesOfContents.Count,'contents fields;',doc.InlineShapes.Count,'images.',flush=True)
    # Export selected pages as Windows metafile images for visual inspection.
    try:
        from PIL import Image
        from io import BytesIO
        doc.ActiveWindow.View.Type=3
        preview=FILE.parent/'work/previews'; preview.mkdir(exist_ok=True)
        candidates=[1,3,6,10,15,20,25,30,35,40,45,50,55,60,65,70,page_count]
        for n in sorted(set(x for x in candidates if x<=page_count)):
            page=doc.ActiveWindow.Panes(1).Pages.Item(n)
            emf=bytes(page.EnhMetaFileBits)
            (preview/f'page-{n:02}.emf').write_bytes(emf)
            with Image.open(BytesIO(emf)) as im:
                im.load(dpi=110)
                im.convert('RGB').save(preview/f'page-{n:02}.png')
        print('Previews saved.',flush=True)
    except Exception as exc:
        print('Preview export:',type(exc).__name__,str(exc),flush=True)
finally:
    if doc is not None: doc.Close(SaveChanges=False)
    word.Quit()
