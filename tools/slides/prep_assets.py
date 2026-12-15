#!/usr/bin/env python3
"""발표자료용 그림 준비 (make_slides.js 전에 실행).  python3 tools/slides/prep_assets.py <GCS 캡처.png> <영상 한 장면.jpg>

  output/ppt-redesign/sl_top.png      — Simulink 최상위 캡처(matlab/img/TP_auto_vrx.png)에서 블록이 있는 부분만
  output/ppt-redesign/gcs_plots.png   — MATLAB GCS 주행 중 캡처에서 오른쪽 그래프 네 개만
  output/ppt-redesign/video-poster.jpg — 영상 장(2 장)의 정지 화면
"""
import sys
from pathlib import Path
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/ppt-redesign'


def trim(im, pad=12):
    bg = Image.new('RGB', im.size, im.getpixel((2, 2)))
    box = ImageChops.difference(im.convert('RGB'), bg).getbbox()
    if not box:
        return im
    return im.crop((max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, im.width), min(box[3] + pad, im.height)))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t = trim(Image.open(ROOT / 'matlab/img/TP_auto_vrx.png').convert('RGB'))
    trim(t.crop((0, int(t.height * 0.17), t.width, t.height))).save(OUT / 'sl_top.png')   # 위쪽 설명 글은 빼고 블록만
    g = Image.open(sys.argv[1]).convert('RGB')
    g.crop((int(g.width * 0.535), 0, g.width, g.height)).save(OUT / 'gcs_plots.png')
    Image.open(sys.argv[2]).convert('RGB').save(OUT / 'video-poster.jpg', quality=92)
    for n in ('sl_top.png', 'gcs_plots.png', 'video-poster.jpg'):
        print(n, Image.open(OUT / n).size)


if __name__ == '__main__':
    main()
