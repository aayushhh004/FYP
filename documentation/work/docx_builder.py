"""Small dependency-free OOXML report writer. Word updates fields and paginates."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.sax.saxutils import escape
from PIL import Image

NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'

def run(text, bold=False, italic=False, size=None):
    props = ('<w:b/>' if bold else '') + ('<w:i/>' if italic else '')
    if size:
        props += f'<w:sz w:val="{size*2}"/>'
    content = '<w:br/>'.join(f'<w:t xml:space="preserve">{escape(line)}</w:t>' for line in str(text).split('\n'))
    return f'<w:r><w:rPr>{props}</w:rPr>{content}</w:r>'

def field(code, fallback='Update field in Word'):
    return '<w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r><w:r><w:instrText xml:space="preserve"> '+escape(code)+' </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r>'+run(fallback)+'<w:r><w:fldChar w:fldCharType="end"/></w:r>'

class Report:
    def __init__(self):
        self.body=[]; self.images=[]; self.plain=[]; self.figures=[]; self.tables=[]
    def p(self, text='', style='Normal', align=None, before=None, after=None, keep=False, page=False, bold=False, italic=False):
        pr=f'<w:pStyle w:val="{style}"/>'
        if align: pr+=f'<w:jc w:val="{align}"/>'
        if before is not None or after is not None: pr+=f'<w:spacing w:before="{before or 0}" w:after="{after or 0}"/>'
        if keep: pr+='<w:keepNext/>'
        if page: pr+='<w:pageBreakBefore/>'
        self.body.append(f'<w:p><w:pPr>{pr}</w:pPr>{run(text,bold,italic)}</w:p>')
        self.plain.append(text)
    def h(self,text,level=2): self.p(text,f'Heading{level}')
    def chapter(self,n,title): self.h(f'CHAPTER {n}\n{title.upper()}',1)
    def bullet(self,text): self.p('• '+text,'ListText')
    def code(self,text):
        for line in text.split('\n'): self.p(line,'Code')
    def page(self): self.body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
    def toc(self,kind='contents'):
        code={'contents':'TOC \\o "1-3" \\h \\z \\u','figures':'TOC \\t "Figure Caption,1" \\h \\z','tables':'TOC \\t "Table Caption,1" \\h \\z'}[kind]
        self.body.append('<w:p>'+field(code)+'</w:p>')
    def table(self,num,title,headers,rows,widths=None):
        self.p(f'Table {num} {title}','TableCaption',keep=True)
        self.tables.append(f'Table {num} {title}')
        n=len(headers); widths=widths or [8306//n]*n
        xml='<w:tbl><w:tblPr><w:tblW w:w="8306" w:type="dxa"/><w:tblLayout w:type="fixed"/><w:tblBorders>'
        for side in ['top','left','bottom','right','insideH','insideV']: xml+=f'<w:{side} w:val="single" w:sz="4" w:color="B3BCC3"/>'
        xml+='</w:tblBorders><w:tblCellMar><w:top w:w="75" w:type="dxa"/><w:left w:w="90" w:type="dxa"/><w:bottom w:w="75" w:type="dxa"/><w:right w:w="90" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>'
        xml+=''.join(f'<w:gridCol w:w="{w}"/>' for w in widths)+'</w:tblGrid>'
        for idx,row in enumerate([headers]+rows):
            xml+='<w:tr><w:trPr><w:cantSplit/>'+('<w:tblHeader/>' if idx==0 else '')+'</w:trPr>'
            for col,value in enumerate(row):
                xml+=f'<w:tc><w:tcPr><w:tcW w:w="{widths[col]}" w:type="dxa"/>'
                if idx==0: xml+='<w:shd w:fill="E7EDF0"/>'
                xml+='</w:tcPr><w:p><w:pPr><w:pStyle w:val="TableText"/></w:pPr>'+run(value,bold=idx==0)+'</w:p></w:tc>'
            xml+='</w:tr>'
            self.plain.append(' | '.join(str(v) for v in row))
        self.body.append(xml+'</w:tbl>')
        self.p('','Spacer')
    def image(self,filename,num,title,width=5.72,maxheight=6.5):
        path=Path(filename)
        if not path.exists(): raise FileNotFoundError(path)
        with Image.open(path) as im: iw,ih=im.size
        height=width*ih/iw
        if height>maxheight: width*=maxheight/height; height=maxheight
        rid=f'rIdImg{len(self.images)+1}'; ident=len(self.images)+1
        self.images.append((rid,path))
        cx=int(width*914400); cy=int(height*914400)
        self.body.append(f'''<w:p><w:pPr><w:jc w:val="center"/><w:keepNext/><w:spacing w:before="120" w:after="60"/></w:pPr><w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{ident}" name="Figure {num}" descr="{escape(title)}"/><wp:cNvGraphicFramePr/><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="{ident}" name="{escape(path.name)}"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>''')
        self.p(f'Figure {num} {title}','FigureCaption')
        self.figures.append(f'Figure {num} {title}')
    def section(self,kind='prelim',final=False):
        footer={'cover':'rIdFootCover','prelim':'rIdFootPrelim','main':'rIdFootMain'}[kind]
        pg={'cover':'','prelim':'<w:pgNumType w:fmt="lowerRoman" w:start="1"/>','main':'<w:pgNumType w:fmt="decimal" w:start="1"/>'}[kind]
        sect=f'<w:sectPr><w:footerReference w:type="default" r:id="{footer}"/><w:type w:val="nextPage"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="2160" w:header="600" w:footer="720" w:gutter="0"/>{pg}<w:cols w:space="720"/></w:sectPr>'
        self.body.append(sect if final else '<w:p><w:pPr>'+sect+'</w:pPr></w:p>')
    def save(self,path):
        styles=[('Normal','Normal','<w:spacing w:after="120" w:line="360" w:lineRule="auto"/><w:jc w:val="both"/><w:widowControl/>','',None)]
        for i in [1,2,3]:
            pr=f'<w:outlineLvl w:val="{i-1}"/><w:keepNext/><w:keepLines/><w:spacing w:before="{240 if i>1 else 0}" w:after="180" w:line="300" w:lineRule="auto"/>'
            pr+='<w:jc w:val="center"/><w:pageBreakBefore/>' if i==1 else '<w:jc w:val="left"/>'
            styles.append((f'Heading{i}',f'heading {i}',pr,f'<w:b/>{"<w:i/>" if i==3 else ""}<w:sz w:val="{28 if i==1 else 24}"/>','Normal'))
        styles += [
            ('FrontHeading','Front Heading','<w:jc w:val="center"/><w:spacing w:before="0" w:after="280"/><w:keepNext/>','<w:b/><w:sz w:val="28"/>','Normal'),
            ('Cover','Cover','<w:jc w:val="center"/><w:spacing w:line="300" w:lineRule="auto" w:after="180"/>','<w:b/><w:sz w:val="28"/>','Normal'),
            ('CoverSmall','Cover Small','<w:jc w:val="center"/><w:spacing w:line="300" w:lineRule="auto" w:after="140"/>','<w:sz w:val="24"/>','Normal'),
            ('FigureCaption','Figure Caption','<w:jc w:val="center"/><w:spacing w:line="240" w:after="180"/>','<w:i/><w:sz w:val="20"/>','Normal'),
            ('TableCaption','Table Caption','<w:jc w:val="left"/><w:keepNext/><w:spacing w:line="240" w:after="100"/>','<w:b/><w:sz w:val="20"/>','Normal'),
            ('TableText','Table Text','<w:jc w:val="left"/><w:spacing w:line="250" w:after="20"/>','<w:sz w:val="21"/>','Normal'),
            ('Single','Single','<w:spacing w:line="240" w:after="140"/>','','Normal'),
            ('Reference','Reference','<w:ind w:left="720" w:hanging="720"/><w:spacing w:line="240" w:after="160"/><w:jc w:val="left"/>','','Normal'),
            ('ListText','List Text','<w:ind w:left="250" w:hanging="250"/><w:spacing w:line="360" w:after="90"/>','','Normal'),
            ('Code','Code','<w:jc w:val="left"/><w:spacing w:line="240" w:after="30"/><w:shd w:fill="F2F4F5"/>','<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/><w:sz w:val="19"/>','Normal'),
            ('Spacer','Spacer','<w:spacing w:line="100" w:after="0"/>','<w:sz w:val="4"/>','Normal'),
            ('TOC1','toc 1','<w:spacing w:after="90" w:line="240"/>','<w:b/>','Normal'),
            ('TOC2','toc 2','<w:ind w:left="180"/><w:spacing w:after="60" w:line="240"/>','','Normal'),
            ('TOC3','toc 3','<w:ind w:left="360"/><w:spacing w:after="40" w:line="240"/>','<w:sz w:val="22"/>','Normal'),
        ]
        sx=f'<w:styles xmlns:w="{NS}"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="24"/><w:lang w:val="en-GB"/></w:rPr></w:rPrDefault></w:docDefaults>'
        for ident,name,pr,rpr,base in styles:
            sx+=f'<w:style w:type="paragraph" w:styleId="{ident}"'+(' w:default="1"' if ident=='Normal' else '')+f'><w:name w:val="{name}"/>'+ (f'<w:basedOn w:val="{base}"/>' if base else '')+'<w:next w:val="Normal"/><w:qFormat/><w:pPr>'+pr+'</w:pPr><w:rPr>'+rpr+'</w:rPr></w:style>'
        sx+='</w:styles>'
        rx='<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        for rid,typ,target in [('rIdStyles','styles','styles.xml'),('rIdSettings','settings','settings.xml'),('rIdFootCover','footer','footer_cover.xml'),('rIdFootPrelim','footer','footer_prelim.xml'),('rIdFootMain','footer','footer_main.xml')]:
            rx+=f'<Relationship Id="{rid}" Type="{REL}/{typ}" Target="{target}"/>'
        for rid,img in self.images: rx+=f'<Relationship Id="{rid}" Type="{REL}/image" Target="media/{rid}{img.suffix}"/>'
        rx+='</Relationships>'
        ctype='<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'
        for name,typ in [('document','document.main'),('styles','styles'),('settings','settings'),('footer_cover','footer'),('footer_prelim','footer'),('footer_main','footer')]:
            ctype+=f'<Override PartName="/word/{name}.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.{typ}+xml"/>'
        ctype+='<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>'
        namespaces=f'xmlns:w="{NS}" xmlns:r="{REL}" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"'
        with ZipFile(path,'w',ZIP_DEFLATED) as z:
            z.writestr('[Content_Types].xml',ctype)
            z.writestr('_rels/.rels',f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{REL}/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>')
            z.writestr('word/document.xml',f'<w:document {namespaces}><w:body>'+''.join(self.body)+'</w:body></w:document>')
            z.writestr('word/styles.xml',sx)
            z.writestr('word/_rels/document.xml.rels',rx)
            z.writestr('word/settings.xml',f'<w:settings xmlns:w="{NS}"><w:updateFields w:val="true"/><w:defaultTabStop w:val="720"/><w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat></w:settings>')
            for kind in ['cover','prelim','main']:
                z.writestr(f'word/footer_{kind}.xml',f'<w:ftr xmlns:w="{NS}"><w:p><w:pPr><w:jc w:val="right"/></w:pPr>'+(field('PAGE','1') if kind!='cover' else '')+'</w:p></w:ftr>')
            z.writestr('docProps/core.xml','<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>WorkBloom: Employee Burnout Score Prediction System</dc:title><dc:subject>BIT Final Year Project Report</dc:subject><dc:creator>Aayush Bajagain</dc:creator><dc:description>Project evidence reviewed 30 September 2026. Institutional sign-off and submission date pending.</dc:description></cp:coreProperties>')
            for rid,img in self.images: z.write(img,f'word/media/{rid}{img.suffix}')
        Path(path).with_suffix('.txt').write_text('\n\n'.join(self.plain),encoding='utf-8')
