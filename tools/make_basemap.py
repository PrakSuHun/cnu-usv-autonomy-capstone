#!/usr/bin/env python3
"""haeyangnuri 월드 원점 주변 위성 타일(ESRI World Imagery)을 받아 ENU 좌표계 바탕지도 PNG 로 만든다.

  python3 tools/make_basemap.py            # tools/basemap_haeyang.png + basemap_haeyang.json (extent)

GCS 패널(gcs_panel.py)과 궤적 그림이 이 파일을 지도 밑에 깐다. 인터넷이 필요하며, 한 번만 만들면 된다.
좌표 변환은 작은 영역(±150 m)이라 등장방형 근사(위도 1° = 111.32 km, 경도 1° = 111.32 km·cos φ)를 쓴다.
"""
import io
import json
import math
import os
import urllib.request

from PIL import Image

LAT0, LON0 = 35.1862095, 128.5665903          # haeyangnuri.sdf <spherical_coordinates>
EXTENT = (-200.0, 60.0, -150.0, 80.0)          # ENU m: xmin xmax ymin ymax (남서쪽 공원 호안이 들어오게)
ZOOM = 18
URL = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'


def enu_to_ll(x, y):
    return LAT0 + y / 111320.0, LON0 + x / (111320.0 * math.cos(math.radians(LAT0)))


def ll_to_tile(lat, lon, z):
    n = 2 ** z
    xt = (lon + 180.0) / 360.0 * n
    yt = (1.0 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2.0 * n
    return xt, yt


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    lat_s, lon_w = enu_to_ll(EXTENT[0], EXTENT[2]); lat_n, lon_e = enu_to_ll(EXTENT[1], EXTENT[3])
    x0, y1 = ll_to_tile(lat_s, lon_w, ZOOM); x1, y0 = ll_to_tile(lat_n, lon_e, ZOOM)
    tx0, tx1, ty0, ty1 = int(x0), int(x1), int(y0), int(y1)
    W, H = (tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256
    mosaic = Image.new('RGB', (W, H))
    for tx in range(tx0, tx1 + 1):
        for ty in range(ty0, ty1 + 1):
            req = urllib.request.Request(URL.format(z=ZOOM, x=tx, y=ty), headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=20) as r:
                mosaic.paste(Image.open(io.BytesIO(r.read())).convert('RGB'), ((tx - tx0) * 256, (ty - ty0) * 256))
    # 요청 영역만 잘라낸다 (타일 좌표 → 픽셀)
    px0, px1 = (x0 - tx0) * 256, (x1 - tx0) * 256
    py0, py1 = (y0 - ty0) * 256, (y1 - ty0) * 256
    crop = mosaic.crop((int(px0), int(py0), int(px1), int(py1)))
    out = os.path.join(here, 'basemap_haeyang.png')
    crop.save(out, optimize=True)
    json.dump({'extent': list(EXTENT), 'zoom': ZOOM, 'origin': [LAT0, LON0], 'source': 'Esri World Imagery'},
              open(os.path.join(here, 'basemap_haeyang.json'), 'w'))
    print(out, crop.size)


if __name__ == '__main__':
    main()
