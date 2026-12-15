"""Embed the sped-up continuous Simulink recording into the video slide, preserving editable slide objects.

Usage: python3 tools/slides/embed_video.py draft.pptx final.pptx
Requires lxml. Speed and length come from tools/slides/results.json (sl.video_speed, sl.video_s);
the embedded file is media/demo_simulink_<speed>x.mp4 and the uncut original stays media/demo_simulink.mp4.
"""
import json
import sys
import zipfile
from pathlib import Path
from lxml import etree as E

ROOT = Path(__file__).resolve().parents[2]
SL = json.loads((ROOT / 'tools/slides/results.json').read_text())['sl']
SPEED, SECS = SL['video_speed'], SL['video_s']
NS = {
    'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
    'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    'p14': 'http://schemas.microsoft.com/office/powerpoint/2010/main',
}
REL = 'http://schemas.openxmlformats.org/package/2006/relationships'
CT = 'http://schemas.openxmlformats.org/package/2006/content-types'


def tag(prefix, name):
    return '{' + NS[prefix] + '}' + name


def build(source, dest):
    with zipfile.ZipFile(source) as z:
        files = {n: z.read(n) for n in z.namelist()}
    # The poster is found by its geometry (left 56 px, width 914 px in make_slides.js), not by slide
    # number, so reordering slides cannot attach the video to another picture.
    found = []
    for name in sorted(files):
        if not (name.startswith('ppt/slides/slide') and name.endswith('.xml')):
            continue
        root_ = E.fromstring(files[name])
        for x in root_.findall('.//p:pic', NS):
            off, ext_ = x.find('p:spPr/a:xfrm/a:off', NS), x.find('p:spPr/a:xfrm/a:ext', NS)
            if abs(int(off.get('x')) - 56 * 9525) < 3000 and abs(int(ext_.get('cx')) - 914 * 9525) < 3000:
                found.append((name, root_, x))
    assert len(found) == 1, f'Expected exactly one video poster in the deck, found {len(found)}'
    slide_path, slide, pic = found[0]
    nv = pic.find('p:nvPicPr', NS)
    cnv = nv.find('p:cNvPr', NS)
    cnv.set('name', f'Continuous mission recording - {SPEED}x - click to play')
    cnv.set('descr', f'Full original recording at {SPEED}x speed; {SECS} seconds; no cuts.')
    click = E.Element(tag('a', 'hlinkClick'), {tag('r', 'id'): '', 'action': 'ppaction://media'})
    cnv.insert(0, click)
    props = nv.find('p:nvPr', NS)
    if props is None:
        props = E.SubElement(nv, tag('p', 'nvPr'))
    E.SubElement(props, tag('a', 'videoFile'), {tag('r', 'link'): 'rIdMissionVideo'})
    extlist = E.SubElement(props, tag('p', 'extLst'))
    ext = E.SubElement(extlist, tag('p', 'ext'), uri='{DAA4B4D4-6D71-4841-9C94-3DE7FCFB9230}')
    E.SubElement(ext, tag('p14', 'media'), {tag('r', 'embed'): 'rIdMissionMedia'}, nsmap={'p14': NS['p14']})
    # Native media node: an indefinite start waits for a click on the video.
    timing = E.Element(tag('p', 'timing'))
    tl = E.SubElement(timing, tag('p', 'tnLst'))
    par = E.SubElement(tl, tag('p', 'par'))
    root = E.SubElement(par, tag('p', 'cTn'), id='1', dur='indefinite', restart='never', nodeType='tmRoot')
    children = E.SubElement(root, tag('p', 'childTnLst'))
    video = E.SubElement(children, tag('p', 'video'))
    media = E.SubElement(video, tag('p', 'cMediaNode'), vol='100000')
    ct = E.SubElement(media, tag('p', 'cTn'), id='2', fill='hold', display='0')
    condlist = E.SubElement(ct, tag('p', 'stCondLst'))
    E.SubElement(condlist, tag('p', 'cond'), delay='indefinite')
    target = E.SubElement(media, tag('p', 'tgtEl'))
    E.SubElement(target, tag('p', 'spTgt'), spid=cnv.get('id'))
    old = slide.find('p:timing', NS)
    if old is not None:
        slide.remove(old)
    ext = slide.find('p:extLst', NS)
    if ext is None:
        slide.append(timing)
    else:
        slide.insert(slide.index(ext), timing)
    files[slide_path] = E.tostring(slide, xml_declaration=True, encoding='UTF-8', standalone=True)
    relpath = slide_path.replace('ppt/slides/', 'ppt/slides/_rels/') + '.rels'
    rels = E.fromstring(files[relpath])
    for rid, kind in [('rIdMissionVideo', NS['r'] + '/video'),
                      ('rIdMissionMedia', 'http://schemas.microsoft.com/office/2007/relationships/media')]:
        E.SubElement(rels, '{' + REL + '}Relationship', Id=rid, Type=kind, Target='../media/mission.mp4')
    files[relpath] = E.tostring(rels, xml_declaration=True, encoding='UTF-8', standalone=True)
    content = E.fromstring(files['[Content_Types].xml'])
    if not any(n.get('Extension') == 'mp4' for n in content):
        E.SubElement(content, '{' + CT + '}Default', Extension='mp4', ContentType='video/mp4')
    files['[Content_Types].xml'] = E.tostring(content, xml_declaration=True, encoding='UTF-8', standalone=True)
    files['ppt/media/mission.mp4'] = (ROOT / f'media/demo_simulink_{SPEED}x.mp4').read_bytes()
    # Define an East Asian face explicitly, retaining native text on every slide.
    for n, data in list(files.items()):
        if n.startswith('ppt/') and n.endswith('.xml'):
            doc = E.fromstring(data)
            for rp in doc.findall('.//a:rPr', NS) + doc.findall('.//a:defRPr', NS) + doc.findall('.//a:endParaRPr', NS):
                latin = rp.find('a:latin', NS)
                if latin is not None and rp.find('a:ea', NS) is None:
                    ea = E.Element(tag('a', 'ea'), typeface=latin.get('typeface'))
                    rp.insert(rp.index(latin) + 1, ea)
            files[n] = E.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED) as out:
        for n, data in files.items():
            out.writestr(n, data)
    print(f'Embedded {SECS}-second {SPEED}x video: {dest}')


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
